select customerid   as customer_id,
       customername as customer_name,
       case when buyinggroupid is not null then 'Chain' else 'Independent' end as customer_type
from sales.customers
