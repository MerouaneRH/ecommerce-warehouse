-- The incremental table must say the same as the last version of each order: no missed update.
select
    expected.order_id,
    expected.order_status as expected_status,
    orders.order_status as found_status
from {{ ref('int_orders_latest') }} as expected
left join {{ ref('int_reviews_latest') }} as reviews
    on expected.order_id = reviews.order_id
left join {{ ref('fct_orders') }} as orders
    on expected.order_id = orders.order_id
where
    expected.order_status is distinct from orders.order_status
    or expected.delivered_at is distinct from orders.delivered_at
    or reviews.review_score is distinct from orders.review_score
