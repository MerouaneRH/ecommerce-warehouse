-- The median computed by hand, from the middle rows, must be the one of int_zip_codes. It was not
-- on Snowflake when the staging model was a view: see stg_olist__geolocation.
with ranked as (
    select
        zip_code,
        latitude,
        row_number() over (partition by zip_code order by latitude) as position,
        count(*) over (partition by zip_code) as point_count
    from {{ ref('stg_olist__geolocation') }}
),

middles as (
    select
        zip_code,
        avg(latitude) as latitude
    from ranked
    where position in (floor((point_count + 1) / 2), ceil((point_count + 1) / 2))
    group by zip_code
)

select
    middles.zip_code,
    middles.latitude as expected_latitude,
    zip_codes.latitude as found_latitude
from middles
inner join {{ ref('int_zip_codes') }} as zip_codes
    on middles.zip_code = zip_codes.zip_code
where abs(middles.latitude - zip_codes.latitude) > 0.000001
