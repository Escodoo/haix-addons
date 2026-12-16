# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, models

INVALID_EDOC_STATES = ("cancelada", "denegada", "inutilizada")
REFUND_ORIGIN_TYPES = {"out_refund": "out_invoice", "in_refund": "in_invoice"}


class AccountMove(models.Model):
    _inherit = "account.move"

    def _get_return_origin_documents(self):
        """Fiscal documents of the shipments returned by this invoice pickings."""
        self.ensure_one()
        moves = self.picking_ids.move_ids
        origin_invoices = moves.origin_returned_move_id.picking_id.invoice_ids
        origin_type = REFUND_ORIGIN_TYPES.get(self.move_type)
        if origin_type:
            # A return made by a push rule (the rental return, from the customer
            # site back to the warehouse) is not linked to the shipment by
            # origin_returned_move_id, only chained to it.
            chained = moves.move_orig_ids.filtered(
                lambda move: move.location_dest_id in moves.location_id
            )
            origin_invoices |= chained.picking_id.invoice_ids.filtered(
                lambda inv: inv.move_type == origin_type
            )
        origin_invoices = origin_invoices.filtered(
            lambda inv: inv.state == "posted" and inv != self
        )
        return origin_invoices.fiscal_document_id

    def _add_return_related_documents(self):
        """Reference, in a return invoice, the NF-e of each original shipment.

        One related document per original NF-e, never twice. A shipment whose NF-e
        is cancelled or has no access key is not referenced: a note is posted instead.
        """
        for invoice in self.filtered("fiscal_document_id"):
            documents = invoice._get_return_origin_documents()
            if not documents:
                continue
            already = invoice.document_related_ids.document_related_id
            skipped = []
            for document in documents - already:
                if document.state_edoc in INVALID_EDOC_STATES or (
                    document.document_type_id.electronic and not document.document_key
                ):
                    skipped.append(document.document_number or document.display_name)
                    continue
                related = self.env["l10n_br_fiscal.document.related"].create(
                    {
                        "document_id": invoice.fiscal_document_id.id,
                        "document_related_id": document.id,
                    }
                )
                related._onchange_document_related_id()
            if skipped:
                invoice.message_post(
                    body=_(
                        "The following shipment documents were not referenced because "
                        "they are cancelled or not authorized: %s"
                    )
                    % ", ".join(skipped)
                )
