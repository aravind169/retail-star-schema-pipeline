CREATE OR REPLACE TABLE staging.stg_products AS
SELECT
    TRIM(product_id)                        AS product_id,
    TRIM(product_name)                      AS product_name,
    TRIM(category)                          AS category,
    TRIM(subcategory)                       AS subcategory,
    TRIM(brand)                             AS brand,
    CAST(unit_cost AS DECIMAL(12, 2))       AS unit_cost,
    CAST(list_price AS DECIMAL(12, 2))      AS list_price
FROM raw.products;
