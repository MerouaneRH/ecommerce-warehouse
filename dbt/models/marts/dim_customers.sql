select
    versions.customer_unique_id || '-' || versions.version_number as customer_key,
    versions.customer_unique_id,
    versions.version_number,
    versions.zip_code,
    versions.city,
    versions.state_code,
    zip_codes.latitude,
    zip_codes.longitude,
    versions.valid_from,
    versions.valid_to,
    versions.valid_to is null as is_current
from {{ ref('int_customer_versions') }} as versions
left join {{ ref('int_zip_codes') }} as zip_codes
    on versions.zip_code = zip_codes.zip_code
