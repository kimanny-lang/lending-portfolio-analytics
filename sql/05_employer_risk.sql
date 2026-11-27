-- 05. Where does the risk sit? Arrears concentration by employer
-- In check-off lending, repayment depends on the employer's payroll, so risk clusters by employer.
SELECT
    e.employer_id,
    e.sector,
    e.payroll_risk,
    COUNT(*)                                                         AS open_loans,
    ROUND(SUM(s.outstanding), 0)                                     AS outstanding,
    ROUND(SUM(CASE WHEN s.dpd > 30 THEN s.outstanding ELSE 0 END), 0) AS outstanding_30plus,
    ROUND(100.0 * SUM(CASE WHEN s.dpd > 30 THEN s.outstanding ELSE 0 END) / SUM(s.outstanding), 1) AS par_30
FROM loan_status s
JOIN employers e ON e.employer_id = s.employer_id
WHERE s.outstanding > 0.01
GROUP BY 1, 2, 3
HAVING SUM(CASE WHEN s.dpd > 30 THEN s.outstanding ELSE 0 END) > 0
ORDER BY outstanding_30plus DESC
LIMIT 10;
