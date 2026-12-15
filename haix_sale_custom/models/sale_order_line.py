# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

PROTECTED_FIELDS_AFTER_INVOICE = (
    "product_id",
    "product_uom_qty",
    "price_unit",
    "rental_start_date",
    "rental_end_date",
    "rental_days",
)


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    rental_start_date = fields.Date()
    rental_end_date = fields.Date()
    rental_days = fields.Integer(
        help="Number of days of this rental line. Drives the quantity "
        "for rental products.",
    )
    execution_date = fields.Date(
        help="Date on which a manually added service line (freight, "
        "extra hours, etc.) was executed. Unrelated to rental dates.",
    )

    @api.constrains("rental_start_date", "rental_end_date")
    def _check_rental_dates(self):
        for line in self:
            if (
                line.product_id.is_rental
                and line.rental_start_date
                and line.rental_end_date
                and line.rental_end_date < line.rental_start_date
            ):
                raise ValidationError(
                    _(
                        "On line %(name)s, the rental end date cannot be "
                        "earlier than the rental start date.",
                        name=line.product_id.display_name,
                    )
                )

    @api.onchange("rental_start_date", "rental_end_date")
    def _onchange_rental_dates(self):
        for line in self:
            if (
                line.product_id.is_rental
                and line.rental_start_date
                and line.rental_end_date
                and line.rental_end_date >= line.rental_start_date
            ):
                line.rental_days = (
                    line.rental_end_date - line.rental_start_date
                ).days + 1
                line.product_uom_qty = line.rental_days

    def _compute_rental_pro_rata_price(self):
        """Compute the pro rata price for a rental line based on the
        product's full cycle price and the actual number of rental days."""
        self.ensure_one()
        product = self.product_id
        if not product.is_rental or not product.rental_period_days:
            return product.list_price
        return product.list_price / product.rental_period_days * self.rental_days

    def write(self, vals):
        if any(field in vals for field in PROTECTED_FIELDS_AFTER_INVOICE):
            invoiced_lines = self.filtered(lambda line: line.qty_invoiced)
            if invoiced_lines:
                raise UserError(
                    _(
                        "You cannot modify line %(name)s on order "
                        "%(order)s because it has already been invoiced.",
                        name=invoiced_lines[0].product_id.display_name,
                        order=invoiced_lines[0].order_id.name,
                    )
                )
        return super().write(vals)
