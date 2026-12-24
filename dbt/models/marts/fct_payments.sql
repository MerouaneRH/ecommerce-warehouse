{{ config(materialized='incremental', incremental_strategy='merge', unique_key='payment_key') }}

select
    payment_key,
    order_id,
    payment_number,
    payment_type,
    installments,
    payment_amount,
    loaded_at
from {{ ref('stg_olist__order_payments') }}
{{ only_new_rows('loaded_at') }}
