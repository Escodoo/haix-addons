# Copyright 2026 Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.misc import format_date


class ProjectTaskAllocationCost(models.Model):
    _name = "project.task.allocation.cost"
    _description = "Allocation Cost"
    _order = "allocation_date, employee_id, cost_type_id"

    allocation_id = fields.Many2one(
        comodel_name="project.task.allocation",
        required=True,
        index=True,
        ondelete="cascade",
    )
    # An archived allocation hides its costs from the report and from the
    # sending to finance; restoring the allocation brings them back.
    active = fields.Boolean(related="allocation_id.active", store=True)
    # Stored related fields: the costs follow the allocation, so on a
    # substitution they move to the employee who comes in.
    employee_id = fields.Many2one(
        related="allocation_id.employee_id", store=True, index=True
    )
    allocation_date = fields.Date(
        related="allocation_id.allocation_date", store=True, index=True
    )
    shift_id = fields.Many2one(related="allocation_id.shift_id", store=True)
    task_id = fields.Many2one(related="allocation_id.task_id", store=True)
    project_id = fields.Many2one(
        related="allocation_id.project_id", store=True, index=True
    )
    company_id = fields.Many2one(related="allocation_id.company_id", store=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    cost_type_id = fields.Many2one(
        comodel_name="project.allocation.cost.type",
        string="Cost Type",
        required=True,
        ondelete="restrict",
    )
    partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Supplier",
        help="For example, the hotel or the transport app.",
    )
    name = fields.Char(string="Description")
    amount = fields.Monetary(required=True)
    reimbursement = fields.Boolean(
        help="Paid by the employee: the bill goes to the employee, who must "
        "send the receipt through the portal.",
    )
    move_line_id = fields.Many2one(
        comodel_name="account.move.line",
        string="Bill Line",
        readonly=True,
        copy=False,
        index="btree_not_null",
        ondelete="set null",
    )
    move_id = fields.Many2one(
        related="move_line_id.move_id",
        string="Bill",
        groups="account.group_account_invoice",
    )
    state = fields.Selection(
        selection=[("draft", "To Send"), ("sent", "Sent to Finance")],
        compute="_compute_state",
        store=True,
        index=True,
    )

    @api.depends("move_line_id", "move_line_id.parent_state")
    def _compute_state(self):
        for cost in self:
            line = cost.sudo().move_line_id
            cost.state = "sent" if line and line.parent_state != "cancel" else "draft"

    def _check_not_sent(self):
        if self.filtered(lambda c: c.state == "sent"):
            raise UserError(
                _(
                    "This cost was already sent to finance. To change it, the "
                    "finance team must first remove its line from the draft bill."
                )
            )

    def write(self, vals):
        if set(vals) - {"move_line_id", "state"}:
            self._check_not_sent()
        return super().write(vals)

    def unlink(self):
        self._check_not_sent()
        return super().unlink()

    @api.onchange("cost_type_id")
    def _onchange_cost_type_id(self):
        if self.cost_type_id.default_amount and not self.amount:
            self.amount = self.cost_type_id.default_amount

    @api.constrains("cost_type_id", "partner_id", "reimbursement")
    def _check_partner(self):
        for cost in self:
            if (
                cost.cost_type_id.partner_required
                and not cost.reimbursement
                and not cost.partner_id
            ):
                raise ValidationError(
                    _("Inform the supplier of the cost %s.", cost.cost_type_id.name)
                )

    @api.model
    def _get_duplicate_domain(self, cost_type, allocation):
        """Domain of the costs that this one would repeat, or None when the
        type can repeat (one-off)."""
        domain = [("cost_type_id", "=", cost_type.id)]
        if cost_type.rule == "day":
            return domain + [
                ("employee_id", "=", allocation.employee_id.id),
                ("allocation_date", "=", allocation.allocation_date),
            ]
        if cost_type.rule == "shift":
            return domain + [("allocation_id", "=", allocation.id)]
        return None

    @api.constrains("cost_type_id", "allocation_id")
    def _check_duplicate(self):
        for cost in self:
            domain = self._get_duplicate_domain(cost.cost_type_id, cost.allocation_id)
            if domain and self.search_count(domain + [("id", "!=", cost.id)], limit=1):
                raise ValidationError(
                    _(
                        "%(employee)s already has %(type)s on %(day)s.",
                        employee=cost.employee_id.name,
                        type=cost.cost_type_id.name,
                        day=format_date(self.env, cost.allocation_date),
                    )
                )

    def _get_bill_line_name(self):
        self.ensure_one()
        parts = [
            self.cost_type_id.name,
            self.employee_id.name,
            format_date(self.env, self.allocation_date),
        ]
        if self.reimbursement and self.partner_id:
            parts.append(self.partner_id.name)
        if self.name:
            parts.append(self.name)
        return " - ".join(parts)

    def _get_payee(self):
        """Who receives the payment: the supplier or, on a reimbursement, the
        employee."""
        self.ensure_one()
        if self.reimbursement:
            # Read as superuser: planners may have no HR rights on employees
            contact = self.sudo().employee_id.work_contact_id
            return self.env["res.partner"].browse(contact.id)
        return self.partner_id

    def _prepare_bill_line(self):
        self.ensure_one()
        vals = {
            "name": self._get_bill_line_name(),
            "quantity": 1.0,
            "price_unit": self.amount,
        }
        product = self.cost_type_id.product_id
        if product:
            vals["product_id"] = product.id
        account = self.project_id.account_id
        if account:
            vals["analytic_distribution"] = {str(account.id): 100}
        return vals

    def _get_bill_ref(self, project, company, reimbursement):
        env = self.with_context(lang=company.partner_id.lang or "en_US").env
        if reimbursement:
            return env._("Reimbursement - %s", project.display_name)
        return env._("Allocation costs - %s", project.display_name)

    def _get_draft_bill(self, partner, project, company, reimbursement):
        """Draft bill of a previous send to the same payee and project, so the
        finance team gets one bill per hotel (or per employee, on a
        reimbursement) instead of one per send."""
        ref = self._get_bill_ref(project, company, reimbursement)
        Move = self.env["account.move"].sudo().with_company(company)
        move = Move.search(
            [
                ("move_type", "=", "in_invoice"),
                ("state", "=", "draft"),
                ("partner_id", "=", partner.id),
                ("company_id", "=", company.id),
                ("ref", "=", ref),
            ],
            limit=1,
        )
        return move or Move.create(
            {
                "move_type": "in_invoice",
                "partner_id": partner.id,
                "company_id": company.id,
                "ref": ref,
            }
        )

    def action_send_to_finance(self):
        """Create draft vendor bills, one per payee and project. The
        planning team has no accounting rights, so the bill is created as
        superuser: it stays in draft for the finance team to check."""
        costs = self.filtered(lambda c: c.state == "draft" and c.active)
        if not costs:
            raise UserError(
                _(
                    "Nothing to send: the selected costs were already sent to "
                    "finance or their allocations are archived."
                )
            )
        missing = costs.filtered(lambda c: not c.reimbursement and not c.partner_id)
        if missing:
            raise UserError(
                _(
                    "Inform the supplier before sending to finance:\n%s",
                    "\n".join(c._get_bill_line_name() for c in missing),
                )
            )
        no_contact = costs.filtered(lambda c: not c._get_payee())
        if no_contact:
            raise UserError(
                _(
                    "These employees have no work contact to receive the "
                    "reimbursement:\n%s",
                    "\n".join(sorted(set(no_contact.mapped("employee_id.name")))),
                )
            )
        groups = {}
        for cost in costs:
            key = (
                cost._get_payee(),
                cost.project_id,
                cost.company_id,
                cost.reimbursement,
            )
            groups.setdefault(key, self.browse())
            groups[key] |= cost
        moves = self.env["account.move"]
        for (partner, project, company, reimbursement), group in groups.items():
            move = group._get_draft_bill(partner, project, company, reimbursement)
            before = move.invoice_line_ids
            move.write(
                {
                    "invoice_line_ids": [
                        Command.create(cost._prepare_bill_line()) for cost in group
                    ]
                }
            )
            lines = (move.invoice_line_ids - before).sorted("id")
            for cost, line in zip(group, lines, strict=True):
                cost.move_line_id = line.id
            moves |= move
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": _(
                    "%(costs)s costs sent to finance in %(bills)s draft bills.",
                    costs=len(costs),
                    bills=len(moves),
                ),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
