-- Date dimension covering whole calendar years of sales, with Australian
-- financial year (July-June) and national public holidays.
CREATE OR REPLACE TABLE marts.dim_date AS
WITH bounds AS (
    SELECT
        CAST(DATE_TRUNC('year', MIN(order_date)) AS DATE)                                       AS start_date,
        CAST(DATE_TRUNC('year', MAX(order_date)) + INTERVAL 1 YEAR - INTERVAL 1 DAY AS DATE)    AS end_date
    FROM staging.stg_order_lines
),
spine AS (
    SELECT CAST(UNNEST(GENERATE_SERIES(start_date, end_date, INTERVAL 1 DAY)) AS DATE) AS full_date
    FROM bounds
)
SELECT
    CAST(STRFTIME(s.full_date, '%Y%m%d') AS INTEGER)            AS date_key,
    s.full_date,
    YEAR(s.full_date)                                           AS calendar_year,
    QUARTER(s.full_date)                                        AS calendar_quarter,
    MONTH(s.full_date)                                          AS month_number,
    STRFTIME(s.full_date, '%B')                                 AS month_name,
    CAST(DATE_TRUNC('month', s.full_date) AS DATE)              AS month_start,
    'FY' || CAST(YEAR(s.full_date) + CASE WHEN MONTH(s.full_date) >= 7 THEN 1 ELSE 0 END AS VARCHAR)
                                                                AS financial_year,
    ISODOW(s.full_date)                                         AS day_of_week,
    STRFTIME(s.full_date, '%A')                                 AS day_name,
    ISODOW(s.full_date) IN (6, 7)                               AS is_weekend,
    h.holiday_date IS NOT NULL                                  AS is_public_holiday,
    h.holiday_name
FROM spine AS s
LEFT JOIN staging.stg_public_holidays AS h
    ON h.holiday_date = s.full_date
ORDER BY s.full_date;
