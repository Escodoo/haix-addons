# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    signed_contract = fields.Binary(
        attachment=True,
    )
    signed_contract_filename = fields.Char(
        string="File Name (Signed Contract)",
    )
    customer_contract = fields.Binary(
        string="Customer Model Contract",
        attachment=True,
    )
    customer_contract_filename = fields.Char(
        string="File Name (Customer Model Contract)",
    )
    contractor_id = fields.Many2one(
        comodel_name="res.partner",
        string="Contractor",
        help="Person or company responsible for the negotiation, "
        "when different from the invoicing customer.",
    )
    cutoff_date = fields.Date(
        help="Order anniversary date that drives the recurring " "billing generation.",
    )
    invoicing_type = fields.Selection(
        selection=[
            ("advance", "Advance"),
            ("measurement", "Measurement"),
        ],
    )
