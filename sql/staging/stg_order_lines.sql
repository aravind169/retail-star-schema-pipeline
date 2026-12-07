-- Order-line grain. Monetary amounts are derived once here so every
-- downstream consumer uses the same definition of gross, discount and net.
CREATE OR REPLACE TABLE staging.stg_order_lines AS
WITH typed AS (
    SELECT
        TRIM(order_id)                          AS order_id,
        CAST(line_number AS INTEGER)            AS line_number,
        CAST(order_date AS DATE)                AS order_date,
        TRIM(customer_id)                       AS customer_id,
        TRIM(store_id)                          AS store_id,
        TRIM(product_id)                        AS product_id,
        CAST(quantity AS INTEGER)               AS quantity,
        CAST(unit_price AS DECIMAL(12, 2))      AS unit_price,
        CAST(discount_pct AS DECIMAL(5, 4))     AS discount_pct
    FROM raw.orders
)
SELECT
    *,
    CAST(quantity * unit_price AS DECIMAL(14, 2))                                   AS gross_amount,
    CAST(ROUND(quantity * unit_price * discount_pct, 2) AS DECIMAL(14, 2))          AS discount_amount,
    CAST(quantity * unit_price - ROUND(quantity * unit_price * discount_pct, 2) AS DECIMAL(14, 2)) AS net_amount
FROM typed;
