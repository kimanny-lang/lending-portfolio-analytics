"""
Generate a synthetic employer-based (check-off) lending portfolio.

Everything here is made up: no real company, customer or loan data.
The structure mirrors how payroll-deducted lending works in Kenya:
employers sign up, their staff borrow, and instalments are deducted from payroll.

Outputs (CSV, in this folder):
  employers.csv, borrowers.csv, loans.csv, schedule.csv, repayments.csv
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
AS_OF = pd.Timestamp("2026-11-20")

SECTORS = ["Security services", "Logistics", "Healthcare", "Retail", "Tech", "Manufacturing", "NGO", "Hospitality"]
PRODUCTS = {
    # product: (tenure options in months, monthly flat rate, share of loans)
    "Salary Advance": ([1], 0.05, 0.55),
    "Short-Term Loan": ([3, 6], 0.045, 0.35),
    "Payroll Financing": ([1, 2], 0.04, 0.10),
}

# --- employers ---------------------------------------------------------
n_emp = 45
employers = pd.DataFrame({
    "employer_id": [f"E{i:03d}" for i in range(1, n_emp + 1)],
    "sector": rng.choice(SECTORS, n_emp),
    "headcount": rng.integers(15, 400, n_emp),
    "onboarded_on": pd.to_datetime("2024-03-01") + pd.to_timedelta(rng.integers(0, 700, n_emp), unit="D"),
    # a few employers have unstable payroll: they drive most arrears
    "payroll_risk": rng.choice(["low", "medium", "high"], n_emp, p=[0.6, 0.28, 0.12]),
})

# --- borrowers ---------------------------------------------------------
n_bor = 900
borrowers = pd.DataFrame({
    "borrower_id": [f"B{i:04d}" for i in range(1, n_bor + 1)],
    "employer_id": rng.choice(employers.employer_id, n_bor),
    "net_salary": rng.lognormal(mean=np.log(55000), sigma=0.45, size=n_bor).round(-2),
})

# --- loans -------------------------------------------------------------
rows = []
loan_no = 1
for _, b in borrowers.iterrows():
    emp = employers.loc[employers.employer_id == b.employer_id].iloc[0]
    n_loans = rng.poisson(1.4) + 1
    start = max(emp.onboarded_on, pd.Timestamp("2025-01-01"))
    for _ in range(n_loans):
        product = rng.choice(list(PRODUCTS), p=[v[2] for v in PRODUCTS.values()])
        tenures, rate, _ = PRODUCTS[product]
        tenure = int(rng.choice(tenures))
        disbursed = start + pd.to_timedelta(int(rng.integers(0, 640)), unit="D")
        if disbursed > AS_OF - pd.Timedelta(days=5):
            continue
        # one-third rule: instalment capped at a third of net salary
        cap = b.net_salary / 3 * tenure / (1 + rate * tenure)
        principal = float(min(rng.uniform(0.2, 1.0) * cap, 300000)).__round__(-2)
        if principal < 1000:
            continue
        rows.append(dict(
            loan_id=f"L{loan_no:05d}", borrower_id=b.borrower_id, employer_id=b.employer_id,
            product=product, disbursed_on=disbursed.normalize(), principal=principal,
            tenure_months=tenure, monthly_rate=rate,
        ))
        loan_no += 1
loans = pd.DataFrame(rows).sort_values("disbursed_on").reset_index(drop=True)
loans["total_due"] = (loans.principal * (1 + loans.monthly_rate * loans.tenure_months)).round(2)

# --- schedule (one instalment per payroll month) -------------------------
sched = []
for _, l in loans.iterrows():
    inst = round(l.total_due / l.tenure_months, 2)
    first_due = (l.disbursed_on + pd.offsets.MonthEnd(1))
    if (first_due - l.disbursed_on).days < 10:      # too close to payroll: start next month
        first_due = first_due + pd.offsets.MonthEnd(1)
    for k in range(l.tenure_months):
        sched.append(dict(loan_id=l.loan_id, instalment_no=k + 1,
                          due_on=(first_due + pd.offsets.MonthEnd(k)).normalize(), amount_due=inst))
schedule = pd.DataFrame(sched)

# --- repayments: payroll deductions, sometimes late, partial or missed ----
risk_miss = {"low": 0.015, "medium": 0.05, "high": 0.14}
emp_risk = employers.set_index("employer_id").payroll_risk
pays = []
for _, s in schedule[schedule.due_on <= AS_OF].iterrows():
    l_emp = loans.loc[loans.loan_id == s.loan_id, "employer_id"].iloc[0]
    p_miss = risk_miss[emp_risk[l_emp]]
    r = rng.random()
    if r < p_miss:                                   # missed (staff exit, late payroll...)
        if rng.random() < 0.65:                      # most are recovered later by the collections team
            rec_on = s.due_on + pd.Timedelta(days=int(rng.integers(25, 80)))
            if rec_on <= AS_OF:
                pays.append(dict(loan_id=s.loan_id, paid_on=rec_on.normalize(),
                                 amount=s.amount_due, channel="collections"))
        continue
    late = int(rng.choice([0, 0, 0, 3, 8, 20, 45], p=[.55, .15, .1, .08, .06, .04, .02]))
    paid_on = s.due_on + pd.Timedelta(days=late)
    if paid_on > AS_OF:
        continue
    share = 1.0 if rng.random() > 0.06 else round(float(rng.uniform(0.3, 0.9)), 2)
    pays.append(dict(loan_id=s.loan_id, paid_on=paid_on.normalize(),
                     amount=round(s.amount_due * share, 2), channel="payroll" if late <= 3 else "mpesa"))
    if share < 1 and rng.random() < 0.75:            # short payments are usually topped up later
        top_on = paid_on + pd.Timedelta(days=int(rng.integers(10, 45)))
        if top_on <= AS_OF:
            pays.append(dict(loan_id=s.loan_id, paid_on=top_on.normalize(),
                             amount=round(s.amount_due * (1 - share), 2), channel="mpesa"))
repayments = pd.DataFrame(pays)
repayments.insert(0, "payment_id", [f"P{i:06d}" for i in range(1, len(repayments) + 1)])

for name, df in dict(employers=employers, borrowers=borrowers, loans=loans,
                     schedule=schedule, repayments=repayments).items():
    df.to_csv(f"{name}.csv", index=False, date_format="%Y-%m-%d")
    print(f"{name:11s} {len(df):6d} rows")
