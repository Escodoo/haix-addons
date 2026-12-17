# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models

from odoo.addons.account.models.chart_template import template
from odoo.addons.l10n_br_coa.models.template_br_oca import (
    DEFAULT_TAX_TEMPLATES_ACCOUNTS,
)

# Conta da Haix para cada conta de imposto padrão do l10n_br_coa
# (l10n_br_coa/data/l10n_br_coa_tax_accounts.csv). Chave sem conta aqui
# continua com a conta ".GEN" que o l10n_br_coa cria, para revisão.
HAIX_TAX_ACCOUNTS = {
    "tax_icms_payable": "2.1.3.01.000010",
    "tax_icms_receivable": "1.1.3.04.000002",
    "tax_icms_sales_revenue": "3.1.4.03.000006",
    "tax_icms_purchase_expense": "3.1.4.03.000006",
    "tax_icmssn_payable": "2.1.3.01.000010",
    "tax_icms_st_payable": "2.1.3.01.000013",
    "tax_icms_fcp_payable": "2.1.3.01.000010",
    "tax_icms_fcp_receivable": "1.1.3.04.000002",
    "tax_icms_fcp_st_payable": "2.1.3.01.000013",
    "tax_ipi_payable": "2.1.3.01.000009",
    "tax_ipi_sales_revenue": "3.1.4.03.000005",
    "tax_ipi_purchase_expense": "3.1.4.03.000005",
    "tax_pis_payable": "2.1.3.01.000005",
    "tax_pis_receivable": "1.1.3.04.000013",
    "tax_pis_sales_revenue": "3.1.4.03.000003",
    "tax_pis_purchase_expense": "3.1.4.03.000003",
    "tax_pis_st_payable": "2.1.3.01.000005",
    "tax_pis_st_receivable": "1.1.3.04.000013",
    "tax_cofins_payable": "2.1.3.01.000006",
    "tax_cofins_receivable": "1.1.3.04.000012",
    "tax_cofins_sales_revenue": "3.1.4.03.000002",
    "tax_cofins_purchase_expense": "3.1.4.03.000002",
    "tax_cofins_st_payable": "2.1.3.01.000006",
    "tax_cofins_st_receivable": "1.1.3.04.000012",
    "tax_issqn_payable": "2.1.3.01.000017",
    "tax_issqn_receivable": "1.1.3.04.000016",
    "tax_issqn_sales_revenue_contra": "3.1.4.03.000001",
    "tax_issqn_credit_note_revenue": "3.1.4.03.000001",
    "tax_irpj_payable": "2.1.3.01.000001",
    "tax_irpj_wh_payable": "2.1.3.01.000003",
    "tax_irpj_wh_receivable": "1.1.3.04.000003",
    "tax_csll_payable": "2.1.3.01.000002",
    "tax_csll_wh_payable": "2.1.3.01.000007",
    "tax_csll_wh_receivable": "1.1.3.04.000007",
    "tax_inss_payable": "2.1.3.01.000020",
    "tax_inss_receivable": "1.1.3.04.000010",
    "tax_inss_wh_payable": "2.1.3.01.000019",
    "tax_inss_wh_receivable": "1.1.3.04.000010",
}

HAIX_COMPANY_PREFIXES = {
    "cash_account_code_prefix": "1.1.1.01.",
    "bank_account_code_prefix": "1.1.1.02.",
    "transfer_account_code_prefix": "1.1.1.01.",
}


# Contas que o Odoo criaria fora do plano (999, 999997, 999998, "1.1.1.01.")
# quando a empresa não as tem: apontadas para contas da planilha da Haix.
HAIX_COMPANY_ACCOUNTS = {
    "transfer_account_id": "account_template_haix_1_1_1_02_000099",
    "default_cash_difference_income_account_id": (
        "account_template_haix_5_1_1_01_000002"
    ),
    "default_cash_difference_expense_account_id": (
        "account_template_haix_4_2_3_06_000011"
    ),
    "account_journal_early_pay_discount_gain_account_id": (
        "account_template_haix_5_1_1_01_000002"
    ),
    "account_journal_early_pay_discount_loss_account_id": (
        "account_template_haix_5_2_1_04_000001"
    ),
    "income_currency_exchange_account_id": "account_template_haix_5_1_2_01_000001",
    "expense_currency_exchange_account_id": "account_template_haix_5_2_2_01_000001",
}

# Recebimentos e pagamentos pendentes (sem campo na empresa: o Odoo acha a
# conta pelo xmlid account.<empresa>_<chave>, que é repontado depois da carga).
HAIX_OUTSTANDING_ACCOUNTS = {
    "account_journal_payment_debit_account_id": "1.1.1.02.000099",
    "account_journal_payment_credit_account_id": "1.1.1.02.000099",
}


class AccountChartTemplate(models.AbstractModel):
    _inherit = "account.chart.template"

    @template("br_haix")
    def _get_br_haix_template_data(self):
        return {
            "name": self.env._("Plano de Contas Haix"),
            "parent": "br_oca",
            "visible": True,
            "code_digits": "15",
            "property_account_receivable_id": "account_template_haix_1_1_2_01_000001",
            "property_account_payable_id": "account_template_haix_2_1_2_01_000001",
            "property_account_income_categ_id": "account_template_haix_3_1_1_01_000001",
            "property_account_expense_categ_id": (
                "account_template_haix_4_2_3_06_000011"
            ),
        }

    @template("br_haix", "res.company")
    def _get_br_haix_res_company(self):
        return {
            self.env.company.id: {
                "account_journal_suspense_account_id": (
                    "account_template_haix_1_1_1_01_000002"
                ),
                **HAIX_COMPANY_ACCOUNTS,
            },
        }

    def _get_chart_template_data(self, template_code):
        data = super()._get_chart_template_data(template_code)
        if template_code == "br_haix":
            # Os dados do template pai (br_oca) são aplicados depois dos do
            # filho e trariam os prefixos 1.1.1.1. e 1.1.1.2.
            for company_data in data["res.company"].values():
                company_data.update(HAIX_COMPANY_PREFIXES)
        return data

    def _setup_utility_bank_accounts(self, template_code, company, template_data):
        res = super()._setup_utility_bank_accounts(
            template_code, company, template_data
        )
        if template_code == "br_haix" and not company.parent_id:
            self._set_haix_outstanding_accounts(company)
        return res

    def _set_haix_outstanding_accounts(self, company):
        """Aponta os recebimentos e pagamentos pendentes para a conta da Haix
        e remove as contas que o Odoo criou para eles, se ainda sem uso."""
        Account = self.env["account.account"].with_company(company)
        IrModelData = self.env["ir.model.data"].sudo()
        for xmlid_name, code in HAIX_OUTSTANDING_ACCOUNTS.items():
            account = Account.search(
                [("code", "=", code), ("company_ids", "in", company.ids)], limit=1
            )
            imd = IrModelData.search(
                [
                    ("module", "=", "account"),
                    ("name", "=", f"{company.id}_{xmlid_name}"),
                ]
            )
            if not account or not imd or imd.res_id == account.id:
                continue
            old_account = Account.browse(imd.res_id).exists()
            imd.res_id = account.id
            if not old_account:
                continue
            self.env["account.payment.method.line"].sudo().search(
                [("payment_account_id", "=", old_account.id)]
            ).payment_account_id = account
            in_use = self.env["account.move.line"].sudo().search_count(
                [("account_id", "=", old_account.id)], limit=1
            ) or IrModelData.search_count(
                [("model", "=", "account.account"), ("res_id", "=", old_account.id)]
            )
            if not in_use:
                old_account.unlink()

    @api.model
    def _populate_default_br_tax_accounts(
        self, company, flavor="cfc", review_suffix=".GEN", template_module="l10n_br_coa"
    ):
        created_accounts_refs = super()._populate_default_br_tax_accounts(
            company,
            flavor=flavor,
            review_suffix=review_suffix,
            template_module=template_module,
        )
        if company.chart_template != "br_haix":
            return created_accounts_refs

        Account = self.env["account.account"].with_company(company)
        haix_accounts = {}
        for key, code in HAIX_TAX_ACCOUNTS.items():
            account = Account.search(
                [("code", "=", code), ("company_ids", "in", company.ids)], limit=1
            )
            if account:
                haix_accounts[key] = account
        accounts = {**created_accounts_refs, **haix_accounts}

        # Refaz o vínculo dos impostos com as contas da Haix.
        for tax_template_xmlid, (
            inv_key,
            ref_key,
        ) in DEFAULT_TAX_TEMPLATES_ACCOUNTS.items():
            if inv_key not in haix_accounts and ref_key not in haix_accounts:
                continue
            tax_name = tax_template_xmlid.split(".")[1]
            tax = self.env.ref(
                f"{template_module}.{company.id}_{tax_name}", raise_if_not_found=False
            )
            if not tax:
                tax = self.env.ref(
                    f"account.{company.id}_{tax_name}", raise_if_not_found=False
                )
            if not tax:
                continue
            invoice_account = accounts.get(inv_key)
            refund_account = accounts.get(ref_key)
            tax.sudo()._update_repartition_lines(
                invoice_account.id if invoice_account else False,
                refund_account.id if refund_account else False,
            )

        self._unlink_unused_br_tax_accounts(company)
        return {key: account for key, account in accounts.items() if account.exists()}

    def _unlink_unused_br_tax_accounts(self, company):
        """Remove as contas de imposto geradas pelo l10n_br_coa (".GEN") e pelo
        l10n_br_account (".BR") que não ficaram em nenhum imposto."""
        generated = (
            self.env["account.account"]
            .with_company(company)
            .search(
                [
                    ("company_ids", "in", company.ids),
                    "|",
                    ("code", "=like", "%.GEN"),
                    ("code", "=like", "%.BR"),
                ]
            )
        )
        used = (
            self.env["account.tax.repartition.line"]
            .sudo()
            .search([("account_id", "in", generated.ids)])
            .account_id
        )
        unused = generated - used
        if (
            self.env["account.move.line"]
            .sudo()
            .search_count([("account_id", "in", unused.ids)], limit=1)
        ):
            return
        self.env["ir.model.data"].sudo().search(
            [("model", "=", "account.account"), ("res_id", "in", unused.ids)]
        ).unlink()
        unused.unlink()
