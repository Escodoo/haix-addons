# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestProductTemplate(TransactionCase):
    def test_rental_period_days_required(self):
        rented_product = self.env["product.product"].create(
            {"name": "Physical Rented Good", "type": "consu"}
        )
        with self.assertRaises(ValidationError):
            self.env["product.product"].create(
                {
                    "name": "Rental Service Without Period",
                    "type": "service",
                    "rented_product_id": rented_product.id,
                    "rental_period_days": 0,
                    "must_have_dates": True,
                    "uom_id": self.env.ref("uom.product_uom_day").id,
                    "uom_po_id": self.env.ref("uom.product_uom_day").id,
                }
            )

    def test_rental_period_days_ok(self):
        rented_product = self.env["product.product"].create(
            {"name": "Physical Rented Good 2", "type": "consu"}
        )
        product = self.env["product.product"].create(
            {
                "name": "Rental Service With Period",
                "type": "service",
                "rented_product_id": rented_product.id,
                "rental_period_days": 7,
                "must_have_dates": True,
                "uom_id": self.env.ref("uom.product_uom_day").id,
                "uom_po_id": self.env.ref("uom.product_uom_day").id,
            }
        )
        self.assertEqual(product.rental_period_days, 7)
