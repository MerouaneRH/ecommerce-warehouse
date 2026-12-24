-- One current version per person, and each version ends when the next one starts.
select
    customer_unique_id,
    version_number
from {{ ref('dim_customers') }}
where valid_to <= valid_from
union all
select
    customer_unique_id,
    count(*) as version_number
from {{ ref('dim_customers') }}
where is_current
group by customer_unique_id
having count(*) > 1
