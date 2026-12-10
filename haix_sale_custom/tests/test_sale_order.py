# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import base64

from odoo.tests.common import TransactionCase


class TestSaleOrder(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.contractor = cls.env["res.partner"].create({"name": "Test Contractor"})
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
            }
        )

    def test_new_fields(self):
        self.order.write(
            {
                "contractor_id": self.contractor.id,
                "invoicing_type": "advance",
                "cutoff_date": "2026-12-25",
                "signed_contract": base64.b64encode(b"dummy content"),
                "signed_contract_filename": "contract.pdf",
            }
        )
        self.assertEqual(self.order.contractor_id, self.contractor)
        self.assertEqual(self.order.invoicing_type, "advance")
        self.assertTrue(self.order.signed_contract)
        self.assertEqual(self.order.signed_contract_filename, "contract.pdf")
