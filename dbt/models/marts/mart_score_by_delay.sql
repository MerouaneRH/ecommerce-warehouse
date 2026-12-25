-- Review score by delay: the day of the delivery compared with the promised day.
with delivered as (
    select
        review_score,
        cast(delivered_at as date) - estimated_delivery_date as days_late
    from {{ ref('fct_orders') }}
    where
        order_status = 'delivered'
        and delivered_at is not null
),

grouped as (
    select
        review_score,
        case
            when days_late <= -15 then 1
            when days_late <= -8 then 2
            when days_late <= -1 then 3
            when days_late = 0 then 4
            when days_late <= 3 then 5
            when days_late <= 7 then 6
            else 7
        end as delay_rank
    from delivered
)

select
    delay_rank,
    case delay_rank
        when 1 then '15+ days early'
        when 2 then '8-14 days early'
        when 3 then '1-7 days early'
        when 4 then 'on the day'
        when 5 then '1-3 days late'
        when 6 then '4-7 days late'
        else '8+ days late'
    end as delay_label,
    delay_rank >= 5 as is_late,
    count(*) as order_count,
    count(review_score) as review_count,
    round(avg(review_score), 2) as average_score
from grouped
group by delay_rank
