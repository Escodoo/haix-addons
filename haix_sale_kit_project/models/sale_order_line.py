# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    haix_kit_product_id = fields.Many2one(
        comodel_name="product.product",
        compute="_compute_haix_kit_product_id",
        help="The product that goes to the customer: the rented product on a rental "
        "line, the product itself otherwise.",
    )
    haix_bom_id = fields.Many2one(
        comodel_name="mrp.bom",
        string="Project Composition",
        domain="[('type', '=', 'phantom'), "
        "('product_tmpl_id.product_variant_ids', 'in', haix_kit_product_id)]",
        copy=False,
        help="Kit used for this line instead of the default one: the fixed "
        "components plus the ones the Projects team defined for the job.",
    )

    @api.depends("product_id")
    def _compute_haix_kit_product_id(self):
        for line in self:
            line.haix_kit_product_id = (
                line.product_id.rented_product_id or line.product_id
            )

    @api.constrains("haix_bom_id", "product_id")
    def _check_haix_bom_id(self):
        for line in self.filtered("haix_bom_id"):
            bom = line.haix_bom_id
            product = line.haix_kit_product_id
            if (
                bom.type != "phantom"
                or bom.product_tmpl_id != product.product_tmpl_id
                or (bom.product_id and bom.product_id != product)
            ):
                raise UserError(
                    self.env._(
                        "The project composition %(bom)s is not a kit of %(product)s.",
                        bom=bom.display_name,
                        product=product.display_name,
                    )
                )

    def action_haix_create_project_bom(self):
        """Copy the default kit of the product into a composition of this line,
        for the Projects team to add, remove or change components."""
        self.ensure_one()
        if self.state not in ("draft", "sent"):
            raise UserError(
                self.env._("The composition is defined before confirming the order.")
            )
        product = self.haix_kit_product_id
        base = (
            self.haix_bom_id
            or self.env["mrp.bom"]._bom_find(
                product, company_id=self.company_id.id, bom_type="phantom"
            )[product]
        )
        if not base:
            raise UserError(
                self.env._(
                    "%(product)s has no kit to copy.", product=product.display_name
                )
            )
        bom = base.copy(
            {
                "code": f"{self.order_id.name} - {self.order_id.partner_id.name}",
                "haix_sale_line_id": self.id,
                "sequence": base.sequence + 1000,
            }
        )
        self.haix_bom_id = bom
        return {
            "type": "ir.actions.act_window",
            "res_model": "mrp.bom",
            "res_id": bom.id,
            "view_mode": "form",
            "target": "current",
        }

    def _get_qty_procurement(self, previous_product_uom_qty=False):
        self.ensure_one()
        bom = self.haix_bom_id
        if (
            bom
            and bom.product_tmpl_id == self.product_id.product_tmpl_id
            and self.move_ids
        ):
            moves = self.move_ids.filtered(
                lambda r: r.state != "cancel" and not r.scrapped
            )
            filters = self._get_incoming_outgoing_moves_filter()
            order_qty = (
                previous_product_uom_qty.get(self.id, 0)
                if previous_product_uom_qty
                else self.product_uom_qty
            )
            order_qty = self.product_uom._compute_quantity(
                order_qty, bom.product_uom_id
            )
            qty = moves._compute_kit_quantities(
                self.product_id, order_qty, bom, filters
            )
            return bom.product_uom_id._compute_quantity(qty, self.product_uom)
        return super()._get_qty_procurement(
            previous_product_uom_qty=previous_product_uom_qty
        )
