-- Sales fact at order-line grain (one row per order_id + line_number).
-- The customer key is the SCD2 version that was valid on the order date, so
-- history (e.g. sales by the state a customer lived in at the time) is preserved.
-- Unmatched lookups fall back to the unknown member (-1) instead of being dropped.
CREATE OR REPLACE TABLE marts.fact_sales AS
SELECT
    ol.order_id,
    ol.line_number,
    CAST(STRFTIME(ol.order_date, '%Y%m%d') AS INTEGER)      AS date_key,
    COALESCE(dc.customer_key, -1)                           AS customer_key,
    COALESCE(dp.product_key, -1)                            AS product_key,
    COALESCE(ds.store_key, -1)                              AS store_key,
    ol.quantity,
    ol.unit_price,
    ol.discount_pct,
    ol.gross_amount,
    ol.discount_amount,
    ol.net_amount,
    CAST(ol.quantity * dp.unit_cost AS DECIMAL(14, 2))      AS cost_amount
FROM staging.stg_order_lines AS ol
LEFT JOIN marts.dim_customer AS dc
    ON  dc.customer_id = ol.customer_id
    AND ol.order_date BETWEEN dc.effective_from AND dc.effective_to
LEFT JOIN marts.dim_product AS dp
    ON dp.product_id = ol.product_id
LEFT JOIN marts.dim_store AS ds
    ON ds.store_id = ol.store_id;
