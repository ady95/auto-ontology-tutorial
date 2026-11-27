-- 신규 고객 정의: 청구 고객의 첫 송장일
select billtocustomerid as customer_id, min(invoicedate) as first_invoice_date
from sales.invoices
group by billtocustomerid
