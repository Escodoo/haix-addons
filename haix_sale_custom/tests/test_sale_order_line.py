# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestSaleOrderLine(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.rental_product = cls.env.ref("sale_rental.rent_product_product_25")
        cls.rental_product.product_tmpl_id.rental_period_days = 10
        cls.rental_product.list_price = 100.0
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": cls.customer.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.rental_product.id,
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
        cls.line = cls.order.order_line

    def test_pro_rata_price(self):
        price = self.line._compute_rental_pro_rata_price()
        self.assertEqual(price, 10.0)

    def test_write_blocked_after_invoice(self):
        self.line.qty_invoiced = 1
        with self.assertRaises(UserError):
            self.line.write({"price_unit": 999})
