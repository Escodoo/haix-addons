# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class StockMove(models.Model):
    _inherit = "stock.move"

    def _get_price_unit_invoice(self, inv_type, partner, qty=1):
        # The fiscal operation decides: the rental shipping and return
        # operations are set to "Indemnity Value", so their documents carry
        # what the customer pays if the item is not returned, not its cost.
        # Other operations (e.g. a generic shipment) are not affected.
        result = super()._get_price_unit_invoice(inv_type, partner, qty)
        move = self[:1]
        if move.fiscal_operation_id.default_price_unit == "indemnity_value":
            indemnity = move.product_id.with_company(
                move.company_id
            ).haix_indemnity_value
            if indemnity:
                return indemnity
        return result
