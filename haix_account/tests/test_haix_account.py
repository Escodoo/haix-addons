# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import timedelta
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestHaixAccount(AccountTestInvoicingCommon):
    chart_template = "generic_coa"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.group = cls.env.ref("haix_account.group_vendor_bill_without_purchase")
        cls.env.user.groups_id = [Command.unlink(cls.group.id)]

    def _receivable_line(self, invoice):
        return invoice.line_ids.filtered(
            lambda line: line.account_type == "asset_receivable"
        )

    def test_due_date_locked_and_expected_date_rescheduled(self):
        invoice = self.init_invoice("out_invoice", products=self.product_a, post=True)
        line = self._receivable_line(invoice)
        self.assertEqual(line.expected_payment_date, line.date_maturity)
        self.assertFalse(line.is_rescheduled)
        with self.assertRaises(UserError):
            line.date_maturity = line.date_maturity + timedelta(days=5)
        due_date = line.date_maturity
        new_date = due_date + timedelta(days=10)
        wizard = (
            self.env["account.move.line.reschedule"]
            .with_context(active_model="account.move.line", active_ids=line.ids)
            .create({"expected_payment_date": new_date, "reason": "Customer asked"})
        )
        wizard.action_reschedule()
        self.assertEqual(line.date_maturity, due_date)
        self.assertEqual(line.expected_payment_date, new_date)
        self.assertTrue(line.is_rescheduled)
        self.env.flush_all()
        cash_flow = self.env["mis.cash_flow"].search([("move_line_id", "=", line.id)])
        self.assertEqual(cash_flow.date, new_date)

    def test_due_date_editable_in_draft(self):
        invoice = self.init_invoice("out_invoice", products=self.product_a)
        line = self._receivable_line(invoice)
        new_date = line.date_maturity + timedelta(days=45)
        line.date_maturity = new_date
        self.assertEqual(line.date_maturity, new_date)
        self.assertEqual(line.expected_payment_date, new_date)

    def test_vendor_bill_requires_purchase_order(self):
        bill = self.init_invoice("in_invoice", products=self.product_a)
        with self.assertRaises(UserError):
            bill.action_post()
        self.env.user.groups_id = [Command.link(self.group.id)]
        bill.action_post()
        self.assertEqual(bill.state, "posted")

    def test_vendor_bill_from_purchase_order(self):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.partner_a.id,
                "order_line": [
                    Command.create(
                        {"product_id": self.product_a.id, "product_qty": 1.0}
                    )
                ],
            }
        )
        order.button_confirm()
        order.order_line.qty_received = 1.0
        order.action_create_invoice()
        bill = order.invoice_ids
        bill.invoice_date = fields.Date.today()
        bill.action_post()
        self.assertEqual(bill.state, "posted")

    def test_vendor_bill_without_purchase_in_exempt_journal(self):
        journal = self.company_data["default_journal_purchase"].copy(
            {"name": "Recurring Contracts", "code": "CREC"}
        )
        journal.allow_bill_without_purchase = True
        bill = self.init_invoice("in_invoice", products=self.product_a)
        bill.journal_id = journal
        bill.action_post()
        self.assertEqual(bill.state, "posted")

    def test_invoice_analytic_accounts_on_receivable(self):
        plan = self.env["account.analytic.plan"].create({"name": "Job Sheet"})
        sheet = self.env["account.analytic.account"].create(
            {"name": "050200", "plan_id": plan.id}
        )
        department = self.env["account.analytic.account"].create(
            {"name": "Engineering", "plan_id": plan.id}
        )
        invoice = self.init_invoice("out_invoice", products=self.product_a)
        invoice.invoice_line_ids.analytic_distribution = {
            f"{sheet.id},{department.id}": 100
        }
        invoice.operational_date = fields.Date.to_date("2026-11-30")
        invoice.action_post()
        line = self._receivable_line(invoice)
        self.assertEqual(line.invoice_analytic_account_ids, sheet | department)
        self.assertEqual(line.operational_date, invoice.operational_date)
        found = self.env["account.move.line"].search(
            [("invoice_analytic_account_ids", "in", sheet.ids)]
        )
        self.assertIn(line, found)

    def test_auto_send_invoice_to_billing_contact(self):
        journal = self.company_data["default_journal_sale"]
        journal.auto_send_invoice = True
        contact = self.env["res.partner"].create(
            {"name": "Billing JSF", "email": "billing@jsf.example.com"}
        )
        invoice = self.init_invoice("out_invoice", products=self.product_a)
        invoice.billing_partner_id = contact
        invoice.action_post()
        self.env["account.move"]._cron_send_invoices()
        self.assertTrue(invoice.invoice_auto_sent)
        mail = self.env["mail.mail"].search(
            [("model", "=", "account.move"), ("res_id", "=", invoice.id)]
        )
        self.assertEqual(mail.recipient_ids, contact)
        self.assertNotIn(invoice.partner_id, mail.recipient_ids)

    def _reminder_invoice(self, due_days):
        contact = self.env["res.partner"].create(
            {"name": "Billing JSF", "email": "billing@jsf.example.com"}
        )
        invoice = self.init_invoice("out_invoice", products=self.product_a)
        invoice.billing_partner_id = contact
        invoice.invoice_payment_term_id = False
        invoice.invoice_date_due = fields.Date.today() + timedelta(days=due_days)
        invoice.action_post()
        # the automation runs from its crons, as superuser
        automation = self.env.ref("haix_account.automation_payment_reminder").sudo()
        if automation.state == "draft":
            automation.start_automation()
        automation.run_automation()
        record = (
            self.env["automation.record"]
            .sudo()
            .search(
                [("configuration_id", "=", automation.id), ("res_id", "=", invoice.id)]
            )
        )
        return invoice, record

    def _reminder_step(self, record, xmlid):
        step = self.env.ref(f"haix_account.{xmlid}")
        return record.automation_step_ids.filtered(
            lambda s: s.configuration_step_id == step
        )

    def test_payment_reminder_before_due_date_to_billing_contact(self):
        # due in 2 days, so that the reminder is still ahead whatever the time
        # of the run (it is scheduled at 12:00 UTC of the day before)
        invoice, record = self._reminder_invoice(2)
        before = self._reminder_step(record, "automation_payment_reminder_before")
        self.assertEqual(before.state, "scheduled")
        before.scheduled_date = fields.Datetime.now() - timedelta(minutes=1)
        self.env["automation.record.step"].sudo()._cron_automation_steps()
        self.assertEqual(before.state, "done", before.error_trace)
        mail = self.env["mail.mail"].search(
            [("model", "=", "account.move"), ("res_id", "=", invoice.id)]
        )
        self.assertEqual(mail.recipient_ids, invoice.billing_partner_id)
        self.assertIn(mail.mail_message_id, invoice.message_ids)
        self.assertIn(
            before.configuration_step_id.name,
            invoice.commercial_partner_id.message_ids[:1].body,
        )
        overdue = record.automation_step_ids - before
        self.assertEqual(set(overdue.mapped("state")), {"scheduled"})

    def test_overdue_invoice_gets_only_the_latest_reminder(self):
        invoice, record = self._reminder_invoice(-7)
        states = {
            xmlid: self._reminder_step(record, xmlid).state
            for xmlid in (
                "automation_payment_reminder_before",
                "automation_payment_reminder_1",
                "automation_payment_reminder_5",
                "automation_payment_reminder_10",
            )
        }
        self.assertEqual(
            states,
            {
                "automation_payment_reminder_before": "rejected",
                "automation_payment_reminder_1": "rejected",
                "automation_payment_reminder_5": "done",
                "automation_payment_reminder_10": "scheduled",
            },
        )

    def test_paid_invoice_gets_no_more_reminders(self):
        invoice, record = self._reminder_invoice(-2)
        first = self._reminder_step(record, "automation_payment_reminder_1")
        self.assertEqual(first.state, "done")
        self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=invoice.ids
        ).create({})._create_payments()
        self.assertEqual(invoice.payment_state, invoice._get_invoice_in_payment_state())
        second = self._reminder_step(record, "automation_payment_reminder_5")
        second.scheduled_date = fields.Datetime.now() - timedelta(minutes=1)
        self.env["automation.record.step"].sudo()._cron_automation_steps()
        self.assertEqual(second.state, "rejected")

    def test_turning_auto_send_on_does_not_resend_past_invoices(self):
        journal = self.company_data["default_journal_sale"]
        old_invoice = self.init_invoice(
            "out_invoice", products=self.product_a, post=True
        )
        journal.auto_send_invoice = True
        self.assertTrue(old_invoice.invoice_auto_sent)
        self.assertNotIn(old_invoice, self.env["account.move"]._cron_send_invoices())

    def test_auto_send_boleto_when_payment_order_is_uploaded(self):
        self.env.user.groups_id = [
            Command.link(self.env.ref("account_payment_order.group_account_payment").id)
        ]
        journal = self.company_data["default_journal_sale"]
        journal.auto_send_boleto = True
        contact = self.env["res.partner"].create(
            {"name": "Billing JSF", "email": "billing@jsf.example.com"}
        )
        bank_journal = self.company_data["default_journal_bank"]
        mode = self.env["account.payment.mode"].create(
            {
                "name": "Boleto Test",
                "payment_method_id": self.env.ref(
                    "account.account_payment_method_manual_in"
                ).id,
                "bank_account_link": "fixed",
                "fixed_journal_id": bank_journal.id,
                "payment_order_ok": True,
            }
        )
        invoice = self.init_invoice("out_invoice", products=self.product_a)
        invoice.billing_partner_id = contact
        invoice.payment_mode_id = mode
        invoice.action_post()
        invoice.create_account_payment_line()
        order = invoice.line_ids.payment_line_ids.order_id
        self.assertTrue(order)
        self.assertFalse(self.env["account.move"]._cron_send_boletos())
        order.state = "uploaded"
        self.assertIn(invoice, self.env["account.move"]._cron_send_boletos())
        self.assertTrue(invoice.boleto_auto_sent)

    def test_payment_reminder_attaches_fiscal_report(self):
        report = self.env["ir.attachment"].create(
            {"name": "DANFSe.pdf", "raw": b"%PDF-1.4", "mimetype": "application/pdf"}
        )
        with patch.object(
            self.registry["account.move"],
            "_get_fiscal_report_attachments",
            lambda move: report,
        ):
            invoice, record = self._reminder_invoice(-2)
        first = self._reminder_step(record, "automation_payment_reminder_1")
        self.assertEqual(first.state, "done", first.error_trace)
        mail = self.env["mail.mail"].search(
            [("model", "=", "account.move"), ("res_id", "=", invoice.id)]
        )
        self.assertEqual(mail.recipient_ids, invoice.billing_partner_id)
        self.assertIn(report, mail.attachment_ids)

    def test_payment_reminder_without_fiscal_report(self):
        invoice, record = self._reminder_invoice(-2)
        first = self._reminder_step(record, "automation_payment_reminder_1")
        self.assertEqual(first.state, "done", first.error_trace)
        mail = self.env["mail.mail"].search(
            [("model", "=", "account.move"), ("res_id", "=", invoice.id)]
        )
        self.assertFalse(mail.attachment_ids)

    def _sale_order(self, customer):
        return self.env["sale.order"].create(
            {
                "partner_id": customer.id,
                "order_line": [
                    Command.create(
                        {"product_id": self.product_a.id, "product_uom_qty": 1}
                    )
                ],
            }
        )

    def test_billing_contact_from_invoice_address(self):
        customer = self.env["res.partner"].create(
            {"name": "KIR Engenharia", "is_company": True}
        )
        billing = self.env["res.partner"].create(
            {
                "name": "Marina",
                "type": "invoice",
                "parent_id": customer.id,
                "email": "marina@kir.example.com",
            }
        )
        order = self._sale_order(customer)
        self.assertEqual(order.partner_invoice_id, billing)
        self.assertEqual(order.billing_partner_id, billing)
        other = self.env["res.partner"].create(
            {"name": "Other Billing", "email": "other@example.com"}
        )
        order.billing_partner_id = other
        self.assertEqual(order.billing_partner_id, other)

    def test_billing_contact_empty_without_invoice_address(self):
        customer = self.env["res.partner"].create(
            {"name": "JSF Construtora", "is_company": True}
        )
        order = self._sale_order(customer)
        self.assertEqual(order.partner_invoice_id, customer)
        self.assertFalse(order.billing_partner_id)

    def test_sale_order_confirmation_requires_contacts(self):
        customer = self.env["res.partner"].create(
            {"name": "JSF Construtora", "is_company": True}
        )
        order = self._sale_order(customer).with_context(test_haix_sale_contacts=True)
        with self.assertRaises(UserError):
            order.action_confirm()
        order.billing_partner_id = self.env["res.partner"].create(
            {"name": "Billing JSF", "email": "billing@jsf.example.com"}
        )
        with self.assertRaises(UserError):
            order.action_confirm()
        order.measurement_partner_id = self.env["res.partner"].create(
            {"name": "Engineer JSF", "parent_id": customer.id}
        )
        order.action_confirm()
        self.assertEqual(order.state, "sale")
