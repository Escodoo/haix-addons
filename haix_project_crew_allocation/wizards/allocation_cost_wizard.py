# Copyright 2026 Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ProjectTaskAllocationCostWizard(models.TransientModel):
    _name = "project.task.allocation.cost.wizard"
    _description = "Register Allocation Costs"

    allocation_ids = fields.Many2many(
        comodel_name="project.task.allocation",
        relation="haix_allocation_cost_wizard_allocation_rel",
        column1="wizard_id",
        column2="allocation_id",
        string="Allocations",
    )
    employee_ids = fields.Many2many(
        comodel_name="hr.employee",
        relation="haix_allocation_cost_wizard_employee_rel",
        column1="wizard_id",
        column2="employee_id",
        string="Employees",
        help="Only the allocations of these employees receive the cost.",
    )
    shift_ids = fields.Many2many(
        comodel_name="project.allocation.shift",
        relation="haix_allocation_cost_wizard_shift_rel",
        column1="wizard_id",
        column2="shift_id",
        string="Shifts",
        help="Leave empty for all shifts. For example, choose the night shift "
        "to register the dinner.",
    )
    cost_type_id = fields.Many2one(
        comodel_name="project.allocation.cost.type",
        string="Cost Type",
        required=True,
    )
    rule = fields.Selection(related="cost_type_id.rule")
    partner_required = fields.Boolean(related="cost_type_id.partner_required")
    partner_id = fields.Many2one(comodel_name="res.partner", string="Supplier")
    reimbursement = fields.Boolean(
        help="Paid by the employee: the bill goes to the employee.",
    )
    name = fields.Char(string="Description")
    amount = fields.Float(required=True)
    allocation_count = fields.Integer(compute="_compute_allocation_count")

    @api.depends("allocation_ids", "employee_ids", "shift_ids")
    def _compute_allocation_count(self):
        for wizard in self:
            wizard.allocation_count = len(wizard._get_allocations())

    @api.onchange("cost_type_id")
    def _onchange_cost_type_id(self):
        if self.cost_type_id.default_amount:
            self.amount = self.cost_type_id.default_amount

    def _get_allocations(self):
        self.ensure_one()
        allocations = self.allocation_ids.filtered(
            lambda a: a.employee_id in self.employee_ids
        )
        if self.shift_ids:
            allocations = allocations.filtered(lambda a: a.shift_id in self.shift_ids)
        return allocations.sorted(lambda a: (a.allocation_date, a.date_start or a.id))

    def _get_targets(self):
        """Allocations that receive the cost, skipping the ones that already
        have it. Once a day: the first allocation of each employee and day."""
        Cost = self.env["project.task.allocation.cost"]
        targets = self.env["project.task.allocation"]
        days = set()
        for allocation in self._get_allocations():
            if self.rule == "day":
                day = (allocation.employee_id, allocation.allocation_date)
                if day in days:
                    continue
                days.add(day)
            domain = Cost._get_duplicate_domain(self.cost_type_id, allocation)
            if domain and Cost.search_count(domain, limit=1):
                continue
            targets |= allocation
        return targets

    def action_register_costs(self):
        self.ensure_one()
        if self.partner_required and not self.reimbursement and not self.partner_id:
            raise UserError(_("Inform the supplier."))
        targets = self._get_targets()
        if not targets:
            raise UserError(
                _("No allocation to register: they already have this cost.")
            )
        self.env["project.task.allocation.cost"].create(
            [
                {
                    "allocation_id": allocation.id,
                    "cost_type_id": self.cost_type_id.id,
                    "partner_id": self.partner_id.id,
                    "reimbursement": self.reimbursement,
                    "name": self.name,
                    "amount": self.amount,
                }
                for allocation in targets
            ]
        )
        return {"type": "ir.actions.act_window_close"}
