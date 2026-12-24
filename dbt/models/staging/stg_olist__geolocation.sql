-- A table, not a view: with a view, Snowflake removed the "distinct" when it computed the median of
-- int_zip_codes, and counted the duplicates. Points moved by up to 17 km.
{{ config(materialized='table') }}

-- Exact duplicates (about one row in four) and points outside Brazil are removed.
select distinct
    geolocation_zip_code_prefix as zip_code,
    geolocation_lat as latitude,
    geolocation_lng as longitude
from {{ source('olist', 'geolocation') }}
where
    geolocation_lat between -34 and 5.3
    and geolocation_lng between -74 and -34
