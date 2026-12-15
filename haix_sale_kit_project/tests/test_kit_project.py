# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestKitProject(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        product = cls.env["product.product"]
        cls.platform = product.create(
            {"name": "Platform 2 m", "type": "consu", "is_storable": True}
        )
        cls.hoist = product.create(
            {"name": "Hoist 500 kg", "type": "consu", "is_storable": True}
        )
        cls.cable = product.create(
            {"name": "Steel Cable 40 m", "type": "consu", "is_storable": True}
        )
        cls.guardrail = product.create(
            {"name": "Guardrail", "type": "consu", "is_storable": True}
        )
        cls.balancim = product.create({"name": "Balancim 6 m", "type": "consu"})
        cls.default_bom = cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.balancim.product_tmpl_id.id,
                "type": "phantom",
                "bom_line_ids": [
                    Command.create({"product_id": cls.platform.id, "product_qty": 3}),
                    Command.create({"product_id": cls.hoist.id, "product_qty": 2}),
                    Command.create({"product_id": cls.cable.id, "product_qty": 2}),
                ],
            }
        )
        stock = cls.env.ref("stock.stock_location_stock")
        for component in (cls.platform, cls.hoist, cls.cable, cls.guardrail):
            cls.env["stock.quant"]._update_available_quantity(component, stock, 50)
        cls.customer = cls.env["res.partner"].create({"name": "Construction Job"})

    def _order(self):
        return self.env["sale.order"].create(
            {
                "partner_id": self.customer.id,
                "order_line": [
                    Command.create(
                        {"product_id": self.balancim.id, "product_uom_qty": 1}
                    )
                ],
            }
        )

    def _components(self, order):
        return {
            move.product_id: move.product_uom_qty for move in order.picking_ids.move_ids
        }

    def test_default_kit_without_composition(self):
        order = self._order()
        order.action_confirm()
        self.assertEqual(
            self._components(order),
            {self.platform: 3, self.hoist: 2, self.cable: 2},
        )

    def test_create_project_composition_copies_the_kit(self):
        order = self._order()
        line = order.order_line
        action = line.action_haix_create_project_bom()
        bom = self.env["mrp.bom"].browse(action["res_id"])
        self.assertEqual(line.haix_bom_id, bom)
        self.assertNotEqual(bom, self.default_bom)
        self.assertEqual(bom.haix_sale_line_id, line)
        self.assertEqual(bom.haix_order_id, order)
        self.assertIn(order.name, bom.code)
        self.assertEqual(
            bom.bom_line_ids.mapped("product_id"),
            self.platform | self.hoist | self.cable,
        )
        # the default kit is still the one found for new orders
        found = self.env["mrp.bom"]._bom_find(self.balancim, bom_type="phantom")
        self.assertEqual(found[self.balancim], self.default_bom)

    def test_project_composition_drives_the_delivery(self):
        order = self._order()
        line = order.order_line
        line.action_haix_create_project_bom()
        bom = line.haix_bom_id
        bom.bom_line_ids.filtered(lambda bl: bl.product_id == self.cable).unlink()
        bom.bom_line_ids = [
            Command.create({"product_id": self.guardrail.id, "product_qty": 4})
        ]
        order.action_confirm()
        self.assertEqual(
            self._components(order),
            {self.platform: 3, self.hoist: 2, self.guardrail: 4},
        )
        picking = order.picking_ids
        picking.action_assign()
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertEqual(line.qty_delivered, 1)

    def test_partial_delivery_is_not_delivered(self):
        order = self._order()
        order.order_line.action_haix_create_project_bom()
        order.action_confirm()
        picking = order.picking_ids
        picking.action_assign()
        platform_move = picking.move_ids.filtered(
            lambda m: m.product_id == self.platform
        )
        platform_move.quantity = 3
        (picking.move_ids - platform_move).quantity = 0
        picking.with_context(cancel_backorder=False)._action_done()
        self.assertEqual(order.order_line.qty_delivered, 0)

    def test_increase_quantity_uses_the_composition(self):
        order = self._order()
        line = order.order_line
        line.action_haix_create_project_bom()
        line.haix_bom_id.bom_line_ids.filtered(
            lambda bl: bl.product_id == self.cable
        ).unlink()
        order.action_confirm()
        line.product_uom_qty = 2
        moves = order.picking_ids.move_ids.filtered(lambda m: m.state != "cancel")
        self.assertEqual(
            sum(
                moves.filtered(lambda m: m.product_id == self.platform).mapped(
                    "product_uom_qty"
                )
            ),
            6,
        )
        self.assertFalse(moves.filtered(lambda m: m.product_id == self.cable))

    def test_composition_of_another_product_is_refused(self):
        other_bom = self.env["mrp.bom"].create(
            {
                "product_tmpl_id": self.guardrail.product_tmpl_id.id,
                "type": "phantom",
                "bom_line_ids": [Command.create({"product_id": self.cable.id})],
            }
        )
        order = self._order()
        with self.assertRaises(UserError):
            order.order_line.haix_bom_id = other_bom

    def test_composition_only_before_confirming(self):
        order = self._order()
        order.action_confirm()
        with self.assertRaises(UserError):
            order.order_line.action_haix_create_project_bom()
