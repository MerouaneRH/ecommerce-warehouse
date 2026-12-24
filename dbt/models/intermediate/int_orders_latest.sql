-- The last known version of each order.
select
    order_id,
    customer_id,
    batch_month,
    order_status,
    purchased_at,
    approved_at,
    shipped_at,
    delivered_at,
    estimated_delivery_date,
    loaded_at
from {{ ref('stg_olist__orders') }}
qualify row_number() over (partition by order_id order by batch_month desc) = 1
