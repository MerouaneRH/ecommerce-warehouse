"""A tiny fictitious shop, with the same files and columns as Olist."""

from pathlib import Path

import pytest

ORDER_COLUMNS = (
    "order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,"
    "order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date"
)
FILES = {
    "olist_orders_dataset.csv": [
        ORDER_COLUMNS,
        # Bought in January, delivered in March.
        "slow,c1,delivered,2017-01-30 10:00:00,2017-01-31 09:00:00,2017-02-02 08:00:00,"
        "2017-03-01 00:00:00,2017-02-20 00:00:00",
        # Everything in January.
        "fast,c2,delivered,2017-01-02 10:00:00,2017-01-02 11:00:00,2017-01-03 08:00:00,"
        "2017-01-09 12:00:00,2017-01-20 00:00:00",
        # Cancelled, no other date.
        "cancelled,c3,canceled,2017-02-05 10:00:00,,,,2017-02-25 00:00:00",
        # The carrier date is before the purchase: a defect that the source really has.
        "odd,c4,shipped,2017-02-01 10:00:00,2017-02-01 11:00:00,2017-01-31 08:00:00,,"
        "2017-02-25 00:00:00",
    ],
    "olist_order_items_dataset.csv": [
        "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value",
        "slow,1,p1,s1,2017-02-03 10:00:00,58.90,13.29",
        "fast,1,p1,s1,2017-01-05 10:00:00,10.00,1.10",
        "fast,2,p2,s1,2017-01-05 10:00:00,0.10,0.20",
    ],
    "olist_order_payments_dataset.csv": [
        "order_id,payment_sequential,payment_type,payment_installments,payment_value",
        "slow,1,credit_card,2,72.19",
        "fast,1,boleto,1,11.40",
    ],
    "olist_order_reviews_dataset.csv": [
        "review_id,order_id,review_score,review_comment_title,review_comment_message,"
        "review_creation_date,review_answer_timestamp",
        'r1,slow,2,,"late, ""very"" late\nsecond line",2017-03-02 00:00:00,2017-03-04 10:00:00',
        # Answered before the purchase: it must not arrive before its order.
        "r2,cancelled,1,,,2017-01-05 00:00:00,2017-01-06 10:00:00",
    ],
    "olist_customers_dataset.csv": [
        "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state",
        "c1,u1,01310,sao paulo,SP",
        "c2,u2,20040,rio de janeiro,RJ",
        "c3,u1,04001,sao paulo,SP",
        "c4,u4,30110,belo horizonte,MG",
    ],
    "olist_products_dataset.csv": [
        "product_id,product_category_name,product_name_lenght,product_description_lenght,"
        "product_photos_qty,product_weight_g,product_length_cm,product_height_cm,product_width_cm",
        "p1,beleza_saude,40,287,1,225,16,10,14",
        "p2,,,,,100,10,10,10",
    ],
    "olist_sellers_dataset.csv": [
        "seller_id,seller_zip_code_prefix,seller_city,seller_state",
        "s1,01001,sao paulo,SP",
    ],
    "olist_geolocation_dataset.csv": [
        "geolocation_zip_code_prefix,geolocation_lat,geolocation_lng,geolocation_city,"
        "geolocation_state",
        "01001,-23.55,-46.63,sao paulo,SP",
    ],
    "product_category_name_translation.csv": [
        "product_category_name,product_category_name_english",
        "beleza_saude,health_beauty",
    ],
}


@pytest.fixture
def shop(tmp_path: Path) -> Path:
    folder = tmp_path / "olist"
    folder.mkdir()
    for name, lines in FILES.items():
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return folder
