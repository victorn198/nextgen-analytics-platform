-- Inspect timestamps before staging replaces missing or future values with the run time.
select order_line_id, order_date
from {{ source('raw', 'ORDERS') }}
where order_date is null or order_date > localtimestamp
