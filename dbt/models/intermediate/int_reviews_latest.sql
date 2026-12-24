-- 547 orders have several reviews: the last answer is kept.
select
    order_id,
    review_score,
    answered_at,
    loaded_at
from {{ ref('stg_olist__order_reviews') }}
qualify row_number() over (partition by order_id order by answered_at desc, review_id asc) = 1
