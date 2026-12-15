# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.osv.expression import AND


class MrpBom(models.Model):
    _inherit = "mrp.bom"

    haix_sale_line_id = fields.Many2one(
        comodel_name="sale.order.line",
        string="Project Sale Line",
        copy=False,
        index="btree_not_null",
        help="Sale line this kit composition was made for.",
    )
    haix_order_id = fields.Many2one(
        related="haix_sale_line_id.order_id", string="Project Sale Order"
    )

    @api.model
    def _bom_find_domain(
        self, products, picking_type=None, company_id=False, bom_type=False
    ):
        """A project composition is never the default kit of the product: it
        is used only by its sale line, which points to it directly."""
        domain = super()._bom_find_domain(
            products,
            picking_type=picking_type,
            company_id=company_id,
            bom_type=bom_type,
        )
        return AND([domain, [("haix_sale_line_id", "=", False)]])
