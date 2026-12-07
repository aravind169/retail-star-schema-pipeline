-- Product dimension (SCD Type 1: attributes are overwritten on change).
CREATE OR REPLACE TABLE marts.dim_product AS
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY product_id) AS INTEGER) AS product_key,
    product_id,
    product_name,
    category,
    subcategory,
    brand,
    unit_cost,
    list_price
FROM staging.stg_products

UNION ALL

SELECT -1, 'UNKNOWN', 'Unknown', 'Unknown', 'Unknown', 'Unknown', NULL, NULL;
