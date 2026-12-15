Kit composition of each project, for the balancins and the other sets that Haix
rents or sells as a kit (bill of materials of type *Kit*).

Part of the components of a balancim is fixed and part is defined by the
Projects team for each job. With this module:

- the sale line gets the field **Project Composition** (a kit of the product, or
  of the rented product on a rental line) and the button **Create Project
  Composition**, which copies the default kit into a new one named after the
  order and the customer, for Projects to add, remove or change components;
- on confirming, the kit of the line is exploded with its project composition
  instead of the default kit, on sales and on rentals (`sale_rental`): the
  delivery, the shipping invoice and the slips list the components of the job;
- the delivered quantity and a later change of the ordered quantity follow the
  same composition (a partially delivered kit is not delivered);
- the bill of materials shows the order it was made for, with filters for the
  project and the default compositions.

The composition is chosen before confirming the order. The default kit stays
the one used by orders without a composition.
