# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    signed_contract = fields.Binary(
        string="Contrato Assinado",
        attachment=True,
    )
    signed_contract_filename = fields.Char(
        string="Nome do Arquivo (Contrato Assinado)",
    )
    customer_contract = fields.Binary(
        string="Contrato Modelo do Cliente",
        attachment=True,
    )
    customer_contract_filename = fields.Char(
        string="Nome do Arquivo (Contrato Modelo do Cliente)",
    )
    contractor_id = fields.Many2one(
        comodel_name="res.partner",
        string="Contratante",
        help="Pessoa ou empresa responsável pela negociação, quando "
        "diferente do cliente de faturamento.",
    )
    cutoff_date = fields.Date(
        string="Data de Corte",
        help="Data de aniversário do pedido que orienta a geração "
        "recorrente de faturamento.",
    )
    invoicing_type = fields.Selection(
        string="Tipo de Faturamento",
        selection=[
            ("advance", "Adiantado"),
            ("measurement", "Medição"),
        ],
    )

    def action_confirm(self):
        for order in self:
            if not order.signed_contract:
                raise UserError(
                    _(
                        "Não é possível confirmar o pedido %(name)s sem "
                        "anexar o Contrato Assinado.",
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
        rentals = self.env["sale.rental"].search(
            [
                ("start_order_id", "=", self.id),
                ("state", "in", ("ordered", "out")),
                ("end_date", "<=", today),
            ]
        )
        for rental in rentals:
            has_successor = any(
                extension.start_date == rental.end_date + relativedelta(days=1)
                for extension in rental.extension_order_line_ids
            )
            if has_successor:
                continue
            new_start = rental.end_date + relativedelta(days=1)
            new_end = self.cutoff_date
            while new_end < new_start:
                new_end += relativedelta(months=1)
            new_days = (new_end - new_start).days + 1
            new_line = self.env["sale.order.line"].create(
                {
                    "order_id": self.id,
                    "product_id": rental.rental_product_id.id,
                    "rental_type": "rental_extension",
                    "extension_rental_id": rental.id,
                    "rental_qty": rental.rental_qty,
                    "start_date": new_start,
                    "end_date": new_end,
                    "product_uom_qty": new_days * rental.rental_qty,
                }
            )
            new_line.price_unit = new_line._compute_rental_pro_rata_price()
