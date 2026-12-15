# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import base64
from unittest.mock import patch

from odoo import fields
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

    def test_cron_generate_rental_cycle_lines(self):
        rental_product = self.env.ref("sale_rental.rent_product_product_25")
        rental_product.product_tmpl_id.rental_period_days = 10
        rental_product.list_price = 100.0

        order = self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "signed_contract": base64.b64encode(b"dummy content"),
                "invoicing_type": "advance",
                "cutoff_date": "2027-01-31",
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": rental_product.id,
                            "start_date": "2026-12-01",
                            "end_date": "2026-12-10",
                            "rental_qty": 1,
                            "rental": True,
                            "rental_type": "new_rental",
                            "product_uom_qty": 10,
                            "number_of_days": 10,
                        },
                    )
                ],
            }
        )
        order.action_confirm()
        rental = self.env["sale.rental"].search(
            [("start_order_line_id", "in", order.order_line.ids)], limit=1
        )
        self.assertTrue(rental)

        mocked_today = fields.Date.from_string("2026-12-11")
        with patch.object(fields.Date, "context_today", return_value=mocked_today):
            self.env["sale.order"]._cron_generate_rental_cycle_lines()

        extension_line = rental.extension_order_line_ids
        self.assertEqual(len(extension_line), 1)
        self.assertEqual(extension_line.rental_type, "rental_extension")
        self.assertEqual(
            extension_line.start_date, fields.Date.from_string("2026-12-11")
        )
        self.assertEqual(extension_line.end_date, fields.Date.from_string("2027-01-31"))
        self.assertEqual(extension_line.rental_qty, 1)
        self.assertEqual(extension_line.product_uom_qty, extension_line.number_of_days)
        self.assertEqual(extension_line.price_unit, 10.0)

        # Running the cron again should not duplicate the extension line.
        with patch.object(fields.Date, "context_today", return_value=mocked_today):
            self.env["sale.order"]._cron_generate_rental_cycle_lines()
        self.assertEqual(len(rental.extension_order_line_ids), 1)
