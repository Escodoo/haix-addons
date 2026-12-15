# Copyright 2026 - TODAY, Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    "name": "Haix Stock Allocation",
    "summary": "Where the stock is reserved, for which customer and order, "
    "and what is at the customer to return",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "author": "Escodoo",
    "maintainers": ["WesleyOliveira98"],
    "website": "https://github.com/Escodoo/haix-addons",
    "depends": ["sale_stock", "sale_rental"],
    "data": [
        "security/ir.model.access.csv",
        "report/haix_stock_allocation_report.xml",
        "views/product_template.xml",
    ],
}
