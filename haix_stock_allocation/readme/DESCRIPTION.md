Report **Stock Allocation** (Inventory › Reporting, and the **Allocation**
button on the product): where the stock is reserved, for which customer and
order, what still waits for stock and what is at the customer.

One row per reserved move line (with the lot and the location it is reserved
in) and one row per part of a move still waiting for stock, for every open
move: rentals, sales, internal transfers and receipts. Each row has the
customer, the sale order, the transfer, the operation type and the scheduled
date. Rows of the moves that come back from the rental location at the
customer are shown as **At the Customer**.

Why the product forecast does not show it: the forecast report only counts the
moves that leave the warehouse. The rental locations (available and at the
customer) are inside the warehouse, so a rental delivery is an internal move
for the forecast, and the equipment at the customer still counts as on hand.
