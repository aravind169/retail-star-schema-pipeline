-- Top 10 products by net revenue, with their share of total revenue.
WITH product_sales AS (
    SELECT
        p.product_name,
        p.category,
        CAST(SUM(f.quantity) AS INTEGER) AS units,
        SUM(f.net_amount)   AS net_revenue
    FROM marts.fact_sales AS f
    JOIN marts.dim_product AS p ON p.product_key = f.product_key
    GROUP BY p.product_name, p.category
)
SELECT
    RANK() OVER (ORDER BY net_revenue DESC)                         AS rank,
    product_name,
    category,
    units,
    CAST(ROUND(net_revenue, 0) AS BIGINT)                          AS net_revenue,
    ROUND(100 * net_revenue / SUM(net_revenue) OVER (), 2)          AS pct_of_total
FROM product_sales
ORDER BY net_revenue DESC
LIMIT 10;
