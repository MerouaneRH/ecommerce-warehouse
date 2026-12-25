"""The nine Olist tables: their file, their columns and the month in which a row arrives."""

import re
from dataclasses import dataclass

REFERENCE = "reference"
FIRST_MONTH, LAST_MONTH = "2016-09", "2018-10"
MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


@dataclass(frozen=True)
class Table:
    name: str
    csv: str
    columns: dict[str, str]  # DuckDB types
    arrives_on: str | None = None  # date that gives the month; None: loaded once, as a reference


# Column names are those of the source, spelling mistakes included ("lenght").
# Zip codes are text: 23,995 customers have one that starts with 0.
TABLES = (
    Table(
        "orders",
        "olist_orders_dataset.csv",
        {
            "order_id": "varchar",
            "customer_id": "varchar",
            "order_status": "varchar",
            "order_purchase_timestamp": "timestamp",
            "order_approved_at": "timestamp",
            "order_delivered_carrier_date": "timestamp",
            "order_delivered_customer_date": "timestamp",
            "order_estimated_delivery_date": "timestamp",
        },
        arrives_on="purchased_at",  # and again each time the order changes: see replay.py
    ),
    Table(
        "order_items",
        "olist_order_items_dataset.csv",
        {
            "order_id": "varchar",
            "order_item_id": "integer",
            "product_id": "varchar",
            "seller_id": "varchar",
            "shipping_limit_date": "timestamp",
            "price": "decimal(10, 2)",
            "freight_value": "decimal(10, 2)",
        },
        arrives_on="purchased_at",
    ),
    Table(
        "order_payments",
        "olist_order_payments_dataset.csv",
        {
            "order_id": "varchar",
            "payment_sequential": "integer",
            "payment_type": "varchar",
            "payment_installments": "integer",
            "payment_value": "decimal(10, 2)",
        },
        arrives_on="purchased_at",
    ),
    # The title and the message of a review are free text: they are never read.
    # 29 reviews were answered before the month of their order: they arrive with the order.
    Table(
        "order_reviews",
        "olist_order_reviews_dataset.csv",
        {
            "review_id": "varchar",
            "order_id": "varchar",
            "review_score": "integer",
            "review_creation_date": "timestamp",
            "review_answer_timestamp": "timestamp",
        },
        arrives_on="greatest(purchased_at, review_answer_timestamp::timestamp)",
    ),
    Table(
        "customers",
        "olist_customers_dataset.csv",
        {
            "customer_id": "varchar",
            "customer_unique_id": "varchar",
            "customer_zip_code_prefix": "varchar",
            "customer_city": "varchar",
            "customer_state": "varchar",
        },
        arrives_on="purchased_at",
    ),
    Table(
        "products",
        "olist_products_dataset.csv",
        {
            "product_id": "varchar",
            "product_category_name": "varchar",
            "product_name_lenght": "integer",
            "product_description_lenght": "integer",
            "product_photos_qty": "integer",
            "product_weight_g": "integer",
            "product_length_cm": "integer",
            "product_height_cm": "integer",
            "product_width_cm": "integer",
        },
    ),
    Table(
        "sellers",
        "olist_sellers_dataset.csv",
        {
            "seller_id": "varchar",
            "seller_zip_code_prefix": "varchar",
            "seller_city": "varchar",
            "seller_state": "varchar",
        },
    ),
    Table(
        "geolocation",
        "olist_geolocation_dataset.csv",
        {
            "geolocation_zip_code_prefix": "varchar",
            "geolocation_lat": "double",
            "geolocation_lng": "double",
            "geolocation_city": "varchar",
            "geolocation_state": "varchar",
        },
    ),
    Table(
        "category_translation",
        "product_category_name_translation.csv",
        {
            "product_category_name": "varchar",
            "product_category_name_english": "varchar",
        },
    ),
)


def check_batch(batch: str) -> None:
    """Accept 'reference' or a month of the source, such as 2017-01."""
    if batch == REFERENCE:
        return
    if not MONTH.fullmatch(batch) or not FIRST_MONTH <= batch <= LAST_MONTH:
        raise ValueError(
            f"batch must be '{REFERENCE}' or a month from {FIRST_MONTH} to {LAST_MONTH}: {batch!r}"
        )


def next_month(month: str) -> str:
    year, number = map(int, month.split("-"))
    return f"{year + number // 12}-{number % 12 + 1:02d}"


def tables_of(batch: str) -> list[Table]:
    return [table for table in TABLES if (table.arrives_on is None) == (batch == REFERENCE)]
