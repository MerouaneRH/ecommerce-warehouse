-- Sales by month of purchase, without cancelled and unavailable orders.
with first_purchases as (
    select
        customer_unique_id,
        min(purchase_date) as first_purchase_date
    from {{ ref('fct_orders') }}
    where is_sale
    group by customer_unique_id
)

select
    dates.month_start,
    count(*) as order_count,
    count(distinct orders.customer_unique_id) as customer_count,
    count(
        distinct case
            when date_trunc('month', first_purchases.first_purchase_date) = dates.month_start
                then orders.customer_unique_id
        end
    ) as new_customer_count,
    sum(orders.items_amount) as items_amount,
    sum(orders.freight_amount) as freight_amount,
    round(sum(orders.items_amount) / count(*), 2) as average_basket
from {{ ref('fct_orders') }} as orders
inner join {{ ref('dim_date') }} as dates
    on orders.purchase_date = dates.date_day
inner join first_purchases
    on orders.customer_unique_id = first_purchases.customer_unique_id
where orders.is_sale
group by dates.month_start
