# Copyright 2026 - TODAY, Cristiano Mafra Junior <cristiano.mafra@escodoo.com.br>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.tests.common import TransactionCase


class TestSaleOrderCrmAnalyticRevisionName(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test partner"})
        cls.analytic_plan = cls.env["account.analytic.plan"].create(
            {"name": "Test Plan"}
        )
        cls.analytic_account = cls.env["account.analytic.account"].create(
            {"name": "050000", "plan_id": cls.analytic_plan.id}
        )
        cls.opportunity = cls.env["crm.lead"].create(
            {
                "name": "Test opportunity",
                "type": "opportunity",
                "partner_id": cls.partner.id,
                "analytic_account_id": cls.analytic_account.id,
            }
        )

    def test_quotation_from_opportunity_with_ficha(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "opportunity_id": self.opportunity.id,
            }
        )
        self.assertEqual(order.name, "PV050000-001")
        self.assertEqual(order.unrevisioned_name, "PV050000")

    def test_revision_uses_three_digit_padding(self):
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "opportunity_id": self.opportunity.id,
            }
        )
        new_revision = order.copy_revision_with_context()
        self.assertEqual(new_revision.name, "PV050000-002")

    def test_quotation_without_opportunity_keeps_default_name(self):
        order = self.env["sale.order"].create({"partner_id": self.partner.id})
        self.assertFalse(order.name.startswith("PV"))
