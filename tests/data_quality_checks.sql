-- Data quality checks run after gold table refresh
-- Fails the job if any check returns rows (indicating issues)

-- Check 1: fact_daily_sales should have no NULL order_date
SELECT 'NULL order_date in fact_daily_sales' AS check_name, COUNT(*) AS failures
FROM vdm_classic_aerfvt_catalog.gold.fact_daily_sales
WHERE order_date IS NULL
HAVING COUNT(*) > 0

UNION ALL

-- Check 2: fact_daily_sales net_revenue should not be negative
SELECT 'Negative net_revenue in fact_daily_sales', COUNT(*)
FROM vdm_classic_aerfvt_catalog.gold.fact_daily_sales
WHERE net_revenue < 0
HAVING COUNT(*) > 0

UNION ALL

-- Check 3: dim_customers should have unique customer_id (current records)
SELECT 'Duplicate customer_id in dim_customers', COUNT(*)
FROM (
  SELECT customer_id, COUNT(*) AS cnt
  FROM vdm_classic_aerfvt_catalog.gold.dim_customers
  WHERE __END_AT IS NULL
  GROUP BY customer_id
  HAVING COUNT(*) > 1
)
HAVING COUNT(*) > 0

UNION ALL

-- Check 4: dim_orders should have valid status values
SELECT 'Invalid status in dim_orders', COUNT(*)
FROM vdm_classic_aerfvt_catalog.gold.dim_orders
WHERE status NOT IN ('completed', 'pending', 'cancelled', 'returned')
HAVING COUNT(*) > 0

UNION ALL

-- Check 5: fact_customer_360 revenue_segment should be valid
SELECT 'Invalid revenue_segment in fact_customer_360', COUNT(*)
FROM vdm_classic_aerfvt_catalog.gold.fact_customer_360
WHERE revenue_segment NOT IN ('No Purchase', 'Low Value', 'Mid Value', 'High Value')
HAVING COUNT(*) > 0;
