# Copyright 2026 - TODAY, Cristiano Mafra Junior <cristiano.mafra@escodoo.com.br>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import _, api, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _get_new_rev_data(self, new_rev_number):
        vals = super()._get_new_rev_data(new_rev_number)
        vals["name"] = f"{self.unrevisioned_name}-{new_rev_number:03d}"
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            opportunity_id = vals.get("opportunity_id")
            if opportunity_id and vals.get("name", _("New")) == _("New"):
                opportunity = self.env["crm.lead"].browse(opportunity_id)
                ficha = opportunity.analytic_account_id.name
                if ficha:
                    unrevisioned_name = f"PV{ficha}"
                    vals["unrevisioned_name"] = unrevisioned_name
                    vals["revision_number"] = 1
                    vals["name"] = f"{unrevisioned_name}-001"
        return super().create(vals_list)
