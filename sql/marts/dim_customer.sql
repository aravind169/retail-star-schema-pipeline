-- Customer dimension as SCD Type 2.
-- Each source change record becomes a version. A version is valid from the date
-- it was recorded until the day before the next version; the latest version is
-- open-ended (9999-12-31) and flagged as current.
-- Key -1 is the Kimball "unknown member" for facts that cannot be matched.
CREATE OR REPLACE TABLE marts.dim_customer AS
WITH versions AS (
    SELECT
        *,
        CAST(record_updated_at AS DATE) AS effective_from,
        LEAD(CAST(record_updated_at AS DATE)) OVER (
            PARTITION BY customer_id ORDER BY record_updated_at
        ) AS next_effective_from
    FROM staging.stg_customers
)
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY customer_id, effective_from) AS INTEGER) AS customer_key,
    customer_id,
    first_name,
    last_name,
    email,
    city,
    state,
    segment,
    effective_from,
    COALESCE(CAST(next_effective_from - INTERVAL 1 DAY AS DATE), DATE '9999-12-31') AS effective_to,
    next_effective_from IS NULL                                                     AS is_current
FROM versions

UNION ALL

SELECT -1, 'UNKNOWN', 'Unknown', 'Unknown', NULL, 'Unknown', 'Unknown', 'Unknown',
       DATE '1900-01-01', DATE '9999-12-31', TRUE;
