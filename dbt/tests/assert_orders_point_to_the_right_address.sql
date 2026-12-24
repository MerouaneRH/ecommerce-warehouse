-- Each order was bought during the validity of its customer version. Fails when the months were not
-- loaded in order: the versions get other numbers. Then run dbt build --full-refresh.
select
    orders.order_id,
    orders.customer_key,
    orders.purchased_at,
    customers.valid_from,
    customers.valid_to
from {{ ref('fct_orders') }} as orders
inner join {{ ref('dim_customers') }} as customers
    on orders.customer_key = customers.customer_key
where
    orders.purchased_at < customers.valid_from
    or orders.purchased_at >= customers.valid_to
