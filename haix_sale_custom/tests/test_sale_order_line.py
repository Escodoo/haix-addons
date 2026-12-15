# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestSaleOrderLine(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.rental_product = cls.env["product.product"].create(
            {
                "name": "Rental Product",
                "is_rental": True,
                "rental_period_days": 10,
                "list_price": 100.0,
            }
        )
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.rental_product.id,
                            "product_uom_qty": 10,
                            "rental_start_date": "2026-12-01",
                            "rental_end_date": "2026-12-10",
                            "rental_days": 10,
                        },
                    )
                ],
            }
        )
        cls.line = cls.order.order_line

    def test_rental_end_before_start_raises(self):
        with self.assertRaises(ValidationError):
            self.line.write(
                {
                    "rental_start_date": "2026-12-10",
                    "rental_end_date": "2026-12-01",
                }
            )

    def test_pro_rata_price(self):
        self.line.rental_days = 5
        price = self.line._compute_rental_pro_rata_price()
        self.assertEqual(price, 50.0)

    def test_write_blocked_after_invoice(self):
        self.line.qty_invoiced = 1
        with self.assertRaises(UserError):
            self.line.write({"price_unit": 999})
