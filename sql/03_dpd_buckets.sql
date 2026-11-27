-- 03. Ageing: open balance by DPD bucket (the view a credit team reviews weekly)
SELECT
    CASE WHEN dpd = 0   THEN '0 Current'
         WHEN dpd <= 30 THEN '1-30'
         WHEN dpd <= 60 THEN '31-60'
         WHEN dpd <= 90 THEN '61-90'
         ELSE '90+' END                           AS dpd_bucket,
    COUNT(*)                                     AS loans,
    ROUND(SUM(outstanding), 0)                   AS outstanding,
    ROUND(100.0 * SUM(outstanding) / (SELECT SUM(outstanding) FROM loan_status WHERE outstanding > 0.01), 1) AS pct_of_book
FROM loan_status
WHERE outstanding > 0.01
GROUP BY 1
ORDER BY 1;
