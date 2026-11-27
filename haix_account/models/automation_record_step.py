# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class AutomationRecordStep(models.Model):
    _inherit = "automation.record.step"

    def _run_mail(self):
        """Keep the payment reminder history on the customer.

        The automation logs the mail on the invoice only.
        """
        res = super()._run_mail()
        record = self.record_id.resource_ref
        if not self.is_test and record and record._name == "account.move":
            record._log_payment_reminder(self.configuration_step_id.name)
        return res

    def _run_mail_context(self):
        """The reminders go out with the printed fiscal document attached."""
        res = super()._run_mail_context()
        if self.record_id.model == "account.move":
            res["haix_attach_fiscal_report"] = True
        return res
