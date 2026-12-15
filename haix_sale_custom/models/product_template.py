# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_rental = fields.Boolean(
        help="Marks this product as subject to the rental billing cycle "
        "logic (per-line rental dates, automatic cycle generation).",
    )
    rental_period_days = fields.Integer(
        string="Rental Cycle Days",
        help="Number of days of a full rental billing cycle for this "
        "product (e.g. 7, 15, 28). Used to compute pro rata prices.",
    )

    @api.constrains("is_rental", "rental_period_days")
    def _check_rental_period_days(self):
        for product in self:
            if product.is_rental and product.rental_period_days <= 0:
                raise ValidationError(
                    _(
                        "Product %(name)s is marked as rental, so the "
                        "Rental Cycle Days must be greater than zero.",
                        name=product.name,
                    )
                )
