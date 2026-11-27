-- 01. Portfolio overview: disbursements by month and product
-- Answers: how much are we lending, in which products, and is it growing?
SELECT
    strftime('%Y-%m', disbursed_on)            AS month,          -- BigQuery: FORMAT_DATE('%Y-%m', disbursed_on)
    product,
    COUNT(*)                                   AS loans,
    COUNT(DISTINCT borrower_id)                AS borrowers,
    ROUND(SUM(principal), 0)                   AS principal_disbursed,
    ROUND(SUM(total_due - principal), 0)       AS expected_interest
FROM loans
GROUP BY 1, 2
ORDER BY 1, 2;
