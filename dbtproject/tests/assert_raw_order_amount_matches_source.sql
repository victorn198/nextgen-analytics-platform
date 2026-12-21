-- Compare the landed amount with the expected amount; staging recomputes this field.
select order_line_id, quantity, unit_price, total_amount
from {{ source('raw', 'ORDERS') }}
where quantity is null
   or unit_price is null
   or total_amount is null
   or round(total_amount::numeric, 2)
        <> round(quantity::numeric * round(unit_price::numeric, 2), 2)
