-- ============================================================================
-- 02_data_cleaning.sql
-- Deduplication, null handling, join fan-out prevention & delivery SLA flags
-- ============================================================================

CREATE OR REPLACE VIEW bi_fact_orders AS
WITH dedup_reviews AS (
    SELECT
        order_id,
        review_score,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY review_creation_date DESC, review_answer_timestamp DESC
        ) AS rn
    FROM raw_order_reviews
),
order_items_agg AS (
    SELECT
        order_id,
        COUNT(order_item_id) AS item_count,
        COALESCE(SUM(price), 0) AS item_gmv,
        COALESCE(SUM(freight_value), 0) AS total_freight
    FROM raw_order_items
    GROUP BY order_id
),
payments_agg AS (
    SELECT
        order_id,
        COALESCE(SUM(payment_value), 0) AS payment_total,
        MAX(payment_installments) AS max_installments
    FROM raw_order_payments
    GROUP BY order_id
)
SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_state,
    c.customer_city,
    o.order_status,
    o.order_purchase_timestamp,
    DATE_TRUNC('month', o.order_purchase_timestamp) AS order_month,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    COALESCE(oi.item_gmv, 0) AS item_gmv,
    COALESCE(oi.total_freight, 0) AS total_freight,
    COALESCE(p.payment_total, 0) AS payment_total,
    r.review_score,
    DATE_DIFF('day', o.order_purchase_timestamp, o.order_delivered_customer_date) AS delivery_days,
    CASE
        WHEN o.order_status != 'delivered' OR o.order_delivered_customer_date IS NULL THEN 'Not Delivered'
        WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 'Delayed'
        ELSE 'On Time'
    END AS delivery_sla_status
FROM raw_orders o
JOIN raw_customers c
    ON o.customer_id = c.customer_id
LEFT JOIN order_items_agg oi
    ON o.order_id = oi.order_id
LEFT JOIN payments_agg p
    ON o.order_id = p.order_id
LEFT JOIN dedup_reviews r
    ON o.order_id = r.order_id AND r.rn = 1;