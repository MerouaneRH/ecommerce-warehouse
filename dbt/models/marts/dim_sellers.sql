select
    sellers.seller_id,
    sellers.zip_code,
    sellers.city,
    sellers.state_code,
    zip_codes.latitude,
    zip_codes.longitude
from {{ ref('stg_olist__sellers') }} as sellers
left join {{ ref('int_zip_codes') }} as zip_codes
    on sellers.zip_code = zip_codes.zip_code
