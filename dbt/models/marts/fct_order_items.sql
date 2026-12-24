{{ config(materialized='incremental', incremental_strategy='merge', unique_key='order_item_key') }}

select
    order_item_key,
    order_id,
    item_number,
    product_id,
    seller_id,
    item_amount,
    freight_amount,
    loaded_at
from {{ ref('stg_olist__order_items') }}
{{ only_new_rows('loaded_at') }}
