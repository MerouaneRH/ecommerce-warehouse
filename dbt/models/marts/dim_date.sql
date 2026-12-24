with recursive days as (
    select cast('2016-09-01' as date) as date_day
    union all
    select date_day + 1 as date_day
    from days
    where date_day < cast('2018-12-31' as date)
)

select
    date_day,
    cast(date_trunc('month', date_day) as date) as month_start,
    cast(extract(year from date_day) as integer) as year_number,
    cast(extract(quarter from date_day) as integer) as quarter_number,
    cast(extract(month from date_day) as integer) as month_number,
    -- 1 is Monday: 2016-08-29 was one. The two databases do not number the days the same way.
    mod(date_day - cast('2016-08-29' as date), 7) + 1 as iso_weekday
from days
