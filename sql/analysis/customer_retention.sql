-- Quarterly cohort retention: of the customers whose first purchase fell in a
-- quarter, what share bought again 1, 2 and 4 quarters later?
-- Note the join back to dim_customer on customer_id: with SCD Type 2 one
-- customer can have several surrogate keys, so the natural key identifies people.
WITH customer_quarters AS (
    SELECT DISTINCT
        c.customer_id,
        CAST(DATE_TRUNC('quarter', d.full_date) AS DATE) AS activity_quarter
    FROM marts.fact_sales AS f
    JOIN marts.dim_customer AS c ON c.customer_key = f.customer_key
    JOIN marts.dim_date AS d ON d.date_key = f.date_key
),
cohorts AS (
    SELECT customer_id, MIN(activity_quarter) AS cohort_quarter
    FROM customer_quarters
    GROUP BY customer_id
),
activity AS (
    SELECT
        c.cohort_quarter,
        cq.customer_id,
        DATEDIFF('quarter', c.cohort_quarter, cq.activity_quarter) AS quarters_since_first
    FROM customer_quarters AS cq
    JOIN cohorts AS c USING (customer_id)
),
summary AS (
    SELECT
        cohort_quarter,
        COUNT(*) FILTER (WHERE quarters_since_first = 0) AS new_customers,
        COUNT(*) FILTER (WHERE quarters_since_first = 1) AS active_q1,
        COUNT(*) FILTER (WHERE quarters_since_first = 2) AS active_q2,
        COUNT(*) FILTER (WHERE quarters_since_first = 4) AS active_q4
    FROM activity
    GROUP BY cohort_quarter
)
SELECT
    STRFTIME(cohort_quarter, '%Y') || '-Q' || CAST(QUARTER(cohort_quarter) AS VARCHAR) AS cohort,
    new_customers,
    ROUND(100.0 * active_q1 / new_customers, 1) AS retained_after_1q_pct,
    ROUND(100.0 * active_q2 / new_customers, 1) AS retained_after_2q_pct,
    ROUND(100.0 * active_q4 / new_customers, 1) AS retained_after_4q_pct
FROM summary
WHERE cohort_quarter <= (SELECT MAX(activity_quarter) - INTERVAL 12 MONTH FROM customer_quarters)
ORDER BY cohort_quarter;
