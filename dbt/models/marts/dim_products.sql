-- 610 products have no category, and two categories have no English name.
select
    products.product_id,
    coalesce(translations.category_name_en, products.category_name_pt, 'unknown') as category_name,
    products.photo_count,
    products.weight_g,
    products.length_cm * products.height_cm * products.width_cm as volume_cm3
from {{ ref('stg_olist__products') }} as products
left join {{ ref('stg_olist__category_translation') }} as translations
    on products.category_name_pt = translations.category_name_pt
