-- An order with several sellers counts for each of them: do not add up the sellers.
with seller_orders as (
    select
        items.seller_id,
        items.order_id,
        sum(items.item_amount) as items_amount
    from {{ ref('fct_order_items') }} as items
    group by items.seller_id, items.order_id
)

select
    sellers.seller_id,
    sellers.state_code,
    count(*) as order_count,
    sum(seller_orders.items_amount) as items_amount,
    count(orders.is_late) as delivered_order_count,
    round(
        1.0 * sum(case when orders.is_late then 1 else 0 end) / nullif(count(orders.is_late), 0), 4
    ) as late_rate,
    round(avg(orders.review_score), 2) as average_score
from seller_orders
inner join {{ ref('fct_orders') }} as orders
    on seller_orders.order_id = orders.order_id
inner join {{ ref('dim_sellers') }} as sellers
    on seller_orders.seller_id = sellers.seller_id
where orders.is_sale
group by sellers.seller_id, sellers.state_code
