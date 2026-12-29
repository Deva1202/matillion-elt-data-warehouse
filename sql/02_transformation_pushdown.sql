-- Pushdown ELT SQL compiled by Matillion Transformation Job: trans_orders_curated
-- Notice how Matillion chains Filter -> Calculator -> Rank(Deduplicate) -> Join -> Aggregate using CTEs

DROP TABLE IF EXISTS fact_orders;
CREATE TABLE fact_orders AS
WITH filtered_orders AS (
    SELECT
        TRIM(order_id)     AS order_id,
        TRIM(customer_id)  AS customer_id,
        TRIM(product_name) AS product_name,
        TRIM(category)     AS category,
        CAST(quantity AS INTEGER)  AS quantity,
        CAST(unit_price AS REAL)   AS unit_price,
        order_date,
        TRIM(region)       AS region
    FROM stg_orders
    WHERE customer_id IS NOT NULL
      AND TRIM(customer_id) <> ''
      AND CAST(quantity AS INTEGER) > 0
      AND CAST(unit_price AS REAL) > 0
),
calculated_orders AS (
    SELECT
        order_id,
        customer_id,
        product_name,
        category,
        quantity,
        unit_price,
        ROUND(quantity * unit_price, 2) AS total_amount,
        CASE
            WHEN quantity * unit_price >= 300 THEN 'HIGH'
            WHEN quantity * unit_price >= 100 THEN 'MEDIUM'
            ELSE 'LOW'
        END AS order_tier,
        order_date,
        SUBSTR(order_date, 1, 7) AS order_month,
        region,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_date DESC) AS rn
    FROM filtered_orders
)
SELECT
    o.order_id,
    o.customer_id,
    c.customer_name,
    c.customer_tier,
    c.country,
    o.product_name,
    o.category,
    o.quantity,
    o.unit_price,
    o.total_amount,
    o.order_tier,
    o.order_date,
    o.order_month,
    o.region
FROM calculated_orders o
INNER JOIN stg_customers c
    ON o.customer_id = c.customer_id
WHERE o.rn = 1;

DROP TABLE IF EXISTS fact_orders_monthly;
CREATE TABLE fact_orders_monthly AS
SELECT
    order_month,
    region,
    customer_tier,
    category,
    COUNT(order_id)             AS total_orders,
    SUM(quantity)               AS total_units,
    ROUND(SUM(total_amount), 2) AS total_revenue
FROM fact_orders
GROUP BY order_month, region, customer_tier, category
ORDER BY order_month DESC, total_revenue DESC;
