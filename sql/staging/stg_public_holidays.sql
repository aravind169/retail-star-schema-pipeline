-- National public holidays only (state-specific holidays are kept in the raw table).
CREATE OR REPLACE TABLE staging.stg_public_holidays AS
SELECT
    CAST(holiday_date AS DATE)              AS holiday_date,
    STRING_AGG(holiday_name, ' / ' ORDER BY holiday_name) AS holiday_name
FROM raw.au_public_holidays
WHERE CAST(is_national AS BOOLEAN)
GROUP BY CAST(holiday_date AS DATE);
