# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class StockInvoiceOnshipping(models.TransientModel):
    _inherit = "stock.invoice.onshipping"

    def _create_invoice(self, invoice_values):
        invoice = super()._create_invoice(invoice_values)
        invoice._add_return_related_documents()
        return invoice
