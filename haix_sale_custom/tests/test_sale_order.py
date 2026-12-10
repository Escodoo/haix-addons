# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import base64

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestSaleOrder(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.contractor = cls.env["res.partner"].create({"name": "Test Contractor"})
        cls.product = cls.env["product.product"].create({"name": "Test Product"})
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.product.id,
                            "product_uom_qty": 1,
                        },
                    )
                ],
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

    def test_action_confirm_requires_signed_contract(self):
        with self.assertRaises(UserError):
            self.order.action_confirm()

    def test_action_confirm_with_signed_contract(self):
        self.order.signed_contract = base64.b64encode(b"dummy content")
        self.order.action_confirm()
        self.assertEqual(self.order.state, "sale")
