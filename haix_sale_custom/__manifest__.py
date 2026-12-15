# Copyright 2026 Escodoo
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    "name": "Haix Sale Custom",
    "version": "18.0.1.0.0",
    "category": "Sales",
    "license": "AGPL-3",
    "summary": "Customizations on Sale Order for Haix rental process",
    "author": "Escodoo",
    "maintainers": ["CristianoMafraJunior"],
    "website": "https://github.com/Escodoo/haix-addons",
    "depends": [
        "sale",
        "sale_stock",
        "stock_analytic",
        "stock_picking_analytic",
        "base_partner_company_group",
        "sale_partner_company_group",
    ],
    "data": [
        "data/ir_cron_data.xml",
        "views/sale_order_views.xml",
        "views/product_template_views.xml",
        "report/sale_order_report_templates.xml",
    ],
    "installable": True,
}
