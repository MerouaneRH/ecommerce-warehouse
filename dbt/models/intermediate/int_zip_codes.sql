-- One point per zip code. The median ignores the few points placed in another city.
select
    zip_code,
    median(latitude) as latitude,
    median(longitude) as longitude
from {{ ref('stg_olist__geolocation') }}
group by zip_code
