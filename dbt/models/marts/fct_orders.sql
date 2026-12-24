{{ config(materialized='incremental', incremental_strategy='merge', unique_key='order_id') }}

-- One row per order. An order comes back when it changes or when its review arrives, sometimes
-- months after the purchase: the merge then replaces its row.
with items as (
    select
        order_id,
        count(*) as item_count,
        sum(item_amount) as items_amount,
        sum(freight_amount) as freight_amount
    from {{ ref('stg_olist__order_items') }}
    group by order_id
),

payments as (
    select
        order_id,
        sum(payment_amount) as paid_amount
    from {{ ref('stg_olist__order_payments') }}
    group by order_id
),

orders as (
    select
        orders.*,
        reviews.review_score,
        -- Snowflake's greatest() returns null when one value is null.
        greatest(orders.loaded_at, coalesce(reviews.loaded_at, orders.loaded_at)) as changed_at
    from {{ ref('int_orders_latest') }} as orders
    left join {{ ref('int_reviews_latest') }} as reviews
        on orders.order_id = reviews.order_id
)

select
    orders.order_id,
    customers.customer_key,
    customers.customer_unique_id,
    cast(orders.purchased_at as date) as purchase_date,
    orders.order_status,
    orders.order_status not in ('canceled', 'unavailable') as is_sale,
    orders.purchased_at,
    orders.approved_at,
    orders.shipped_at,
    orders.delivered_at,
    orders.estimated_delivery_date,
    cast(orders.delivered_at as date) - cast(orders.purchased_at as date) as days_to_deliver,
    -- Compared by day: the promise is a date without a time.
    cast(orders.delivered_at as date) > orders.estimated_delivery_date as is_late,
    -- The source has parcels shipped before the purchase or delivered before the shipping.
    coalesce(
        orders.shipped_at < orders.purchased_at or orders.delivered_at < orders.shipped_at, false
    ) as has_inconsistent_dates,
    coalesce(items.item_count, 0) as item_count,
    coalesce(items.items_amount, 0) as items_amount,
    coalesce(items.freight_amount, 0) as freight_amount,
    coalesce(payments.paid_amount, 0) as paid_amount,
    orders.review_score,
    orders.changed_at
from orders
inner join {{ ref('stg_olist__customers') }} as order_customers
    on orders.customer_id = order_customers.customer_id
-- The version of the customer that was valid on the day of the purchase.
inner join {{ ref('dim_customers') }} as customers
    on
        order_customers.customer_unique_id = customers.customer_unique_id
        and orders.purchased_at >= customers.valid_from
        and (orders.purchased_at < customers.valid_to or customers.valid_to is null)
left join items on orders.order_id = items.order_id
left join payments on orders.order_id = payments.order_id
{{ only_new_rows('orders.changed_at') }}
