-- ============================================================================
-- 03_kpi_queries.sql
-- Monthly KPIs, Cohort Retention, RFM Base, and Unit Economics Views
-- ============================================================================

-- 1. Monthly Executive KPIs
CREATE OR REPLACE VIEW bi_monthly_kpis AS
SELECT
    order_month,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_unique_id) AS active_customers,
    SUM(CASE WHEN order_status = 'delivered' THEN item_gmv ELSE 0 END) AS realized_gmv,
    ROUND(
        100.0 * SUM(CASE WHEN delivery_sla_status = 'Delayed' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN delivery_sla_status IN ('On Time', 'Delayed') THEN 1 ELSE 0 END), 0),
        2
    ) AS late_delivery_pct,
    ROUND(AVG(review_score), 2) AS avg_review_score
FROM bi_fact_orders
WHERE order_status = 'delivered'
GROUP BY order_month
ORDER BY order_month;

-- 2. Customer RFM, Unit Economics & MBA Segmentation
CREATE OR REPLACE VIEW bi_customers_segmented AS
WITH customer_base AS (
    SELECT
        customer_unique_id,
        ANY_VALUE(customer_state) AS customer_state,
        ANY_VALUE(customer_city) AS customer_city,
        MIN(order_purchase_timestamp) AS first_order_date,
        MAX(order_purchase_timestamp) AS last_order_date,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(item_gmv) AS monetary_gmv,
        SUM(total_freight) AS lifetime_freight,
        AVG(delivery_days) AS avg_delivery_days,
        AVG(review_score) AS avg_review_score,
        SUM(CASE WHEN delivery_sla_status = 'Delayed' THEN 1 ELSE 0 END) AS delayed_orders_count,
        CASE WHEN COUNT(DISTINCT order_id) > 1 THEN 1 ELSE 0 END AS is_repeat_customer
    FROM bi_fact_orders
    WHERE order_status = 'delivered'
    GROUP BY customer_unique_id
),
economics AS (
    SELECT
        *,
        DATE_DIFF('day', last_order_date, (SELECT MAX(order_purchase_timestamp) FROM bi_fact_orders)) AS recency_days,
        (monetary_gmv * 0.25) - (lifetime_freight * 0.15) AS lifetime_cm1,
        ((monetary_gmv * 0.25) - (lifetime_freight * 0.15)) - 35.00 AS net_ltv_after_cac
    FROM customer_base
)
SELECT
    *,
    CASE
        WHEN is_repeat_customer = 1 AND lifetime_cm1 >= 40 THEN '1. Champions (Repeat + High Margin)'
        WHEN is_repeat_customer = 1 THEN '2. Repeat Loyalists (Low/Mid Margin)'
        WHEN delayed_orders_count > 0 AND COALESCE(avg_review_score, 5) <= 2 THEN '3. SLA-Burned Detractors (At-Risk)'
        WHEN is_repeat_customer = 0 AND monetary_gmv >= 150 AND COALESCE(avg_review_score, 5) >= 4 THEN '4. High-Value One-Timers (Prime Target)'
        ELSE '5. Low-AOV One-Time Buyers'
    END AS mba_segment
FROM economics;