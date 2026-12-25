-- The two marts count the same delivered and late orders.
with by_delay as (
    select
        sum(order_count) as delivered_orders,
        sum(case when is_late then order_count else 0 end) as late_orders
    from {{ ref('mart_score_by_delay') }}
),

by_state as (
    select
        sum(delivered_order_count) as delivered_orders,
        sum(late_order_count) as late_orders
    from {{ ref('mart_delivery_by_state') }}
)

select
    by_delay.delivered_orders,
    by_state.delivered_orders as state_delivered_orders,
    by_delay.late_orders,
    by_state.late_orders as state_late_orders
from by_delay
cross join by_state
where
    by_delay.delivered_orders is distinct from by_state.delivered_orders
    or by_delay.late_orders is distinct from by_state.late_orders
