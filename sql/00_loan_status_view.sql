-- 00. Loan status view used by the other queries.
-- Method: payments are applied to the oldest instalment first. A loan's DPD (days past due)
-- is the number of days since its oldest instalment that is not fully covered by payments.
-- Reporting date is fixed at 2026-11-20 so results are reproducible.
DROP VIEW IF EXISTS loan_status;
CREATE VIEW loan_status AS
WITH params AS (SELECT DATE('2026-11-20') AS as_of),

paid AS (                                    -- total paid per loan up to the reporting date
    SELECT r.loan_id, SUM(r.amount) AS total_paid
    FROM repayments r, params p
    WHERE r.paid_on <= p.as_of
    GROUP BY r.loan_id
),

sched AS (                                   -- running total due per instalment
    SELECT s.*,
           SUM(s.amount_due) OVER (PARTITION BY s.loan_id ORDER BY s.instalment_no) AS cum_due
    FROM schedule s
),

oldest_unpaid AS (                           -- first instalment not covered by payments
    SELECT s.loan_id, MIN(s.due_on) AS oldest_unpaid_due
    FROM sched s
    LEFT JOIN paid p ON p.loan_id = s.loan_id
    WHERE s.cum_due > COALESCE(p.total_paid, 0) + 0.01
    GROUP BY s.loan_id
),

ls AS (
    SELECT l.loan_id, l.employer_id, l.product, l.disbursed_on, l.principal, l.total_due,
           COALESCE(p.total_paid, 0)                                   AS total_paid,
           ROUND(l.total_due - COALESCE(p.total_paid, 0), 2)           AS outstanding,
           CASE WHEN o.oldest_unpaid_due IS NULL
                  OR o.oldest_unpaid_due >= (SELECT as_of FROM params) THEN 0
                ELSE CAST(julianday((SELECT as_of FROM params)) - julianday(o.oldest_unpaid_due) AS INT)
           END                                                         AS dpd       -- BigQuery: DATE_DIFF(as_of, oldest_unpaid_due, DAY)
    FROM loans l
    LEFT JOIN paid p          ON p.loan_id = l.loan_id
    LEFT JOIN oldest_unpaid o ON o.loan_id = l.loan_id
)

SELECT * FROM ls;
