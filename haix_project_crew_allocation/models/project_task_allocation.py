# Copyright 2026 Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ProjectTaskAllocation(models.Model):
    _inherit = "project.task.allocation"

    job_id = fields.Many2one(
        related="employee_id.job_id",
        string="Job Position",
        store=True,
    )
    cost_ids = fields.One2many(
        comodel_name="project.task.allocation.cost",
        inverse_name="allocation_id",
        string="Costs",
        context={"active_test": False},
    )
    day_cost_ids = fields.One2many(
        comodel_name="project.task.allocation.cost",
        string="Other Costs of the Day",
        compute="_compute_day_cost_ids",
        help="Costs of the same employee on the same day, registered on other "
        "shifts.",
    )
    currency_id = fields.Many2one(related="company_id.currency_id")
    cost_amount = fields.Monetary(
        string="Cost",
        compute="_compute_cost_amount",
        store=True,
    )
    attribute_ids = fields.Many2many(
        comodel_name="project.allocation.attribute",
        relation="project_task_allocation_attribute_rel",
        column1="allocation_id",
        column2="attribute_id",
        string="Attributes",
        help="Conditions of the allocation for HR, such as hazard pay or "
        "transfer allowance.",
    )

    @api.depends("cost_ids.amount")
    def _compute_cost_amount(self):
        for allocation in self:
            allocation.cost_amount = sum(allocation.cost_ids.mapped("amount"))

    @api.depends("employee_id", "allocation_date")
    def _compute_day_cost_ids(self):
        Cost = self.env["project.task.allocation.cost"]
        for allocation in self:
            if not (allocation.id and allocation.employee_id):
                allocation.day_cost_ids = Cost
                continue
            allocation.day_cost_ids = Cost.search(
                [
                    ("employee_id", "=", allocation.employee_id.id),
                    ("allocation_date", "=", allocation.allocation_date),
                    ("allocation_id", "!=", allocation.id),
                ]
            )

    def _check_costs_not_sent(self):
        costs = self.with_context(active_test=False).cost_ids
        if costs.filtered(lambda c: c.state == "sent"):
            raise UserError(
                _(
                    "This allocation has costs already sent to finance. To change "
                    "the employee, day or task, or to archive or delete the "
                    "allocation, the finance team must first remove these costs "
                    "from the draft bill."
                )
            )

    def write(self, vals):
        if {"employee_id", "allocation_date", "task_id", "active"} & set(vals):
            self._check_costs_not_sent()
        return super().write(vals)

    def unlink(self):
        self._check_costs_not_sent()
        return super().unlink()

    def action_open_cost_wizard(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Register Costs"),
            "res_model": "project.task.allocation.cost.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_allocation_ids": self.ids,
                "default_employee_ids": self.mapped("employee_id").ids,
            },
        }
