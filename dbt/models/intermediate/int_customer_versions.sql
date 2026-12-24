-- History of the addresses of each person (SCD2). The source gives one address per order, so a new
-- version starts with the first order that has another address than the order before.
with addresses as (
    select
        customers.customer_unique_id,
        customers.zip_code,
        customers.city,
        customers.state_code,
        orders.order_id,
        orders.purchased_at,
        customers.zip_code || '|' || customers.city || '|' || customers.state_code as address
    from {{ ref('stg_olist__customers') }} as customers
    inner join {{ ref('int_orders_latest') }} as orders
        on customers.customer_id = orders.customer_id
),

compared as (
    select
        *,
        lag(address) over (
            partition by customer_unique_id order by purchased_at, order_id
        ) as former_address
    from addresses
),

changes as (
    select
        customer_unique_id,
        zip_code,
        city,
        state_code,
        purchased_at as valid_from
    from compared
    where former_address is null or former_address != address
)

select
    customer_unique_id,
    row_number() over (partition by customer_unique_id order by valid_from) as version_number,
    zip_code,
    city,
    state_code,
    valid_from,
    lead(valid_from) over (partition by customer_unique_id order by valid_from) as valid_to
from changes
