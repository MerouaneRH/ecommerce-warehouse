select
    order_id || '-' || _batch as order_version_key,
    order_id,
    customer_id,
    _batch as batch_month,
    order_status,
    order_purchase_timestamp as purchased_at,
    order_approved_at as approved_at,
    order_delivered_carrier_date as shipped_at,
    order_delivered_customer_date as delivered_at,
    cast(order_estimated_delivery_date as date) as estimated_delivery_date,
    _loaded_at as loaded_at
from {{ source('olist', 'orders') }}
