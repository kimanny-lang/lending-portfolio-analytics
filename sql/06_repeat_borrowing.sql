-- 06. Customer behaviour: do borrowers who repay come back?
-- Segment borrowers by how many loans they have taken and by whether they ever went 30+ DPD.
WITH b AS (
    SELECT l.borrower_id,
           COUNT(*)                                   AS loans,
           MAX(CASE WHEN s.dpd > 30 THEN 1 ELSE 0 END) AS ever_30plus,
           ROUND(SUM(l.principal), 0)                 AS lifetime_principal
    FROM loans l JOIN loan_status s ON s.loan_id = l.loan_id
    GROUP BY l.borrower_id
)
SELECT
    CASE WHEN loans = 1 THEN '1 loan' WHEN loans = 2 THEN '2 loans' ELSE '3+ loans' END AS segment,
    COUNT(*)                                            AS borrowers,
    ROUND(AVG(lifetime_principal), 0)                   AS avg_lifetime_principal,
    ROUND(100.0 * AVG(ever_30plus), 1)                  AS pct_with_loan_30plus_now
FROM b
GROUP BY 1
ORDER BY 1;
