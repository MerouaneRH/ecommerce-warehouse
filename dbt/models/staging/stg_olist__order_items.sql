select
    order_id || '-' || order_item_id as order_item_key,
    order_id,
    order_item_id as item_number,
    product_id,
    seller_id,
    price as item_amount,
    freight_value as freight_amount,
    _loaded_at as loaded_at
from {{ source('olist', 'order_items') }}
