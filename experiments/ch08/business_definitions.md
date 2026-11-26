# Wide World Importers — Business Definitions

These are the company's standard definitions for reporting. Apply them whenever a question uses one of these terms.

1. **Reporting date ("today")**: 2016-05-31. "This year" means 2016-01-01 to 2016-05-31. "Last quarter" means the most recently completed calendar quarter, 2016-01-01 to 2016-03-31.
2. **Fiscal year**: runs from November 1 to October 31 and is named by the year in which it ends. Fiscal year 2015 = 2014-11-01 to 2015-10-31.
3. **Revenue**: invoiced sales excluding tax, `SUM(sales.invoicelines.quantity * sales.invoicelines.unitprice)`, dated by `sales.invoices.invoicedate`. Orders that were not invoiced are not revenue.
4. **Units sold**: `SUM(sales.invoicelines.quantity)`, dated by `sales.invoices.invoicedate`.
5. **Gross profit**: `SUM(sales.invoicelines.lineprofit)`. **Gross margin %** = gross profit / revenue * 100.
6. **Average order value**: revenue divided by the number of distinct invoices in the period.
7. **Customer (for reporting)**: the bill-to customer, `sales.invoices.billtocustomerid`, joined to `sales.customers` for the name. Branch customers are rolled up to their bill-to customer.
8. **New customer**: a bill-to customer whose first invoice date falls within the period.
9. **Active customer**: a bill-to customer with at least one invoice in the 365 days up to the reporting date (invoicedate > 2015-05-31).
10. **Chain vs independent customers**: a customer is a "Chain" customer if it belongs to a buying group (`sales.customers.buyinggroupid IS NOT NULL`); otherwise "Independent". Classify by the bill-to customer.
11. **Late delivery**: an invoice whose confirmed delivery date (`sales.invoices.confirmeddeliverytime::date`) is after the expected delivery date of its order (`sales.orders.expecteddeliverydate`). Deliveries are dated by invoicedate.
12. **Backordered order**: an order for which a backorder was created, i.e. `sales.orders.backorderorderid IS NOT NULL`.
13. **Low stock**: a stock item whose `warehouse.stockitemholdings.quantityonhand` is below its `reorderlevel`.
14. **Outstanding receivables**: `SUM(sales.customertransactions.outstandingbalance)` over transactions that are not finalized (`isfinalized = false`).
15. **Supplier spend**: `SUM(purchasing.suppliertransactions.amountexcludingtax)` for supplier invoices (`transactiontypeid = 5`), dated by `transactiondate`.
16. **Chilled products**: stock items with `warehouse.stockitems.ischillerstock = true`.
