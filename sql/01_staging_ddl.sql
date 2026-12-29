-- Staging & Curated Warehouse DDL (Amazon Redshift / PostgreSQL / SQLite compatible)

CREATE TABLE IF NOT EXISTS stg_orders (
    order_id     VARCHAR(50),
    customer_id  VARCHAR(50),
    product_name VARCHAR(200),
    category     VARCHAR(100),
    quantity     INTEGER,
    unit_price   NUMERIC(12, 2),
    order_date   VARCHAR(20),
    region       VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS stg_customers (
    customer_id   VARCHAR(50),
    customer_name VARCHAR(150),
    customer_tier VARCHAR(50),
    country       VARCHAR(20),
    signup_date   VARCHAR(20)
);
