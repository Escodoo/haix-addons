# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _, fields, models
from odoo.exceptions import UserError

PROTECTED_FIELDS_AFTER_INVOICE = (
    "product_id",
    "product_uom_qty",
    "price_unit",
    "start_date",
    "end_date",
    "number_of_days",
    "rental_qty",
)


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    execution_date = fields.Date(
        help="Date on which a manually added service line (freight, "
        "extra hours, etc.) was executed. Unrelated to rental dates.",
    )

    def _compute_rental_pro_rata_price(self):
        """Return the daily price for a rental line, based on the
        product's full cycle price and cycle length. The actual
        proration for partial cycles comes from number_of_days /
        rental_qty on the day-based rental quantity, not from this
        price."""
        self.ensure_one()
        product = self.product_id
        if not product.rented_product_id or not product.rental_period_days:
            return product.list_price
        return product.list_price / product.rental_period_days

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
