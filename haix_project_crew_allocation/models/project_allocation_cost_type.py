# Copyright 2026 Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class ProjectAllocationCostType(models.Model):
    _name = "project.allocation.cost.type"
    _description = "Allocation Cost Type"
    _order = "sequence, name"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    rule = fields.Selection(
        selection=[
            ("day", "Once a day"),
            ("shift", "Per shift"),
            ("single", "One-off"),
        ],
        required=True,
        default="day",
        help="Once a day: one cost per employee and day, whatever the shifts "
        "(for example, lodging). Per shift: one cost per allocation (for "
        "example, a dinner on the night shift). One-off: registered once "
        "(for example, a ride).",
    )
    partner_required = fields.Boolean(
        string="Requires Supplier",
        help="The supplier (for example, the hotel) must be informed.",
    )
    default_amount = fields.Float(
        help="Suggested amount, which can be changed on each cost.",
    )
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product",
        domain=[("purchase_ok", "=", True)],
        help="Product of the vendor bill line, which sets the expense account. "
        "Leave empty to use the default account of the purchase journal.",
    )
    active = fields.Boolean(default=True)
