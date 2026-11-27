-- 송장 품목 + 송장일 + 청구 고객 (매출 지표의 원천)
select il.invoicelineid      as invoice_line_id,
       il.invoiceid          as invoice_id,
       i.invoicedate         as invoice_date,
       i.billtocustomerid    as bill_to_customer_id,
       il.quantity,
       il.unitprice
from sales.invoicelines il
join sales.invoices i on i.invoiceid = il.invoiceid
