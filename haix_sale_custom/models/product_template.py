# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    rental_period_days = fields.Integer(
        string="Rental Cycle Days",
        help="Number of days of a full rental billing cycle for this "
        "rental service product (e.g. 7, 15, 28). Used to compute the "
        "pro rata daily price.",
    )

    @api.constrains("rented_product_tmpl_id", "rental_period_days")
    def _check_rental_period_days(self):
        for product in self:
            if product.rented_product_tmpl_id and product.rental_period_days <= 0:
                raise ValidationError(
                    _(
                        "Product %(name)s is a rental service, so the "
                        "Rental Cycle Days must be greater than zero.",
                        name=product.name,
                    )
                )
