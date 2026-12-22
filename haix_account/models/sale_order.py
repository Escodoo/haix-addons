# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models, tools
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    measurement_partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Measurement Approver",
        tracking=True,
        help="Contact at the job site who receives and approves the measurement "
        "report.",
    )
    billing_partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Billing Contact",
        compute="_compute_billing_partner_id",
        store=True,
        readonly=False,
        precompute=True,
        tracking=True,
        help="Contact who receives the invoice and the payment reminders. It "
        "comes from the invoice address of the customer and can belong to a "
        "company other than the customer of the job site.",
    )

    @api.depends("partner_invoice_id")
    def _compute_billing_partner_id(self):
        """Start from the invoice address of the customer.

        Only a contact of the customer counts (the invoice address set on its
        contacts); the company itself says nothing about who gets the invoice,
        so the order keeps what it had and the salesperson picks the contact.
        """
        for order in self:
            contact = order.partner_invoice_id
            if contact and contact != contact.commercial_partner_id:
                order.billing_partner_id = contact

    def _check_billing_contacts(self):
        if tools.config["test_enable"] and not self.env.context.get(
            "test_haix_sale_contacts"
        ):
            return
        missing = self.filtered(
            lambda order: (
                not order.measurement_partner_id or not order.billing_partner_id
            )
        )
        if missing:
            raise UserError(
                _(
                    "Fill in the measurement approver and the billing contact "
                    "before confirming the order(s): %(orders)s.",
                    orders=", ".join(missing.mapped("name")),
                )
            )

    def action_confirm(self):
        self._check_billing_contacts()
        return super().action_confirm()
