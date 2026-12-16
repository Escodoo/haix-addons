# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import AccessError

RETURN_DATE_FIELDS = {"scheduled_date", "date_deadline"}


class StockPicking(models.Model):
    _inherit = "stock.picking"

    haix_analytic_account_id = fields.Many2one(
        "account.analytic.account",
        string="Lease Sheet",
        compute="_compute_haix_analytic_account_id",
        store=True,
        index=True,
    )
    haix_engineering_rework = fields.Boolean(
        string="Engineering Rework",
        copy=False,
        help="Extra shipment sent because of an engineering mistake in a closed "
        "package. It is shown on the lease sheet but must not be charged to "
        "the customer (measurement and invoicing of the sheet ignore it).",
    )
    haix_order_locked = fields.Boolean(
        string="Order Locked for Shipping",
        copy=False,
        help="Set when the logistics prints the picking slip. From then on only "
        "inventory users may change the sale order, so the slip in the hands "
        "of the checker does not go out of date.",
    )
    haix_is_rental_delivery = fields.Boolean(
        string="Rental Delivery",
        compute="_compute_haix_is_rental_return",
        store=True,
    )
    haix_is_rental_return = fields.Boolean(
        string="Rental Return",
        compute="_compute_haix_is_rental_return",
        store=True,
    )

    @api.depends("move_ids.haix_analytic_account_id")
    def _compute_haix_analytic_account_id(self):
        for picking in self:
            picking.haix_analytic_account_id = (
                picking.move_ids.haix_analytic_account_id[:1]
            )

    @api.depends(
        "location_id",
        "location_dest_id",
        "picking_type_id.warehouse_id.rental_out_location_id",
    )
    def _compute_haix_is_rental_return(self):
        for picking in self:
            rental_out = picking.picking_type_id.warehouse_id.rental_out_location_id
            picking.haix_is_rental_return = bool(
                rental_out and picking.location_id == rental_out
            )
            picking.haix_is_rental_delivery = bool(
                rental_out and picking.location_dest_id == rental_out
            )

    @api.model
    def _haix_raise_return_date_only(self):
        raise AccessError(
            self.env._("You can only change the scheduled date of the rental returns.")
        )

    def write(self, vals):
        if not self.env.su and self.env.user._haix_is_return_date_editor_only():
            if not set(vals).issubset(RETURN_DATE_FIELDS) or self.filtered(
                lambda picking: not picking.haix_is_rental_return
            ):
                self._haix_raise_return_date_only()
        return super().write(vals)

    def action_haix_print_return_slip(self):
        return self.env.ref("haix_stock.action_report_return_slip").report_action(self)

    def action_haix_print_picking_slip(self):
        self.filtered(lambda picking: picking.sale_id).haix_order_locked = True
        return self.env.ref("haix_stock.action_report_picking_slip").report_action(self)

    def action_haix_unlock_order(self):
        self.haix_order_locked = False
        return True

    def _haix_rented_quantities(self):
        """Quantity of each product at the customer for this picking's
        procurement group (delivered minus already returned), without the
        quantities of this picking."""
        self.ensure_one()
        rental_out = self.picking_type_id.warehouse_id.rental_out_location_id
        if not rental_out or not self.group_id:
            return {}
        moves = self.env["stock.move"].search(
            [
                ("group_id", "=", self.group_id.id),
                ("state", "=", "done"),
                ("picking_id", "!=", self.id),
                "|",
                ("location_id", "=", rental_out.id),
                ("location_dest_id", "=", rental_out.id),
            ]
        )
        balance = defaultdict(float)
        for move in moves:
            qty = move.product_uom._compute_quantity(
                move.quantity, move.product_id.uom_id
            )
            sign = 1 if move.location_dest_id == rental_out else -1
            balance[move.product_id] += sign * qty
        return balance

    def _haix_slip_groups(self):
        """Moves of the slip grouped by rented kit: a kit (e.g. the swing
        stage) is printed as a header with its components below it; a product
        rented by itself has its own group with no header."""
        self.ensure_one()
        rented = self._haix_rented_quantities()
        groups = {}
        for move in self.move_ids.filtered(lambda m: m.state != "cancel").sorted(
            lambda m: (m.sale_line_id.sequence, m.sale_line_id.id, m.id)
        ):
            line = move.sale_line_id
            rented_product = line.product_id.rented_product_id or line.product_id
            kit = rented_product if rented_product != move.product_id else False
            key = (line.id, kit.id) if kit else ("single", move.id)
            group = groups.setdefault(
                key,
                {
                    "kit": kit,
                    "kit_qty": kit and (line.rental_qty or line.product_uom_qty),
                    "lines": [],
                },
            )
            group["lines"].append(
                {
                    "move": move,
                    "lots": move.move_line_ids.lot_id
                    or move.move_orig_ids.move_line_ids.lot_id,
                    "rented_qty": rented.get(move.product_id, 0.0),
                }
            )
        return list(groups.values())

    def _haix_slip_weight(self):
        self.ensure_one()
        return sum(
            move.product_id.weight * move.product_qty
            for move in self.move_ids.filtered(lambda m: m.state != "cancel")
        )
