# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class ProcurementGroup(models.Model):
    _inherit = "procurement.group"

    def run(self, procurements, raise_user_error=True):
        """Explode the kit of a sale line with its project composition.

        The standard explosion always takes the default kit of the product
        (``_bom_find``); here the procurements of a line with a project
        composition become the procurements of its components first.
        """
        others = []
        exploded = []
        for procurement in procurements:
            line = procurement.values.get("sale_line_id")
            line = (
                self.env["sale.order.line"].browse(line)
                if isinstance(line, int)
                else line
            )
            bom = line.haix_bom_id if line else False
            if not bom or bom.product_tmpl_id != procurement.product_id.product_tmpl_id:
                others.append(procurement)
                continue
            order_qty = procurement.product_uom._compute_quantity(
                procurement.product_qty, bom.product_uom_id, round=False
            )
            _dummy, lines = bom.explode(
                procurement.product_id,
                order_qty / bom.product_qty,
                never_attribute_values=procurement.values.get(
                    "never_product_template_attribute_value_ids"
                ),
            )
            for bom_line, bom_line_data in lines:
                values = dict(procurement.values, bom_line_id=bom_line.id)
                qty, uom = bom_line.product_uom_id._adjust_uom_quantities(
                    bom_line_data["qty"], bom_line.product_id.uom_id
                )
                exploded.append(
                    self.Procurement(
                        bom_line.product_id,
                        qty,
                        uom,
                        procurement.location_id,
                        procurement.name,
                        procurement.origin,
                        procurement.company_id,
                        values,
                    )
                )
        return super().run(others + exploded, raise_user_error=raise_user_error)
