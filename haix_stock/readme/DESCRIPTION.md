Stock and rental logistics customizations for Haix, on top of `sale_rental`.

- **Products**: a unique number for each product, the asset type (rental equipment or
  assembly supply), whether the item must be inspected when it comes back, and three values
  (indemnity, used sale and supplier).
- **Inspection and maintenance**: returned items that require inspection go to the
  inspection location; the product shows the quantities in inspection and in maintenance.
- **Lease sheet**: the analytic account of the rental order (lease sheet) is propagated to the
  rental deliveries, returns and their moves.
- **Return date**: a group allowed to reschedule only the return date of a rental return.
- **Picking and return slips**: reports in the layout of the Haix paper slips (voucher and
  lease sheet, customer and site, salesperson). A rented kit (e.g. the swing stage) is printed
  with its components below it. The return slip has the columns picked up by the driver, to
  pick up, rented (still at the customer), yard check, damaged and dirty; the picking slip
  has the product code, description, quantity, source location and one blank column for
  the checker.
- **Order locked for shipping**: printing the picking slip locks the sale order. Until the
  delivery is done, only inventory users may change its lines, customer, delivery address,
  warehouse or delivery date, and the order shows a red banner. The logistics may unlock it
  in the delivery ("Unlock Order").
- **Missing items**: "Charge Missing Items" on the sale order adds an indemnity line for each
  rented item that went to the customer and did not come back, at its indemnity value.
- **Rental dates** are set at noon, so they do not move to the day before because of the
  time zone.
- **Orders awaiting approval**: Inventory › Operations › Orders Awaiting Approval lists the
  quotations not confirmed yet (with the approval status of `sale_tier_validation` and the
  rental dates), read only, so the warehouse can plan the picking before the approval.
- **Engineering rework**: a rental delivery can be marked as an engineering rework (extra
  items sent because of a mistake in a closed package). The flag is shown on the transfer
  and in a search filter, for the measurement (`haix_rental_measurement`) to leave these
  shipments out of the charge.
