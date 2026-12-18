# src/02_create_business_views.py
from pathlib import Path
import duckdb

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "olist_analytics.duckdb"

con = duckdb.connect(str(DB_PATH))

# 1. Monthly Growth & SLA Performance View
con.execute("""
    CREATE OR REPLACE VIEW vw_monthly_kpis AS
    SELECT
        DATE_TRUNC('month', order_purchase_timestamp) AS order_month,
        COUNT(DISTINCT order_id) AS total_orders,
        COUNT(DISTINCT customer_unique_id) AS active_customers,
        SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
        SUM(CASE WHEN order_status IN ('canceled', 'unavailable') THEN 1 ELSE 0 END) AS lost_orders,
        ROUND(SUM(CASE WHEN order_status = 'delivered' THEN product_gmv ELSE 0 END), 2) AS realized_gmv,
        ROUND(SUM(CASE WHEN order_status IN ('canceled', 'unavailable') THEN product_gmv ELSE 0 END), 2) AS leaked_gmv,
        ROUND(AVG(CASE WHEN order_status = 'delivered' THEN gross_order_value END), 2) AS aov,
        ROUND(100.0 * SUM(CASE WHEN delivery_sla_status = 'Delayed' THEN 1 ELSE 0 END) /
              NULLIF(SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END), 0), 2) AS late_delivery_pct,
        ROUND(AVG(review_score), 2) AS avg_review_score
    FROM fact_orders
    GROUP BY 1
    ORDER BY 1;
""")

# 2. Category Unit Economics View (With Assumed Gross Margin & Logistics Cost Benchmarks)
# Assumption: 25% blended product gross margin; actual fulfillment cost = 1.15x freight collected
con.execute("""
    CREATE OR REPLACE VIEW vw_category_unit_economics AS
    SELECT
        primary_category,
        COUNT(DISTINCT order_id) AS total_orders,
        ROUND(SUM(product_gmv), 2) AS total_gmv,
        ROUND(AVG(product_gmv), 2) AS avg_item_price,
        ROUND(SUM(freight_collected), 2) AS total_freight_collected,
        ROUND(AVG(freight_collected / NULLIF(product_gmv, 0)) * 100, 2) AS freight_to_gmv_pct,
        -- Simulated MBA Contribution Margin (CM1)
        ROUND(SUM((product_gmv * 0.25) - (freight_collected * 0.15)), 2) AS est_contribution_margin,
        ROUND(100.0 * SUM((product_gmv * 0.25) - (freight_collected * 0.15)) / NULLIF(SUM(product_gmv), 0), 2) AS cm1_margin_pct,
        ROUND(100.0 * SUM(CASE WHEN delivery_sla_status = 'Delayed' THEN 1 ELSE 0 END) / COUNT(*), 2) AS late_delivery_pct,
        ROUND(AVG(review_score), 2) AS avg_review_score
    FROM fact_orders
    WHERE order_status = 'delivered'
      AND primary_category IS NOT NULL
    GROUP BY 1
    HAVING COUNT(DISTINCT order_id) >= 100
    ORDER BY total_gmv DESC;
""")

# 3. Customer-Level RFM & Retention Base Table
con.execute("""
    CREATE OR REPLACE TABLE dim_customer_rfm AS
    WITH max_dt AS (
        SELECT MAX(order_purchase_timestamp) AS snapshot_date
        FROM fact_orders
        WHERE order_status = 'delivered'
    ),
    cust_orders AS (
        SELECT
            f.customer_unique_id,
            MAX(f.customer_state) AS customer_state,
            MAX(f.customer_city) AS customer_city,
            MIN(f.order_purchase_timestamp) AS first_order_date,
            MAX(f.order_purchase_timestamp) AS last_order_date,
            COUNT(DISTINCT f.order_id) AS frequency,
            ROUND(SUM(f.product_gmv), 2) AS monetary_gmv,
            ROUND(SUM((f.product_gmv * 0.25) - (f.freight_collected * 0.15)), 2) AS lifetime_cm1,
            ROUND(AVG(f.review_score), 2) AS avg_review_score,
            SUM(CASE WHEN f.delivery_sla_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_orders_count,
            ROUND(AVG(f.actual_delivery_days), 1) AS avg_delivery_days
        FROM fact_orders f
        WHERE f.order_status = 'delivered'
        GROUP BY f.customer_unique_id
    )
    SELECT
        c.*,
        DATE_DIFF('day', c.last_order_date, m.snapshot_date) AS recency_days,
        CASE WHEN c.frequency > 1 THEN 1 ELSE 0 END AS is_repeat_customer,
        -- Assumed CAC = 35.00 currency units per acquired customer
        ROUND(c.lifetime_cm1 - 35.00, 2) AS net_ltv_after_cac
    FROM cust_orders c
    CROSS JOIN max_dt m;
""")

# Print quick executive sanity checks
print("--- TOP 5 CATEGORIES BY GMV & MARGIN ---")
print(con.execute("SELECT primary_category, total_orders, total_gmv, cm1_margin_pct, late_delivery_pct, avg_review_score FROM vw_category_unit_economics LIMIT 5").df().to_string(index=False))

print("\n--- SLA DELAY IMPACT ON REVIEW SCORES ---")
print(con.execute("""
    SELECT
        delivery_sla_status,
        COUNT(*) AS orders,
        ROUND(AVG(review_score), 2) AS avg_review,
        ROUND(100.0 * SUM(CASE WHEN review_score <= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_detractors_1_2_star
    FROM fact_orders
    WHERE order_status = 'delivered' AND review_score IS NOT NULL
    GROUP BY 1
""").df().to_string(index=False))

print("\n--- CUSTOMER RETENTION & LTV:CAC SUMMARY ---")
print(con.execute("""
    SELECT
        COUNT(*) AS delivered_customers,
        SUM(is_repeat_customer) AS repeat_customers,
        ROUND(100.0 * AVG(is_repeat_customer), 2) AS repeat_rate_pct,
        ROUND(AVG(monetary_gmv), 2) AS avg_ltv_gmv,
        ROUND(AVG(lifetime_cm1), 2) AS avg_ltv_cm1,
        ROUND(AVG(net_ltv_after_cac), 2) AS avg_net_profit_per_cust
    FROM dim_customer_rfm
""").df().to_string(index=False))

con.close()