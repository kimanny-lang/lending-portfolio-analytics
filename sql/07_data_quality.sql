-- 07. Data quality checks to run before any report goes out
-- Each row is one check; a non-zero "issues" value needs investigating.
SELECT 'Duplicate loan IDs' AS check_name,
       (SELECT COUNT(*) - COUNT(DISTINCT loan_id) FROM loans) AS issues
UNION ALL
SELECT 'Repayments with no matching loan',
       (SELECT COUNT(*) FROM repayments r LEFT JOIN loans l ON l.loan_id = r.loan_id WHERE l.loan_id IS NULL)
UNION ALL
SELECT 'Loans overpaid (paid > total due)',
       (SELECT COUNT(*) FROM loan_status WHERE total_paid > total_due + 1)
UNION ALL
SELECT 'Repayments dated before disbursement',
       (SELECT COUNT(*) FROM repayments r JOIN loans l ON l.loan_id = r.loan_id WHERE r.paid_on < l.disbursed_on)
UNION ALL
SELECT 'Instalment above one-third of net salary',
       (SELECT COUNT(*) FROM loans l JOIN borrowers b ON b.borrower_id = l.borrower_id
        WHERE l.total_due / l.tenure_months > b.net_salary / 3 + 1)
UNION ALL
SELECT 'Loans with no schedule',
       (SELECT COUNT(*) FROM loans l LEFT JOIN schedule s ON s.loan_id = l.loan_id WHERE s.loan_id IS NULL);
