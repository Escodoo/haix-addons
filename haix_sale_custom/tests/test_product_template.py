# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestProductTemplate(TransactionCase):
    def test_rental_period_days_required(self):
        with self.assertRaises(ValidationError):
            self.env["product.template"].create(
                {
                    "name": "Rental Product Without Period",
                    "is_rental": True,
                    "rental_period_days": 0,
                }
            )

    def test_rental_period_days_ok(self):
        product = self.env["product.template"].create(
            {
                "name": "Rental Product With Period",
                "is_rental": True,
                "rental_period_days": 7,
            }
        )
        self.assertEqual(product.rental_period_days, 7)
