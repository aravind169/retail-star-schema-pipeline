-- One row per customer change record, typed and cleaned.
-- Exact duplicate change records (same customer, same timestamp) are collapsed.
CREATE OR REPLACE TABLE staging.stg_customers AS
SELECT DISTINCT ON (customer_id, record_updated_at)
    TRIM(customer_id)                       AS customer_id,
    TRIM(first_name)                        AS first_name,
    TRIM(last_name)                         AS last_name,
    LOWER(TRIM(email))                      AS email,
    TRIM(city)                              AS city,
    UPPER(TRIM(state))                      AS state,
    TRIM(segment)                           AS segment,
    CAST(record_updated_at AS TIMESTAMP)    AS record_updated_at
FROM raw.customers
ORDER BY customer_id, record_updated_at;
