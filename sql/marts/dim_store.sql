-- Store dimension (SCD Type 1).
CREATE OR REPLACE TABLE marts.dim_store AS
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY store_id) AS INTEGER) AS store_key,
    store_id,
    store_name,
    city,
    state,
    region,
    open_date
FROM staging.stg_stores

UNION ALL

SELECT -1, 'UNKNOWN', 'Unknown', 'Unknown', 'Unknown', 'Unknown', NULL;
