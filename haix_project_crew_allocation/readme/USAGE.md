**Allocation costs**

The planning team registers the costs of each allocation (lodging, meals,
transport) in the *Costs* tab of the allocation form. Each cost type has a
rule:

- *Once a day*: one cost per employee and day, whatever the shifts (lodging).
  The cost is shown on the other shifts of the day too.
- *Per shift*: one cost per allocation (a dinner on the night shift).
- *One-off*: can repeat (a ride).

To register a cost for a whole period, select the allocations in the list and
use *Actions > Register Costs*. The costs follow the allocation: when an
employee is replaced, the costs go to the employee who comes in.

All costs are listed in *Allocation > Allocation Costs*, grouped by project,
employee, cost type or supplier.

**Sending to finance**

In *Allocation > Allocation Costs*, filter *To Send*, select the costs and
click *Send to Finance*. Each cost needs a supplier. The module creates one
draft vendor bill per supplier and project, with one line per cost and the
analytic account of the project; a later send adds lines to the same draft
bill. The finance team checks the bill against the supplier invoice, confirms
and pays it in *Accounting*.

When the employee paid the cost, mark *Reimbursement*: the supplier becomes
optional and the cost goes to a draft bill in the name of the employee (work
contact), one per employee and project. Once the finance team confirms it, the
employee sees the bill in the portal and sends the receipt through its
messages; the finance team pays it after checking the receipt.

A cost sent to finance is locked, and so are the employee, day and task of its
allocation. To change it, the finance team removes its line from the draft
bill, which makes the cost editable again. The product of the cost type, when
set, gives the expense account of the bill line.

**Attributes**

Attributes mark conditions of the allocation for HR, such as hazard pay or
transfer allowance. They have no amount. Cost types and attributes are set up
in *Configuration > Team Allocation*.
