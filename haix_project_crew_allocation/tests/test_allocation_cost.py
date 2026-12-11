# Copyright 2026 Escodoo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import UserError, ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.project_crew_allocation.tests.common import (
    MON,
    TUE,
    AllocationCommon,
)


class AllocationCostCommon(AllocationCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.lodging = cls.env.ref("haix_project_crew_allocation.cost_type_lodging")
        cls.dinner = cls.env.ref("haix_project_crew_allocation.cost_type_dinner")
        cls.transport = cls.env.ref("haix_project_crew_allocation.cost_type_transport")
        cls.hotel_x = cls.env["res.partner"].create({"name": "Hotel X"})
        cls.ride_app = cls.env["res.partner"].create({"name": "Ride App"})
        # emp_a works twice on MON (morning and night) and once on TUE
        cls.a_mon_am = cls._alloc(cls.emp_a, MON, cls.shift_morning)
        cls.a_mon_night = cls._alloc(cls.emp_a, MON, cls.shift_night)
        cls.a_tue = cls._alloc(cls.emp_a, TUE, cls.shift_morning)
        cls.b_mon = cls._alloc(cls.emp_b, MON, cls.shift_morning)

    def _cost(self, allocation, cost_type, amount=100.0, partner=None):
        return self.env["project.task.allocation.cost"].create(
            {
                "allocation_id": allocation.id,
                "cost_type_id": cost_type.id,
                "partner_id": (partner or self.hotel_x).id,
                "amount": amount,
            }
        )


@tagged("post_install", "-at_install")
class TestAllocationCost(AllocationCostCommon):
    def test_cost_amount(self):
        self._cost(self.a_mon_am, self.lodging, 150.0)
        self._cost(self.a_mon_am, self.transport, 30.0, self.ride_app)
        self.assertEqual(self.a_mon_am.cost_amount, 180.0)

    def test_lodging_once_a_day(self):
        self._cost(self.a_mon_am, self.lodging)
        with self.assertRaises(ValidationError):
            self._cost(self.a_mon_night, self.lodging)
        # Another day and another employee are fine
        self._cost(self.a_tue, self.lodging)
        self._cost(self.b_mon, self.lodging)

    def test_dinner_once_per_shift(self):
        self._cost(self.a_mon_night, self.dinner, 30.0)
        with self.assertRaises(ValidationError):
            self._cost(self.a_mon_night, self.dinner, 30.0)
        self._cost(self.a_mon_am, self.dinner, 30.0)

    def test_transport_can_repeat(self):
        self._cost(self.a_mon_am, self.transport, 30.0, self.ride_app)
        self._cost(self.a_mon_am, self.transport, 25.0, self.ride_app)
        self.assertEqual(len(self.a_mon_am.cost_ids), 2)

    def test_supplier_required(self):
        with self.assertRaises(ValidationError):
            self.env["project.task.allocation.cost"].create(
                {
                    "allocation_id": self.a_mon_am.id,
                    "cost_type_id": self.lodging.id,
                    "amount": 100.0,
                }
            )

    def test_day_costs_on_other_shifts(self):
        cost = self._cost(self.a_mon_am, self.lodging)
        self.assertEqual(self.a_mon_night.day_cost_ids, cost)
        self.assertFalse(self.a_mon_am.day_cost_ids)
        self.assertFalse(self.a_tue.day_cost_ids)

    def test_costs_follow_substitution(self):
        cost = self._cost(self.a_mon_am, self.lodging)
        self.a_mon_am.employee_id = self.emp_c
        self.assertEqual(cost.employee_id, self.emp_c)

    def test_attributes(self):
        hazard = self.env.ref("haix_project_crew_allocation.attribute_hazard")
        self.a_mon_am.attribute_ids = hazard
        found = self.env["project.task.allocation"].search(
            [("attribute_ids", "in", hazard.ids)]
        )
        self.assertEqual(found, self.a_mon_am)


@tagged("post_install", "-at_install")
class TestAllocationCostWizard(AllocationCostCommon):
    def _wizard(self, allocations, employees, cost_type, **vals):
        return self.env["project.task.allocation.cost.wizard"].create(
            dict(
                {
                    "allocation_ids": [(6, 0, allocations.ids)],
                    "employee_ids": [(6, 0, employees.ids)],
                    "cost_type_id": cost_type.id,
                    "partner_id": self.hotel_x.id,
                    "amount": 150.0,
                },
                **vals,
            )
        )

    def test_lodging_one_per_employee_and_day(self):
        allocations = self.a_mon_am | self.a_mon_night | self.a_tue | self.b_mon
        self._wizard(allocations, self.emp_a, self.lodging).action_register_costs()
        costs = self.env["project.task.allocation.cost"].search(
            [
                ("cost_type_id", "=", self.lodging.id),
                ("allocation_id", "in", allocations.ids),
            ]
        )
        self.assertEqual(costs.allocation_id, self.a_mon_am | self.a_tue)
        self.assertEqual(sum(costs.mapped("amount")), 300.0)

    def test_skip_day_already_registered(self):
        self._cost(self.a_mon_night, self.lodging)
        allocations = self.a_mon_am | self.a_mon_night | self.a_tue
        self._wizard(allocations, self.emp_a, self.lodging).action_register_costs()
        self.assertEqual(
            self.env["project.task.allocation.cost"].search_count(
                [
                    ("cost_type_id", "=", self.lodging.id),
                    ("allocation_id", "in", allocations.ids),
                ]
            ),
            2,
        )

    def test_dinner_only_on_night_shift(self):
        allocations = self.a_mon_am | self.a_mon_night | self.a_tue
        wizard = self._wizard(
            allocations,
            self.emp_a,
            self.dinner,
            partner_id=False,
            amount=30.0,
            shift_ids=[(6, 0, self.shift_night.ids)],
        )
        self.assertEqual(wizard.allocation_count, 1)
        wizard.action_register_costs()
        self.assertEqual(self.a_mon_night.cost_ids.cost_type_id, self.dinner)
        self.assertFalse(self.a_mon_am.cost_ids)

    def test_nothing_to_register(self):
        self._cost(self.a_mon_am, self.lodging)
        wizard = self._wizard(self.a_mon_am, self.emp_a, self.lodging)
        with self.assertRaises(UserError):
            wizard.action_register_costs()

    def test_supplier_required(self):
        wizard = self._wizard(self.a_mon_am, self.emp_a, self.lodging, partner_id=False)
        with self.assertRaises(UserError):
            wizard.action_register_costs()

    def test_reimbursement_without_supplier(self):
        wizard = self._wizard(
            self.a_mon_am,
            self.emp_a,
            self.lodging,
            partner_id=False,
            reimbursement=True,
        )
        wizard.action_register_costs()
        self.assertTrue(self.a_mon_am.cost_ids.reimbursement)

    def test_action_from_allocations(self):
        action = (self.a_mon_am | self.b_mon).action_open_cost_wizard()
        self.assertEqual(action["res_model"], "project.task.allocation.cost.wizard")
        self.assertEqual(
            set(action["context"]["default_employee_ids"]),
            {self.emp_a.id, self.emp_b.id},
        )


@tagged("post_install", "-at_install")
class TestAllocationCostSend(AllocationCostCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        plan = cls.env["account.analytic.plan"].create({"name": "Projects Test"})
        cls.analytic = cls.env["account.analytic.account"].create(
            {"name": "Site 1", "plan_id": plan.id}
        )
        cls.project.account_id = cls.analytic
        cls.planner = new_test_user(
            cls.env,
            login="haix_planner",
            groups="base.group_user,project_crew_allocation.group_allocation_user",
        )

    def _send(self, costs):
        return costs.with_user(self.planner).action_send_to_finance()

    def test_send_creates_draft_bill_per_supplier(self):
        lodging_a = self._cost(self.a_mon_am, self.lodging, 150.0)
        lodging_b = self._cost(self.b_mon, self.lodging, 120.0)
        ride = self._cost(self.a_mon_am, self.transport, 30.0, self.ride_app)
        self._send(lodging_a | lodging_b | ride)
        costs = lodging_a | lodging_b | ride
        self.assertEqual(set(costs.mapped("state")), {"sent"})
        hotel_bill = lodging_a.move_id
        self.assertEqual(hotel_bill, lodging_b.move_id)
        self.assertNotEqual(hotel_bill, ride.move_id)
        self.assertEqual(hotel_bill.state, "draft")
        self.assertEqual(hotel_bill.move_type, "in_invoice")
        self.assertEqual(hotel_bill.partner_id, self.hotel_x)
        self.assertEqual(hotel_bill.amount_untaxed, 270.0)
        self.assertEqual(
            lodging_a.move_line_id.analytic_distribution,
            {str(self.analytic.id): 100},
        )
        self.assertIn(self.emp_a.name, lodging_a.move_line_id.name)

    def test_send_again_reuses_draft_bill(self):
        first = self._cost(self.a_mon_am, self.lodging, 150.0)
        self._send(first)
        second = self._cost(self.a_tue, self.lodging, 150.0)
        self._send(second)
        self.assertEqual(first.move_id, second.move_id)
        self.assertEqual(first.move_id.amount_untaxed, 300.0)

    def test_posted_bill_is_not_reused(self):
        first = self._cost(self.a_mon_am, self.lodging, 150.0)
        self._send(first)
        bill = first.move_id
        bill.invoice_date = MON
        bill.action_post()
        second = self._cost(self.a_tue, self.lodging, 150.0)
        self._send(second)
        self.assertNotEqual(second.move_id, bill)

    def test_supplier_required_to_send(self):
        dinner = self._cost(self.a_mon_night, self.dinner, 30.0)
        dinner.partner_id = False
        with self.assertRaises(UserError):
            self._send(dinner)

    def test_nothing_to_send(self):
        cost = self._cost(self.a_mon_am, self.lodging)
        self._send(cost)
        with self.assertRaises(UserError):
            self._send(cost)

    def test_sent_cost_is_locked(self):
        cost = self._cost(self.a_mon_am, self.lodging)
        self._send(cost)
        with self.assertRaises(UserError):
            cost.amount = 10.0
        with self.assertRaises(UserError):
            cost.unlink()
        with self.assertRaises(UserError):
            self.a_mon_am.employee_id = self.emp_c
        with self.assertRaises(UserError):
            self.a_mon_am.unlink()

    def test_archived_allocation_hides_its_costs(self):
        Cost = self.env["project.task.allocation.cost"]
        cost = self._cost(self.a_mon_am, self.lodging)
        self.a_mon_am.action_archive()
        self.assertFalse(cost.active)
        self.assertNotIn(cost, Cost.search([("project_id", "=", self.project.id)]))
        self.assertIn(cost, self.a_mon_am.cost_ids)
        with self.assertRaises(UserError):
            self._send(cost)
        self.a_mon_am.action_unarchive()
        self.assertTrue(cost.active)
        self._send(cost)
        self.assertEqual(cost.state, "sent")

    def test_archive_blocked_after_send(self):
        cost = self._cost(self.a_mon_am, self.lodging)
        self._send(cost)
        with self.assertRaises(UserError):
            self.a_mon_am.action_archive()
        self.assertTrue(cost.active)

    def test_line_removed_from_bill_frees_cost(self):
        cost = self._cost(self.a_mon_am, self.lodging)
        self._send(cost)
        bill = cost.move_id
        bill.write({"invoice_line_ids": [(2, cost.move_line_id.id)]})
        self.assertEqual(cost.state, "draft")
        cost.amount = 90.0
        self._send(cost)
        self.assertEqual(cost.move_id, bill)

    def _reimbursement(self, allocation, cost_type, amount, partner=False):
        return self.env["project.task.allocation.cost"].create(
            {
                "allocation_id": allocation.id,
                "cost_type_id": cost_type.id,
                "partner_id": partner and partner.id,
                "amount": amount,
                "reimbursement": True,
            }
        )

    def test_reimbursement_bill_goes_to_employee(self):
        # Lodging normally requires the supplier, not on a reimbursement
        lodging = self._reimbursement(self.a_mon_am, self.lodging, 140.0)
        dinner = self._reimbursement(self.a_mon_night, self.dinner, 30.0)
        hotel = self._cost(self.b_mon, self.lodging, 150.0)
        self._send(lodging | dinner | hotel)
        bill = lodging.move_id
        self.assertEqual(bill, dinner.move_id)
        self.assertEqual(bill.partner_id, self.emp_a.work_contact_id)
        self.assertEqual(bill.amount_untaxed, 170.0)
        self.assertIn("Site 1", bill.ref)
        self.assertNotEqual(hotel.move_id, bill)
        self.assertEqual(hotel.move_id.partner_id, self.hotel_x)

    def test_reimbursement_and_supplier_bills_apart(self):
        # Same payee would be impossible, but the reference keeps them apart
        reimbursement = self._reimbursement(self.a_mon_am, self.dinner, 30.0)
        self._send(reimbursement)
        supplier_bill_ref = reimbursement._get_bill_ref(
            self.project, self.a_mon_am.company_id, False
        )
        self.assertNotEqual(reimbursement.move_id.ref, supplier_bill_ref)

    def test_reimbursement_shows_supplier_on_line(self):
        cost = self._reimbursement(self.a_mon_night, self.dinner, 30.0, self.hotel_x)
        self._send(cost)
        self.assertIn("Hotel X", cost.move_line_id.name)

    def test_reimbursement_needs_work_contact(self):
        cost = self._reimbursement(self.a_mon_am, self.dinner, 30.0)
        self.emp_a.work_contact_id = False
        with self.assertRaises(UserError):
            self._send(cost)
