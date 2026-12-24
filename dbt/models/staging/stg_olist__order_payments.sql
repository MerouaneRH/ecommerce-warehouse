select
    order_id || '-' || payment_sequential as payment_key,
    order_id,
    payment_sequential as payment_number,
    payment_type,
    payment_installments as installments,
    payment_value as payment_amount,
    _loaded_at as loaded_at
from {{ source('olist', 'order_payments') }}
