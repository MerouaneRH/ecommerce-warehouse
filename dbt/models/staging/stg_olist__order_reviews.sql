-- The same review_id can be attached to several orders: the key needs both columns.
select
    review_id || '-' || order_id as review_key,
    review_id,
    order_id,
    review_score,
    review_answer_timestamp as answered_at,
    _loaded_at as loaded_at
from {{ source('olist', 'order_reviews') }}
