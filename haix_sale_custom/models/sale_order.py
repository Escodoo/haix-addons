# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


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

    def action_confirm(self):
        for order in self:
            if not order.signed_contract:
                raise UserError(
                    _(
                        "You cannot confirm order %(name)s without "
                        "attaching the Signed Contract.",
                        name=order.name,
                    )
                )
        return super().action_confirm()

    @api.model
    def _cron_generate_rental_cycle_lines(self):
        today = fields.Date.context_today(self)
        orders = self.search(
            [
                ("state", "=", "sale"),
                ("invoicing_type", "=", "advance"),
                ("cutoff_date", "!=", False),
            ]
        )
        for order in orders:
            order._generate_rental_cycle_lines(today)

    def _generate_rental_cycle_lines(self, today):
        self.ensure_one()
        rental_lines = self.order_line.filtered(
            lambda line: line.product_id.is_rental and line.rental_end_date
        )
        for line in rental_lines:
            has_successor = any(
                other.rental_start_date == line.rental_end_date + relativedelta(days=1)
                for other in rental_lines
                if other.product_id == line.product_id
            )
            if line.rental_end_date > today or has_successor:
                continue
            new_start = line.rental_end_date + relativedelta(days=1)
            new_end = self.cutoff_date
            while new_end < new_start:
                new_end += relativedelta(months=1)
            new_days = (new_end - new_start).days + 1
            new_line = line.copy(
                {
                    "rental_start_date": new_start,
                    "rental_end_date": new_end,
                    "rental_days": new_days,
                    "product_uom_qty": new_days,
                }
            )
            new_line.price_unit = new_line._compute_rental_pro_rata_price()
