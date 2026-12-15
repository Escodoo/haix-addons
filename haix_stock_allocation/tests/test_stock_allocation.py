# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestStockAllocation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.report = cls.env["haix.stock.allocation.report"]
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.env.company.id)], limit=1
        )
        cls.stock = cls.warehouse.lot_stock_id
        cls.hoist = cls.env["product.product"].create(
            {"name": "Hoist 800 kg", "type": "consu", "is_storable": True}
        )
        cls.env["stock.quant"]._update_available_quantity(cls.hoist, cls.stock, 10)
        cls.customer_a = cls.env["res.partner"].create({"name": "Job A"})
        cls.customer_b = cls.env["res.partner"].create({"name": "Job B"})

    def _order(self, partner, qty):
        order = self.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "warehouse_id": self.warehouse.id,
                "order_line": [
                    Command.create(
                        {"product_id": self.hoist.id, "product_uom_qty": qty}
                    )
                ],
            }
        )
        order.action_confirm()
        order.picking_ids.action_assign()
        return order

    def _rows(self, **domain):
        self.env.flush_all()
        return self.report.search(
            [("product_id", "=", self.hoist.id)]
            + [(field, "=", value) for field, value in domain.items()]
        )

    def test_reserved_for_the_customer_and_order(self):
        order = self._order(self.customer_a, 3)
        row = self._rows(order_id=order.id)
        self.assertEqual(row.status, "reserved")
        self.assertEqual(row.kind, "sale")
        self.assertEqual(row.partner_id, self.customer_a)
        self.assertEqual(row.location_id, self.stock)
        self.assertEqual(row.picking_id, order.picking_ids)
        self.assertAlmostEqual(row.quantity, 3)

    def test_part_waiting_for_stock(self):
        self._order(self.customer_a, 3)
        order = self._order(self.customer_b, 9)
        rows = self._rows(order_id=order.id)
        reserved = rows.filtered(lambda r: r.status == "reserved")
        waiting = rows.filtered(lambda r: r.status == "waiting")
        self.assertAlmostEqual(reserved.quantity, 7)
        self.assertAlmostEqual(waiting.quantity, 2)
        self.assertEqual(waiting.partner_id, self.customer_b)

    def test_delivered_moves_leave_the_report(self):
        order = self._order(self.customer_a, 3)
        picking = order.picking_ids
        picking.move_ids.quantity = 3
        picking.button_validate()
        self.assertFalse(self._rows(order_id=order.id))

    def test_rented_equipment_at_the_customer(self):
        at_customer = self.env["stock.location"].create(
            {
                "name": "At Customer",
                "usage": "internal",
                "location_id": self.warehouse.view_location_id.id,
            }
        )
        self.warehouse.rental_out_location_id = at_customer
        self.env["stock.quant"]._update_available_quantity(self.hoist, at_customer, 2)
        move = self.env["stock.move"].create(
            {
                "name": "Return of the rental",
                "product_id": self.hoist.id,
                "product_uom_qty": 2,
                "product_uom": self.hoist.uom_id.id,
                "location_id": at_customer.id,
                "location_dest_id": self.stock.id,
                "partner_id": self.customer_b.id,
            }
        )
        move._action_confirm()
        move._action_assign()
        row = self._rows(move_id=move.id)
        self.assertEqual(row.status, "at_customer")
        self.assertEqual(row.kind, "rental")
        self.assertEqual(row.partner_id, self.customer_b)
        self.assertEqual(row.location_id, at_customer)
        self.assertAlmostEqual(row.quantity, 2)
