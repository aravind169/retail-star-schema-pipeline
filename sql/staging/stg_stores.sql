CREATE OR REPLACE TABLE staging.stg_stores AS
SELECT
    TRIM(store_id)                          AS store_id,
    TRIM(store_name)                        AS store_name,
    TRIM(city)                              AS city,
    UPPER(TRIM(state))                      AS state,
    TRIM(region)                            AS region,
    CAST(open_date AS DATE)                 AS open_date
FROM raw.stores;
