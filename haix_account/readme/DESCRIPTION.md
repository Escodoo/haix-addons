Finance customizations for Haix.

- **Due date lock**: the due date of receivables and payables cannot be changed directly;
  a reschedule keeps the original due date and records the expected payment date.
- **Vendor bills from purchases**: a vendor bill must come from a purchase order, except for
  users in the group allowed to post vendor bills without a purchase.
- **Measurement approver and billing contact** on the sale order, both required to confirm
  it. The billing contact starts from the invoice address of the customer.
- **Payment reminders** (`automation_oca`): an automation, created in draft, mails the billing
  contact 1 day before the due date and 1, 5 and 10 days after it, stops when the invoice is
  paid, and creates a call activity when the last reminder is not opened. Each reminder is
  logged on the invoice and on the customer, and goes out with the printed fiscal document
  (DANFE/DANFSe) attached when the invoice has one.
- **Cash flow forecast** (`mis_builder_cash_flow`) uses the expected payment date.
