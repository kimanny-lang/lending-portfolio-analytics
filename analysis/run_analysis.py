"""
Load the synthetic data into SQLite, run every query in ../sql, save the results,
and draw the charts used in the README.

Run from the repo root:
    python data/generate_data.py      (only if you want to regenerate the data)
    python analysis/run_analysis.py
"""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, SQL, OUT, CHARTS = ROOT / "data", ROOT / "sql", ROOT / "analysis" / "results", ROOT / "charts"
OUT.mkdir(exist_ok=True)
CHARTS.mkdir(exist_ok=True)

con = sqlite3.connect(":memory:")
for name in ["employers", "borrowers", "loans", "schedule", "repayments"]:
    pd.read_csv(DATA / f"{name}.csv").to_sql(name, con, index=False)

con.executescript((SQL / "00_loan_status_view.sql").read_text())

results = {}
for f in sorted(SQL.glob("0[1-9]_*.sql")):
    df = pd.read_sql_query(f.read_text(), con)
    results[f.stem] = df
    df.to_csv(OUT / f"{f.stem}.csv", index=False)
    print(f"\n=== {f.stem}\n{df.to_string(index=False)}")

# ---- charts --------------------------------------------------------------
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "font.size": 9})
BLUE, GREY, RED = "#1F3864", "#9AA5B1", "#C0392B"

# 1. Monthly disbursements by product
m = results["01_portfolio_overview"].pivot_table(index="month", columns="product",
                                                 values="principal_disbursed", aggfunc="sum").fillna(0)
ax = (m / 1e6).plot(kind="bar", stacked=True, figsize=(9, 3.6),
                     color=[BLUE, "#4A78C2", GREY], width=0.8)
ax.set_ylabel("KES millions")
ax.set_xlabel("")
ax.set_title("Monthly disbursements by product", loc="left", fontweight="bold")
ax.legend(frameon=False, ncol=3, loc="upper left")
plt.xticks(rotation=90)
plt.tight_layout()
plt.savefig(CHARTS / "disbursements_by_month.png")
plt.close()

# 2. Ageing buckets
b = results["03_dpd_buckets"]
colors = [BLUE, "#4A78C2", "#E6A23C", "#D9822B", RED][: len(b)]
ax = b.plot(x="dpd_bucket", y="pct_of_book", kind="bar", legend=False, color=colors, figsize=(5.5, 3.4))
ax.set_ylabel("% of outstanding balance")
ax.set_xlabel("Days past due")
ax.set_title("Ageing of the open book", loc="left", fontweight="bold")
for p in ax.patches:
    ax.annotate(f"{p.get_height():.1f}%", (p.get_x() + p.get_width() / 2, p.get_height()),
                ha="center", va="bottom", fontsize=8)
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(CHARTS / "dpd_ageing.png")
plt.close()

# 3. Vintage collection rate
v = results["04_vintage_collections"]
fig, ax = plt.subplots(figsize=(6.5, 3.4))
ax.plot(v.vintage, v.collection_rate_pct, marker="o", color=BLUE)
ax.set_ylabel("Collected / fallen due (%)")
ax.set_title("Collection rate by disbursement quarter", loc="left", fontweight="bold")
ax.set_ylim(min(80, v.collection_rate_pct.min() - 2), 101)
for x, y in zip(v.vintage, v.collection_rate_pct):
    ax.annotate(f"{y:.1f}", (x, y), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=8)
plt.tight_layout()
plt.savefig(CHARTS / "vintage_collection_rate.png")
plt.close()

# 4. PAR30 by employer payroll-risk grade
risk = pd.read_sql_query("""
    SELECT e.payroll_risk,
           ROUND(100.0 * SUM(CASE WHEN s.dpd > 30 THEN s.outstanding ELSE 0 END) / SUM(s.outstanding), 1) AS par_30
    FROM loan_status s JOIN employers e ON e.employer_id = s.employer_id
    WHERE s.outstanding > 0.01 GROUP BY 1
""", con).set_index("payroll_risk").loc[["low", "medium", "high"]]
risk.to_csv(OUT / "par30_by_employer_risk.csv")
fig, ax = plt.subplots(figsize=(4.5, 3.2))
ax.bar(risk.index, risk.par_30, color=[BLUE, "#E6A23C", RED])
ax.set_ylabel("PAR30 (%)")
ax.set_xlabel("Employer payroll-risk grade")
ax.set_title("PAR30 by employer risk", loc="left", fontweight="bold")
for p in ax.patches:
    ax.annotate(f"{p.get_height():.1f}%", (p.get_x() + p.get_width() / 2, p.get_height()),
                ha="center", va="bottom", fontsize=8)
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(CHARTS / "par30_by_employer_risk.png")
plt.close()
print("\n=== par30_by_employer_risk\n", risk.to_string())
print("\nCharts saved to", CHARTS)
