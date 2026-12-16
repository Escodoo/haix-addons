# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare

# Order fields that change what the warehouse has to pick or where it goes.
LOCKED_ORDER_FIELDS = {
    "partner_id",
    "partner_shipping_id",
    "warehouse_id",
    "commitment_date",
    "order_line",
}


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    haix_indemnity_product_id = fields.Many2one(
        "product.product",
        string="Indemnified Product",
        readonly=True,
        copy=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.order_id._haix_check_logistics_lock()
        return lines

    def write(self, vals):
        self.order_id._haix_check_logistics_lock()
        return super().write(vals)

    def unlink(self):
        self.order_id._haix_check_logistics_lock()
        return super().unlink()

    def _prepare_procurement_values(self, group_id=False):
        values = super()._prepare_procurement_values(group_id=group_id)
        if self.analytic_distribution:
            values["analytic_distribution"] = self.analytic_distribution
        return values

    def _prepare_new_rental_procurement_values(self, group=False):
        values = super()._prepare_new_rental_procurement_values(group=group)
        if self.start_date:
            values["date_planned"] = fields.Datetime.to_datetime(
                self.start_date
            ).replace(hour=12)
        if self.analytic_distribution:
            values["analytic_distribution"] = self.analytic_distribution
        return values


class SaleOrder(models.Model):
    _inherit = "sale.order"

    haix_logistics_locked = fields.Boolean(
        string="Locked by Logistics",
        compute="_compute_haix_logistics_locked",
    )

    @api.depends("picking_ids.haix_order_locked", "picking_ids.state")
    def _compute_haix_logistics_locked(self):
        for order in self:
            order.haix_logistics_locked = any(
                picking.haix_order_locked and picking.state not in ("done", "cancel")
                for picking in order.picking_ids
            )

    def _haix_check_logistics_lock(self):
        """Once the logistics printed the picking slip, only inventory users
        may change the order until the delivery is done: a change made by
        sales would not reach the slip already in the hands of the checker."""
        if self.env.su or self.env.user.has_group("stock.group_stock_user"):
            return
        locked = self.filtered("haix_logistics_locked")
        if locked:
            raise UserError(
                self.env._(
                    "The order %(orders)s is being shipped: the picking slip was "
                    "already printed and only the logistics can change it. Ask "
                    "the logistics to unlock it in the delivery.",
                    orders=", ".join(locked.mapped("name")),
                )
            )

    def write(self, vals):
        if LOCKED_ORDER_FIELDS & set(vals):
            self._haix_check_logistics_lock()
        return super().write(vals)

    def _haix_missing_rental_quantities(self):
        """Quantity of each rented product still at the customer with no
        pending return and not yet charged as indemnity."""
        self.ensure_one()
        rental_out = self.warehouse_id.rental_out_location_id
        if not rental_out or not self.procurement_group_id:
            return {}
        moves = self.env["stock.move"].search(
            [
                ("group_id", "=", self.procurement_group_id.id),
                ("state", "!=", "cancel"),
                "|",
                ("location_id", "=", rental_out.id),
                ("location_dest_id", "=", rental_out.id),
            ]
        )
        balance = defaultdict(float)
        for move in moves:
            if move.state == "done":
                qty = move.product_uom._compute_quantity(
                    move.quantity, move.product_id.uom_id
                )
            else:
                qty = move.product_qty
            if move.location_dest_id == rental_out and move.state == "done":
                balance[move.product_id] += qty
            elif move.location_id == rental_out:
                balance[move.product_id] -= qty
        for line in self.order_line.filtered("haix_indemnity_product_id"):
            balance[line.haix_indemnity_product_id] -= line.product_uom_qty
        return {
            product: qty
            for product, qty in balance.items()
            if product.haix_asset_type != "assembly_supply"
            and float_compare(qty, 0.0, precision_rounding=product.uom_id.rounding) > 0
        }

    def action_haix_charge_missing_items(self):
        self.ensure_one()
        indemnity = self.env.ref("haix_stock.product_rental_indemnity")
        missing = self._haix_missing_rental_quantities()
        if not missing:
            raise UserError(
                self.env._(
                    "There are no missing items: everything that was delivered "
                    "came back or still has a return scheduled."
                )
            )
        rental_lines = self.order_line.filtered(
            lambda line: line.product_id.rented_product_id
        )
        lines = []
        for product, qty in missing.items():
            source = rental_lines.filtered(
                lambda line, product=product: line.product_id.rented_product_id
                == product
            )[:1]
            lines.append(
                {
                    "order_id": self.id,
                    "product_id": indemnity.id,
                    "name": self.env._(
                        "Indemnity - %(product)s not returned",
                        product=product.display_name,
                    ),
                    "product_uom_qty": qty,
                    "price_unit": product.haix_indemnity_value,
                    "haix_indemnity_product_id": product.id,
                    "analytic_distribution": source.analytic_distribution or False,
                }
            )
        new_lines = self.env["sale.order.line"].create(lines)
        self.message_post(
            body=self.env._(
                "Indemnity charged for the items not returned: %(items)s",
                items=", ".join(
                    f"{line.product_uom_qty:g} x "
                    f"{line.haix_indemnity_product_id.display_name}"
                    for line in new_lines
                ),
            )
        )
        return True
