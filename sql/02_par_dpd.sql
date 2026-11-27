-- 02. Portfolio at Risk (PAR) by product, as at 2026-11-20
-- PARx = outstanding balance of loans more than x days past due / total outstanding balance.
-- Uses the loan_status view (00_loan_status_view.sql).
WITH by_product AS (
    SELECT product AS segment, outstanding, dpd FROM loan_status WHERE outstanding > 0.01
    UNION ALL
    SELECT 'All products', outstanding, dpd FROM loan_status WHERE outstanding > 0.01
)
SELECT
    segment,
    COUNT(*)                                                                  AS open_loans,
    ROUND(SUM(outstanding), 0)                                                AS outstanding,
    ROUND(100.0 * SUM(CASE WHEN dpd > 0  THEN outstanding END) / SUM(outstanding), 1) AS par_1,
    ROUND(100.0 * SUM(CASE WHEN dpd > 30 THEN outstanding END) / SUM(outstanding), 1) AS par_30,
    ROUND(100.0 * SUM(CASE WHEN dpd > 60 THEN outstanding END) / SUM(outstanding), 1) AS par_60,
    ROUND(100.0 * SUM(CASE WHEN dpd > 90 THEN outstanding END) / SUM(outstanding), 1) AS par_90
FROM by_product
GROUP BY segment
ORDER BY segment = 'All products', segment;
