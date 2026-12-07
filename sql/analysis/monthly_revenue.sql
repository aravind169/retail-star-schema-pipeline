-- Monthly net revenue, gross margin and year-over-year growth.
WITH monthly AS (
    SELECT
        d.month_start,
        COUNT(DISTINCT f.order_id)          AS orders,
        SUM(f.net_amount)                   AS net_revenue,
        SUM(f.net_amount - f.cost_amount)   AS gross_profit
    FROM marts.fact_sales AS f
    JOIN marts.dim_date AS d ON d.date_key = f.date_key
    GROUP BY d.month_start
)
SELECT
    STRFTIME(month_start, '%Y-%m')                                          AS month,
    orders,
    CAST(ROUND(net_revenue, 0) AS BIGINT)                                  AS net_revenue,
    ROUND(100 * gross_profit / net_revenue, 1)                              AS gross_margin_pct,
    ROUND(100 * (net_revenue / LAG(net_revenue, 12) OVER (ORDER BY month_start) - 1), 1) AS yoy_growth_pct
FROM monthly
ORDER BY month_start;
