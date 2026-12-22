# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_amount, format_date

_logger = logging.getLogger(__name__)

AUTHORIZED_STATES = ("autorizada",)


class AccountMove(models.Model):
    _inherit = "account.move"

    operational_date = fields.Date(
        string="Operational Period",
        tracking=True,
        help="Date the service or the rental was actually performed (the "
        "operational accrual period). It is independent from the accounting "
        "date and from the due date.",
    )
    billing_partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Billing Contact",
        compute="_compute_billing_partner_id",
        store=True,
        readonly=False,
        tracking=True,
        help="Contact who receives the invoice, the boleto and the payment "
        "reminders. It comes from the sale order and can be changed.",
    )
    invoice_auto_sent = fields.Boolean(
        string="Invoice Sent Automatically", copy=False, readonly=True
    )
    boleto_auto_sent = fields.Boolean(
        string="Boleto Sent Automatically", copy=False, readonly=True
    )

    @api.depends("invoice_line_ids.sale_line_ids.order_id.billing_partner_id")
    def _compute_billing_partner_id(self):
        for move in self:
            orders = move.invoice_line_ids.sale_line_ids.order_id
            contact = orders.billing_partner_id[:1]
            if contact or not move.billing_partner_id:
                move.billing_partner_id = contact

    def _get_billing_contact(self):
        self.ensure_one()
        return self.billing_partner_id or self.partner_id

    def _log_payment_reminder(self, reminder):
        """Log a payment reminder on the customer (F-D05).

        The invoice already keeps the mail itself; the customer gets a short
        note, so that all the reminders of its invoices stay in one place.
        """
        self.ensure_one()
        body = _(
            'Payment reminder "%(reminder)s" sent to %(contact)s: invoice '
            "%(invoice)s, due on %(date)s, open amount %(amount)s.",
            reminder=reminder,
            contact=self._get_billing_contact().display_name,
            invoice=self.name,
            date=format_date(self.env, self.invoice_date_due),
            amount=format_amount(self.env, self.amount_residual, self.currency_id),
        )
        self.commercial_partner_id.message_post(body=body, subtype_xmlid="mail.mt_note")

    # Vendor bills only from purchase orders (F-D02)

    def _check_vendor_bill_purchase(self):
        """A vendor bill must come from a purchase order."""
        if self.env.context.get(
            "skip_vendor_bill_purchase_check"
        ) or self.env.user.has_group("haix_account.group_vendor_bill_without_purchase"):
            return
        for move in self:
            if move.move_type != "in_invoice":
                continue
            if move.journal_id.allow_bill_without_purchase:
                continue
            if not move.invoice_line_ids.purchase_line_id:
                raise UserError(
                    _(
                        "The vendor bill %(bill)s is not linked to a purchase "
                        "order. Create the bill from the purchase order or ask a "
                        "user allowed to post vendor bills without a purchase "
                        "order.",
                        bill=move.display_name,
                    )
                )

    def _post(self, soft=True):
        self._check_vendor_bill_purchase()
        return super()._post(soft=soft)

    # Automatic sending of invoices and boletos

    def _is_ready_to_send(self):
        """Invoices with an electronic fiscal document wait for authorization."""
        self.ensure_one()
        documents = (
            self.fiscal_document_ids if "fiscal_document_ids" in self._fields else []
        )
        for document in documents:
            if getattr(document, "document_electronic", False) and (
                document.state_edoc not in AUTHORIZED_STATES
            ):
                return False
        return True

    def _get_fiscal_attachments(self):
        """Authorized XML and printed document (DANFE/DANFSe), when they exist."""
        self.ensure_one()
        attachments = self.env["ir.attachment"]
        if "fiscal_document_ids" not in self._fields:
            return attachments
        for document in self.fiscal_document_ids:
            for fname in ("authorization_file_id", "file_report_id"):
                if fname in document._fields:
                    attachments |= document[fname]
        return attachments

    def _get_fiscal_report_attachments(self):
        """Printed fiscal document only (DANFE/DANFSe), for the reminders."""
        self.ensure_one()
        attachments = self.env["ir.attachment"]
        if "fiscal_document_ids" not in self._fields:
            return attachments
        for document in self.fiscal_document_ids:
            if "file_report_id" in document._fields:
                attachments |= document.file_report_id
        return attachments

    def _send_with_template(self, template, attachments=None):
        self.ensure_one()
        contact = self._get_billing_contact()
        if not contact.email:
            self.message_post(
                body=_(
                    "The document was not sent: the billing contact %(contact)s "
                    "has no email.",
                    contact=contact.display_name,
                )
            )
            return False
        # Only the billing contact receives it: posting on the chatter would
        # also notify the followers, as the customer.
        template.with_context(lang=contact.lang).send_mail(
            self.id,
            email_values={
                "recipient_ids": [(6, 0, contact.ids)],
                "attachment_ids": [(4, att.id) for att in (attachments or [])],
            },
            email_layout_xmlid="mail.mail_notification_light",
        )
        return True

    def action_send_invoice_auto(self):
        template = self.env.ref("haix_account.mail_template_invoice_auto_send")
        sent = self.env["account.move"]
        for move in self:
            if move._send_with_template(template, move._get_fiscal_attachments()):
                sent |= move
        sent.write({"invoice_auto_sent": True, "is_move_sent": True})
        return sent

    def _get_boleto_attachments(self):
        self.ensure_one()
        return self.env["ir.attachment"].search(
            [
                ("res_model", "=", self._name),
                ("res_id", "=", self.id),
                ("name", "ilike", "boleto"),
            ]
        )

    def action_send_boleto_auto(self):
        template = self.env.ref("haix_account.mail_template_boleto_auto_send")
        sent = self.env["account.move"]
        for move in self:
            if move._send_with_template(template, move._get_boleto_attachments()):
                sent |= move
        sent.write({"boleto_auto_sent": True})
        return sent

    @api.model
    def _cron_send_invoices(self, limit=200):
        moves = self.search(
            [
                ("move_type", "=", "out_invoice"),
                ("state", "=", "posted"),
                ("invoice_auto_sent", "=", False),
                ("journal_id.auto_send_invoice", "=", True),
            ],
            limit=limit,
        )
        ready = moves.filtered(lambda move: move._is_ready_to_send())
        return ready.action_send_invoice_auto()

    @api.model
    def _cron_send_boletos(self, limit=200):
        if "payment_line_ids" not in self.env["account.move.line"]._fields:
            return self.browse()
        moves = self.search(
            [
                ("move_type", "=", "out_invoice"),
                ("state", "=", "posted"),
                ("boleto_auto_sent", "=", False),
                ("journal_id.auto_send_boleto", "=", True),
                ("payment_state", "not in", ("paid", "in_payment", "reversed")),
            ],
            limit=limit,
        )
        ready = moves.filtered(
            lambda move: any(
                state in ("uploaded", "done")
                for state in move.line_ids.payment_line_ids.order_id.mapped("state")
            )
        )
        return ready.action_send_boleto_auto()
