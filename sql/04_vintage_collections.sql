-- 04. Vintage analysis: collection rate by disbursement quarter
-- Collection rate = amount paid / amount that has fallen due (instalments due on or before the reporting date).
-- Older vintages should be close to fully collected; a weak recent vintage is an early warning.
WITH due AS (
    SELECT loan_id, SUM(amount_due) AS due_to_date
    FROM schedule WHERE due_on <= '2026-11-20' GROUP BY loan_id
),
paid AS (
    SELECT loan_id, SUM(amount) AS paid_to_date
    FROM repayments WHERE paid_on <= '2026-11-20' GROUP BY loan_id
)
SELECT
    strftime('%Y', l.disbursed_on) || '-Q' || ((CAST(strftime('%m', l.disbursed_on) AS INT) + 2) / 3) AS vintage,
    COUNT(*)                                                    AS loans,
    ROUND(SUM(l.principal), 0)                                  AS principal,
    ROUND(SUM(d.due_to_date), 0)                                AS due_to_date,
    ROUND(SUM(COALESCE(p.paid_to_date, 0)), 0)                  AS paid_to_date,
    ROUND(100.0 * SUM(COALESCE(p.paid_to_date, 0)) / SUM(d.due_to_date), 1) AS collection_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN s.dpd > 30 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_loans_30plus
FROM loans l
JOIN due d          ON d.loan_id = l.loan_id
LEFT JOIN paid p    ON p.loan_id = l.loan_id
JOIN loan_status s  ON s.loan_id = l.loan_id
GROUP BY 1
ORDER BY 1;
