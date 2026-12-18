# src/01_build_and_clean_db.py
from pathlib import Path
import duckdb

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
DB_PATH = BASE_DIR / "data" / "processed" / "olist_analytics.duckdb"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB_PATH))

# 1. Load Raw CSVs
raw_tables = {
    "raw_customers": "olist_customers_dataset.csv",
    "raw_geolocation": "olist_geolocation_dataset.csv",
    "raw_order_items": "olist_order_items_dataset.csv",
    "raw_order_payments": "olist_order_payments_dataset.csv",
    "raw_order_reviews": "olist_order_reviews_dataset.csv",
    "raw_orders": "olist_orders_dataset.csv",
    "raw_products": "olist_products_dataset.csv",
    "raw_sellers": "olist_sellers_dataset.csv",
    "raw_category_translation": "product_category_name_translation.csv",
}

print("--- 1. LOADING RAW TABLES ---")
for table_name, file_name in raw_tables.items():
    csv_path = RAW_DIR / file_name
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing CSV file: {csv_path}")
    con.execute(f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT * FROM read_csv_auto('{csv_path.as_posix()}', header=True);
    """)
    count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    print(f"{table_name:<26}: {count:,} rows")

# 2. Build Cleaned Analytical Views (Fixing Olist Data Traps)
print("\n--- 2. BUILDING CLEANED ANALYTICAL VIEWS ---")

# Trap 1 Fix: Geolocation has 1M+ duplicate zip prefix rows -> aggregate to 1 row per zip prefix
con.execute("""
    CREATE OR REPLACE VIEW vw_clean_geolocation AS
    SELECT
        geolocation_zip_code_prefix AS zip_code_prefix,
        AVG(geolocation_lat) AS lat,
        AVG(geolocation_lng) AS lng,
        MAX(geolocation_city) AS city,
        MAX(geolocation_state) AS state
    FROM raw_geolocation
    GROUP BY geolocation_zip_code_prefix;
""")

# Trap 2 Fix: Multiple payment rows per order (vouchers + credit card) -> aggregate to order level
con.execute("""
    CREATE OR REPLACE VIEW vw_order_payments_agg AS
    SELECT
        order_id,
        SUM(payment_value) AS total_payment_value,
        MAX(payment_installments) AS max_installments,
        STRING_AGG(DISTINCT payment_type, ', ' ORDER BY payment_type) AS payment_methods,
        COUNT(*) AS payment_tx_count
    FROM raw_order_payments
    GROUP BY order_id;
""")

# Trap 3 Fix: Multiple reviews per order -> keep most recent review per order
con.execute("""
    CREATE OR REPLACE VIEW vw_order_reviews_dedup AS
    SELECT
        order_id,
        review_score,
        review_comment_title,
        review_comment_message,
        review_creation_date
    FROM (
        SELECT
            *,
            ROW_NUMBER() OVER (
                PARTITION BY order_id
                ORDER BY review_creation_date DESC
            ) AS rn
        FROM raw_order_reviews
    )
    WHERE rn = 1;
""")

# Trap 4 Fix: Aggregate order items + translate Portuguese categories to English
con.execute("""
    CREATE OR REPLACE VIEW vw_order_items_agg AS
    SELECT
        oi.order_id,
        COUNT(oi.order_item_id) AS item_count,
        COUNT(DISTINCT oi.product_id) AS unique_products,
        COUNT(DISTINCT oi.seller_id) AS seller_count,
        SUM(oi.price) AS product_gmv,
        SUM(oi.freight_value) AS freight_collected,
        SUM(oi.price + oi.freight_value) AS gross_order_value,
        MAX(COALESCE(ct.product_category_name_english, p.product_category_name, 'uncategorized')) AS primary_category
    FROM raw_order_items oi
    LEFT JOIN raw_products p ON oi.product_id = p.product_id
    LEFT JOIN raw_category_translation ct ON p.product_category_name = ct.product_category_name
    GROUP BY oi.order_id;
""")

# Master Order Fact Table (Joining orders + unique customer ID + SLA metrics + financials)
con.execute("""
    CREATE OR REPLACE TABLE fact_orders AS
    SELECT
        o.order_id,
        c.customer_unique_id,
        o.customer_id,
        c.customer_city,
        c.customer_state,
        c.customer_zip_code_prefix,
        o.order_status,
        o.order_purchase_timestamp,
        o.order_approved_at,
        o.order_delivered_carrier_date,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date,
        -- Delivery & SLA Metrics
        EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp)) / 86400.0 AS actual_delivery_days,
        EXTRACT(EPOCH FROM (o.order_estimated_delivery_date - o.order_purchase_timestamp)) / 86400.0 AS estimated_delivery_days,
        EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_estimated_delivery_date)) / 86400.0 AS sla_variance_days,
        CASE
            WHEN o.order_delivered_customer_date IS NULL THEN 'Not Delivered'
            WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 'Delayed'
            ELSE 'On Time'
        END AS delivery_sla_status,
        -- Order Financials
        COALESCE(i.item_count, 0) AS item_count,
        COALESCE(i.product_gmv, 0) AS product_gmv,
        COALESCE(i.freight_collected, 0) AS freight_collected,
        COALESCE(i.gross_order_value, 0) AS gross_order_value,
        COALESCE(p.total_payment_value, 0) AS total_payment_value,
        COALESCE(p.max_installments, 1) AS max_installments,
        p.payment_methods,
        i.primary_category,
        r.review_score
    FROM raw_orders o
    LEFT JOIN raw_customers c ON o.customer_id = c.customer_id
    LEFT JOIN vw_order_items_agg i ON o.order_id = i.order_id
    LEFT JOIN vw_order_payments_agg p ON o.order_id = p.order_id
    LEFT JOIN vw_order_reviews_dedup r ON o.order_id = r.order_id;
""")

fact_count = con.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
unique_cust = con.execute("SELECT COUNT(DISTINCT customer_unique_id) FROM fact_orders").fetchone()[0]
print(f"Created fact_orders table  : {fact_count:,} orders across {unique_cust:,} unique customers")

con.close()