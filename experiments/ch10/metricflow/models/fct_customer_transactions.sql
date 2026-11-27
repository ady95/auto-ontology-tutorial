select customertransactionid as customer_transaction_id,
       transactiondate       as transaction_date,
       outstandingbalance    as outstanding_balance,
       isfinalized           as is_finalized
from sales.customertransactions
