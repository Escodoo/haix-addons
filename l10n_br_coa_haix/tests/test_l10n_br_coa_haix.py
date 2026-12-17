# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestL10nBrCoaHaix(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env["res.company"].create(
            {
                "name": "Haix - Plano de Contas",
                "country_id": cls.env.ref("base.br").id,
                "currency_id": cls.env.ref("base.BRL").id,
            }
        )
        cls.env["account.chart.template"].try_loading(
            "br_haix", cls.company, install_demo=False
        )

    def _account(self, code):
        return (
            self.env["account.account"]
            .with_company(self.company)
            .search([("code", "=", code), ("company_ids", "in", self.company.ids)])
        )

    def _tax(self, name):
        return self.env.ref(f"l10n_br_coa.{self.company.id}_{name}")

    def _tax_account(self, tax, refund=False):
        lines = (
            tax.refund_repartition_line_ids
            if refund
            else tax.invoice_repartition_line_ids
        )
        return lines.filtered(lambda line: line.repartition_type == "tax").account_id

    def test_chart_loaded(self):
        self.assertEqual(self.company.chart_template, "br_haix")
        self.assertEqual(len(self._account("2.1.1.03.000007")), 1)
        self.assertTrue(self._account("2.1.1.03.000020"))
        self.assertEqual(self._account("1.2.4.01.000003").name, "BALANCIM ELÉTRICO")

    def test_groups(self):
        account = self._account("1.1.1.02.000001")
        self.assertEqual(account.group_id.name, "BANCOS CONTA MOVIMENTO")
        self.assertEqual(account.group_id.parent_id.name, "DISPONÍVEL")

    def test_default_accounts(self):
        receivable = self._account("1.1.2.01.000001")
        payable = self._account("2.1.2.01.000001")
        self.assertEqual(receivable.account_type, "asset_receivable")
        self.assertTrue(receivable.reconcile)
        self.assertEqual(payable.account_type, "liability_payable")
        partner = (
            self.env["res.partner"]
            .with_company(self.company)
            .create({"name": "Cliente Haix"})
        )
        self.assertEqual(partner.property_account_receivable_id, receivable)
        self.assertEqual(partner.property_account_payable_id, payable)

    def test_suspense_account(self):
        suspense = self._account("1.1.1.01.000002")
        self.assertEqual(self.company.account_journal_suspense_account_id, suspense)
        self.assertTrue(suspense.reconcile)

    def test_code_prefixes(self):
        self.assertEqual(self.company.cash_account_code_prefix, "1.1.1.01.")
        self.assertEqual(self.company.bank_account_code_prefix, "1.1.1.02.")
        bank_journal = self.env["account.journal"].search(
            [("company_id", "=", self.company.id), ("type", "=", "bank")], limit=1
        )
        self.assertTrue(
            bank_journal.default_account_id.with_company(self.company).code.startswith(
                "1.1.1.02."
            )
        )

    def test_tax_accounts(self):
        icms_out = self._tax("tax_template_out_icms")
        self.assertEqual(self._tax_account(icms_out), self._account("2.1.3.01.000010"))
        self.assertEqual(
            self._tax_account(icms_out, refund=True), self._account("1.1.3.04.000002")
        )
        pis_deductible = self._tax("tax_template_out_pis_deductible")
        self.assertEqual(
            self._tax_account(pis_deductible), self._account("3.1.4.03.000003")
        )
        irpj_wh = self._tax("tax_template_in_irpj_wh")
        self.assertEqual(self._tax_account(irpj_wh), self._account("2.1.3.01.000003"))

    def test_unused_generated_accounts_removed(self):
        generated = (
            self.env["account.account"]
            .with_company(self.company)
            .search(
                [("code", "=like", "%.GEN"), ("company_ids", "in", self.company.ids)]
            )
        )
        used = (
            self.env["account.tax.repartition.line"]
            .search([("account_id", "in", generated.ids)])
            .account_id
        )
        self.assertEqual(generated, used)

    def test_utility_accounts(self):
        company = self.company
        transit = self._account("1.1.1.02.000099")
        self.assertEqual(company.transfer_account_id, transit)
        self.assertTrue(transit.reconcile)
        self.assertEqual(
            company.default_cash_difference_income_account_id,
            self._account("5.1.1.01.000002"),
        )
        self.assertEqual(
            company.default_cash_difference_expense_account_id,
            self._account("4.2.3.06.000011"),
        )
        self.assertEqual(
            company.account_journal_early_pay_discount_gain_account_id,
            self._account("5.1.1.01.000002"),
        )
        self.assertEqual(
            company.account_journal_early_pay_discount_loss_account_id,
            self._account("5.2.1.04.000001"),
        )
        self.assertEqual(
            company.income_currency_exchange_account_id,
            self._account("5.1.2.01.000001"),
        )
        self.assertEqual(
            company.expense_currency_exchange_account_id,
            self._account("5.2.2.01.000001"),
        )
        chart = self.env["account.chart.template"].with_company(company)
        self.assertEqual(chart.ref("account_journal_payment_debit_account_id"), transit)
        self.assertEqual(
            chart.ref("account_journal_payment_credit_account_id"), transit
        )
        # Nenhuma conta criada pelo Odoo fora da planilha (999, "1.1.1.02." ...)
        accounts = (
            self.env["account.account"]
            .with_company(company)
            .search([("company_ids", "in", company.ids)])
        )
        outside = accounts.filtered(
            lambda account: len(account.code) != 15 and not account.code.endswith(".BR")
        )
        self.assertFalse(outside, outside.mapped("code"))
        self.assertEqual(transit.name, "CONTA TRANSITÓRIA TRANSFERÊNCIA ENTRE CONTAS")
