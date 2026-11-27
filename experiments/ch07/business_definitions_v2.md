# Wide World Importers — Business Definitions

These are the company's standard definitions for reporting. Apply them whenever a question uses one of these terms.

1. **Reporting Date**: Reporting date ("today") is 2016-05-31, the last invoice date in the data. "This year" means 2016-01-01 to 2016-05-31. "Last quarter" means the most recently completed calendar quarter, 2016-01-01 to 2016-03-31.
2. **Fiscal Year**: The fiscal year runs from November 1 to October 31 and is named by the year in which it ends. Fiscal year 2015 = 2014-11-01 to 2015-10-31.
3. **Revenue**: Revenue is invoiced sales excluding tax: SUM(sales.invoicelines.quantity * sales.invoicelines.unitprice), dated by sales.invoices.invoicedate. Orders that were not invoiced are not revenue.
4. **Units Sold**: Units sold is SUM(sales.invoicelines.quantity), dated by sales.invoices.invoicedate.
5. **Gross Profit and Gross Margin**: Gross profit is SUM(sales.invoicelines.lineprofit). Gross margin % = gross profit / revenue * 100, where revenue is SUM(quantity * unitprice).
6. **Average Order Value**: Average order value is revenue divided by the number of distinct invoices in the period.
7. **Reporting Customer**: In revenue and customer-level sales reports (top customers by revenue, new customers, active customers, chain vs independent) attribute invoices to the bill-to customer, sales.invoices.billtocustomerid, joined to sales.customers for the name. This rule applies only to these reporting measures. When a question asks about the customer on a specific order or invoice, who placed orders, or customer master data such as customers by location, use the customer itself (sales.orders.customerid, sales.invoices.customerid, sales.customers).
8. **New Customer**: A new customer in a period is a bill-to customer whose first invoice date falls within the period.
9. **Active Customer**: An active customer is a bill-to customer with at least one invoice in the 365 days up to the reporting date (invoicedate > 2015-05-31).
10. **Chain vs Independent Customer**: A customer is a "Chain" customer if it belongs to a buying group (sales.customers.buyinggroupid IS NOT NULL); otherwise "Independent". Classify by the bill-to customer.
11. **Late Delivery**: A late delivery is an invoice whose confirmed delivery date (sales.invoices.confirmeddeliverytime::date) is after the expected delivery date of its order (sales.orders.expecteddeliverydate). Deliveries are dated by invoicedate.
12. **Backordered Order**: A backordered order is an order for which a backorder was created, i.e. sales.orders.backorderorderid IS NOT NULL.
13. **Low Stock**: A stock item is low on stock when warehouse.stockitemholdings.quantityonhand is below its reorderlevel.
14. **Outstanding Receivables**: Outstanding receivables is SUM(sales.customertransactions.outstandingbalance) over transactions that are not finalized (isfinalized = false).
15. **Supplier Spend**: Supplier spend is SUM(purchasing.suppliertransactions.amountexcludingtax) for supplier invoices (transactiontypeid = 5), dated by transactiondate.
16. **Chilled Products**: Chilled products are stock items with warehouse.stockitems.ischillerstock = true.
