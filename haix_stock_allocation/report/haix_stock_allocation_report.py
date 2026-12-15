# Copyright 2026 - TODAY, Wesley Oliveira <wesley.oliveira@escodoo.com.br>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models, tools


class HaixStockAllocationReport(models.Model):
    """One row per reserved move line and per part of a move still waiting for
    stock, with the customer and the order it is for.

    The forecast report of the product only counts the moves that leave the
    warehouse. The rental locations of Haix (available and at the customer)
    are inside the warehouse, so a rental delivery is an internal move there
    and its reservation does not show. This report lists every open move.
    """

    _name = "haix.stock.allocation.report"
    _description = "Stock Allocation"
    _auto = False
    _order = "date, id"

    status = fields.Selection(
        [
            ("reserved", "Reserved"),
            ("waiting", "Waiting for Stock"),
            ("at_customer", "At the Customer"),
        ],
        readonly=True,
        help="Reserved: the quantity is held in the location for the move. "
        "Waiting for Stock: demanded but not reserved yet. At the Customer: "
        "rented equipment expected back.",
    )
    kind = fields.Selection(
        [
            ("rental", "Rental"),
            ("sale", "Sale"),
            ("receipt", "Receipt"),
            ("internal", "Internal"),
        ],
        readonly=True,
    )
    product_id = fields.Many2one("product.product", readonly=True)
    product_tmpl_id = fields.Many2one(
        "product.template", string="Product Template", readonly=True
    )
    lot_id = fields.Many2one("stock.lot", string="Lot/Serial Number", readonly=True)
    location_id = fields.Many2one(
        "stock.location",
        string="Location",
        readonly=True,
        help="Where the quantity is reserved or will be taken from.",
    )
    location_dest_id = fields.Many2one(
        "stock.location", string="Destination", readonly=True
    )
    quantity = fields.Float(readonly=True, digits="Product Unit of Measure")
    uom_id = fields.Many2one("uom.uom", string="Unit", readonly=True)
    partner_id = fields.Many2one("res.partner", string="Customer", readonly=True)
    order_id = fields.Many2one("sale.order", string="Sale Order", readonly=True)
    picking_id = fields.Many2one("stock.picking", string="Transfer", readonly=True)
    picking_type_id = fields.Many2one(
        "stock.picking.type", string="Operation Type", readonly=True
    )
    move_id = fields.Many2one("stock.move", string="Stock Move", readonly=True)
    date = fields.Datetime(string="Scheduled Date", readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)

    def _query(self):
        return """
            WITH moves AS (
                SELECT
                    sm.id,
                    sm.product_id,
                    sm.product_qty,
                    sm.location_id,
                    sm.location_dest_id,
                    sm.picking_id,
                    sm.picking_type_id,
                    sm.date,
                    sm.company_id,
                    COALESCE(sol.order_id, pg.sale_id) AS order_id,
                    COALESCE(so.partner_id, sp.partner_id, sm.partner_id)
                        AS partner_id,
                    EXISTS (
                        SELECT 1 FROM stock_warehouse wh
                        WHERE wh.rental_out_location_id = sm.location_id
                    ) AS from_customer,
                    CASE
                        WHEN EXISTS (
                            SELECT 1 FROM stock_warehouse wh
                            WHERE wh.rental_out_location_id
                                IN (sm.location_id, sm.location_dest_id)
                        ) THEN 'rental'
                        WHEN dest.usage = 'customer' THEN 'sale'
                        WHEN src.usage = 'supplier' THEN 'receipt'
                        ELSE 'internal'
                    END AS kind,
                    COALESCE((
                        SELECT SUM(sml.quantity_product_uom)
                        FROM stock_move_line sml
                        WHERE sml.move_id = sm.id
                    ), 0.0) AS reserved_qty
                FROM stock_move sm
                JOIN stock_location src ON src.id = sm.location_id
                JOIN stock_location dest ON dest.id = sm.location_dest_id
                LEFT JOIN stock_picking sp ON sp.id = sm.picking_id
                LEFT JOIN procurement_group pg ON pg.id = sm.group_id
                LEFT JOIN sale_order_line sol ON sol.id = sm.sale_line_id
                LEFT JOIN sale_order so ON so.id = COALESCE(sol.order_id, pg.sale_id)
                WHERE sm.state NOT IN ('draft', 'done', 'cancel')
                    AND sm.scrapped IS NOT TRUE
            ),
            rows AS (
                SELECT
                    'l' || sml.id AS key,
                    moves.*,
                    CASE WHEN moves.from_customer THEN 'at_customer'
                        ELSE 'reserved' END AS status,
                    sml.lot_id,
                    sml.location_id AS row_location_id,
                    sml.quantity_product_uom AS row_qty
                FROM stock_move_line sml
                JOIN moves ON moves.id = sml.move_id
                WHERE sml.quantity_product_uom > 0
                UNION ALL
                SELECT
                    'm' || moves.id,
                    moves.*,
                    CASE WHEN moves.from_customer THEN 'at_customer'
                        ELSE 'waiting' END,
                    NULL,
                    moves.location_id,
                    moves.product_qty - moves.reserved_qty
                FROM moves
                WHERE moves.product_qty > moves.reserved_qty
            )
            SELECT
                row_number() OVER (ORDER BY rows.key) AS id,
                rows.status,
                rows.kind,
                rows.product_id,
                product.product_tmpl_id,
                rows.lot_id,
                rows.row_location_id AS location_id,
                rows.location_dest_id,
                rows.row_qty AS quantity,
                template.uom_id,
                rows.partner_id,
                rows.order_id,
                rows.picking_id,
                rows.picking_type_id,
                rows.id AS move_id,
                rows.date,
                rows.company_id
            FROM rows
            JOIN product_product product ON product.id = rows.product_id
            JOIN product_template template ON template.id = product.product_tmpl_id
        """

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            f"CREATE OR REPLACE VIEW {self._table} AS ({self._query()})"
        )
