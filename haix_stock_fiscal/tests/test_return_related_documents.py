# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestReturnRelatedDocuments(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.nfe = cls.env.ref("l10n_br_fiscal.document_55")
        cls.partner = cls.env.company.partner_id

    def _shipment_document(self, key, state=None):
        document = self.env["l10n_br_fiscal.document"].create(
            {
                "document_type_id": self.nfe.id,
                "partner_id": self.partner.id,
                "fiscal_operation_type": "out",
            }
        )
        document.document_key = key
        if state:
            document.state_edoc = state
        return document

    def _return_invoice(self):
        return self.env["account.move"].create(
            {
                "move_type": "out_refund",
                "partner_id": self.partner.id,
                "document_type_id": self.nfe.id,
                "fiscal_operation_id": self.env.ref(
                    "l10n_br_fiscal.fo_entrada_remessa"
                ).id,
            }
        )

    def _add(self, invoice, documents):
        with patch.object(
            type(invoice), "_get_return_origin_documents", lambda self: documents
        ):
            invoice._add_return_related_documents()

    def test_one_related_document_per_shipment(self):
        shipment = self._shipment_document("35" + "1" * 42)
        invoice = self._return_invoice()
        self._add(invoice, shipment)
        self._add(invoice, shipment)
        related = invoice.document_related_ids
        self.assertEqual(len(related), 1)
        self.assertEqual(related.document_related_id, shipment)

    def test_cancelled_shipment_not_referenced(self):
        shipment = self._shipment_document("35" + "2" * 42, state="cancelada")
        invoice = self._return_invoice()
        self._add(invoice, shipment)
        self.assertFalse(invoice.document_related_ids)
        note = self.env["mail.message"].search(
            [("model", "=", "account.move"), ("res_id", "=", invoice.id)]
        )
        # the note names the skipped shipment document (text depends on the language)
        label = shipment.document_number or shipment.display_name
        self.assertTrue(any(label in (message.body or "") for message in note))

    def test_no_picking_no_reference(self):
        invoice = self.env["account.move"].create(
            {"move_type": "out_refund", "partner_id": self.partner.id}
        )
        self.assertFalse(invoice._get_return_origin_documents())
