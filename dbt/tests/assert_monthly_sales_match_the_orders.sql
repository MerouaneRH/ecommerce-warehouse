-- The mart loses no sale: same number of orders and same amount as the facts.
with mart as (
    select
        coalesce(sum(order_count), 0) as order_count,
        sum(items_amount) as items_amount
    from {{ ref('mart_monthly_sales') }}
),

facts as (
    select
        count(*) as order_count,
        sum(items_amount) as items_amount
    from {{ ref('fct_orders') }}
    where is_sale
)

select
    mart.order_count as mart_orders,
    facts.order_count as fact_orders,
    mart.items_amount as mart_amount,
    facts.items_amount as fact_amount
from mart
cross join facts
where
    mart.order_count is distinct from facts.order_count
    or mart.items_amount is distinct from facts.items_amount
