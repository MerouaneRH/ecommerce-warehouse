-- Every order, item and payment of RAW is in the facts, once and with the same amount.
with checks as (
    select
        'orders' as fact,
        (select count(distinct order_id) from {{ ref('stg_olist__orders') }}) as expected,
        (select count(*) from {{ ref('fct_orders') }}) as found
    union all
    select
        'items' as fact,
        (select count(*) from {{ ref('stg_olist__order_items') }}) as expected,
        (select count(*) from {{ ref('fct_order_items') }}) as found
    union all
    select
        'item amount' as fact,
        (
            select sum(item_amount + freight_amount)
            from {{ ref('stg_olist__order_items') }}
        ) as expected,
        (select sum(item_amount + freight_amount) from {{ ref('fct_order_items') }}) as found
    union all
    select
        'item amount of the orders' as fact,
        (
            select sum(item_amount + freight_amount)
            from {{ ref('stg_olist__order_items') }}
        ) as expected,
        (select sum(items_amount + freight_amount) from {{ ref('fct_orders') }}) as found
    union all
    select
        'payment amount' as fact,
        (select sum(payment_amount) from {{ ref('stg_olist__order_payments') }}) as expected,
        (select sum(payment_amount) from {{ ref('fct_payments') }}) as found
    union all
    select
        'payment amount of the orders' as fact,
        (select sum(payment_amount) from {{ ref('stg_olist__order_payments') }}) as expected,
        (select sum(paid_amount) from {{ ref('fct_orders') }}) as found
)

select *
from checks
where expected is distinct from found
