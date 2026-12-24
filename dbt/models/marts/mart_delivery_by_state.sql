-- Delivered orders by state of the customer at the time of the purchase.
select
    customers.state_code,
    count(*) as delivered_order_count,
    sum(case when orders.is_late then 1 else 0 end) as late_order_count,
    round(1.0 * sum(case when orders.is_late then 1 else 0 end) / count(*), 4) as late_rate,
    round(avg(orders.days_to_deliver), 1) as average_days_to_deliver,
    round(avg(case when not orders.is_late then orders.review_score end), 2) as score_when_on_time,
    round(avg(case when orders.is_late then orders.review_score end), 2) as score_when_late
from {{ ref('fct_orders') }} as orders
inner join {{ ref('dim_customers') }} as customers
    on orders.customer_key = customers.customer_key
-- Some delivered orders have no delivery date: their delay is unknown.
where
    orders.order_status = 'delivered'
    and orders.delivered_at is not null
group by customers.state_code
