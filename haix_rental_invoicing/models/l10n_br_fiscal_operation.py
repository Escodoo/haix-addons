# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class FiscalOperation(models.Model):
    _inherit = "l10n_br_fiscal.operation"

    default_price_unit = fields.Selection(
        selection_add=[("indemnity_value", "Indemnity Value")],
        ondelete={"indemnity_value": "set default"},
    )
