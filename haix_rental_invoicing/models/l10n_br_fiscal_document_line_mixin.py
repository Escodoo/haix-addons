# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class FiscalDocumentLineMixin(models.AbstractModel):
    _inherit = "l10n_br_fiscal.document.line.mixin"

    def _compute_price_unit_fiscal(self):
        res = super()._compute_price_unit_fiscal()
        for line in self:
            if line.fiscal_operation_id.default_price_unit == "indemnity_value":
                product = line.product_id
                line.price_unit = product.haix_indemnity_value or product.standard_price
        return res
