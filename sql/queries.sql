-- Supply Chain Delivery Reliability Monitor — SQL analysis (SQLite/DuckDB-compatible)
-- Table: order_lines (cleaned DataCo subset, canceled lines already excluded)

-- @name: late_by_shipping_mode
WITH mode_stats AS (
    SELECT shipping_mode,
           COUNT(*) AS lines,
           SUM(is_late) AS late_lines,
           AVG(actual_days) AS avg_actual,
           AVG(scheduled_days) AS avg_scheduled,
           SUM(sales) AS sales,
           SUM(CASE WHEN is_late = 1 THEN sales ELSE 0 END) AS late_sales
    FROM order_lines
    GROUP BY shipping_mode
)
SELECT *,
       ROUND(100.0 * late_lines / lines, 2) AS late_rate_pct,
       ROUND(100.0 * late_sales / sales, 2) AS late_sales_pct,
       RANK() OVER (ORDER BY 1.0 * late_lines / lines DESC) AS late_rank
FROM mode_stats
ORDER BY late_rate_pct DESC;

-- @name: monthly_trend_with_rolling
WITH monthly AS (
    SELECT substr(order_date, 1, 7) AS month,
           COUNT(*) AS lines,
           SUM(is_late) AS late_lines
    FROM order_lines
    GROUP BY month
)
SELECT month, lines, late_lines,
       ROUND(100.0 * late_lines / lines, 2) AS late_rate_pct,
       ROUND(AVG(100.0 * late_lines / lines) OVER (
           ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS rolling_3m_late_pct,
       LAG(ROUND(100.0 * late_lines / lines, 2)) OVER (ORDER BY month) AS prev_month_late_pct
FROM monthly
ORDER BY month;

-- @name: category_ranking
WITH cat AS (
    SELECT category,
           COUNT(*) AS lines,
           SUM(is_late) AS late_lines,
           SUM(sales) AS sales
    FROM order_lines
    GROUP BY category
    HAVING COUNT(*) >= 500
)
SELECT *,
       ROUND(100.0 * late_lines / lines, 2) AS late_rate_pct,
       DENSE_RANK() OVER (ORDER BY 1.0 * late_lines / lines DESC) AS late_dense_rank,
       ROUND(100.0 * sales / SUM(sales) OVER (), 2) AS sales_share_pct
FROM cat
ORDER BY late_rate_pct DESC;

-- @name: market_vs_overall
WITH overall AS (SELECT AVG(is_late) AS overall_late_rate FROM order_lines),
     market_stats AS (
         SELECT market, COUNT(*) AS lines, SUM(is_late) AS late_lines
         FROM order_lines GROUP BY market
     )
SELECT m.market, m.lines, m.late_lines,
       ROUND(100.0 * m.late_lines / m.lines, 2) AS late_rate_pct,
       ROUND(100.0 * (1.0 * m.late_lines / m.lines - o.overall_late_rate), 2) AS pp_vs_overall
FROM market_stats m CROSS JOIN overall o
ORDER BY late_rate_pct DESC;

-- @name: delay_distribution
SELECT delay_days,
       COUNT(*) AS late_lines,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_late_pct,
       ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY delay_days) / SUM(COUNT(*)) OVER (), 2) AS cumulative_pct
FROM order_lines
WHERE is_late = 1
GROUP BY delay_days
ORDER BY delay_days;

-- @name: promise_gap_by_mode
SELECT shipping_mode,
       scheduled_days AS promised_days,
       COUNT(*) AS lines,
       ROUND(AVG(actual_days), 2) AS avg_actual_days,
       MIN(actual_days) AS min_actual,
       MAX(actual_days) AS max_actual,
       ROUND(100.0 * AVG(is_late), 2) AS late_rate_pct
FROM order_lines
GROUP BY shipping_mode, scheduled_days
ORDER BY shipping_mode;
