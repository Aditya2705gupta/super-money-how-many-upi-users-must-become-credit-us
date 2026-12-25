"""Synthetic payers and the published FY26 figures for the super.money funnel scorecard. Fixed seed.

Every payer stands for 1,000 real monthly UPI users (20,000 payers = the ~20 million monthly users in RESEARCH.md).
Calibrated to public facts, all from RESEARCH.md:
- 403.96 million transactions worth Rs 21,192 crore in Nov 2026 (Inc42 / MediaNama): 20.2 payments per monthly
  user and a Rs 525 value-weighted average ticket.
- ~20 million monthly users (RetailIntel / nstartup, Sep 2026); 72% under 30 (super.money release, Feb 2026).
- Cashback: Rs 2-7 on the first 5 payments, then Rs 0.10 (Google Play review, 30 Nov 2026), merchant UPI only.
- FY26 loan-marketplace revenue Rs 247.8 crore (productgrowth.in / IncBusiness): the adoption rate is calibrated so
  that at the default Rs 2,000 a year per credit user the synthetic funnel reproduces it.
The funnel shape (who is eligible, approved, adopts and repays) is my assumption, not super.money data.
"""
import csv
from pathlib import Path

import numpy as np

SEED = 42
N = 20_000
DATA = Path(__file__).parent / "data"

MAU = 20e6                       # monthly UPI users
TXN_PER_USER = 403.96e6 / MAU    # 20.2 payments a month
TICKET = 21_192e7 / 403.96e6     # Rs 524.6
REV_PER_CREDIT_USER = 2_000      # Rs a year, default assumption (shown as a sensitivity band, Rs 500-5,000)
LOAN_REV_CR = 247.8

PUBLISHED = [  # metric, value, unit, source (all cited in RESEARCH.md)
    ("fy26_revenue", 292.4, "Rs crore", "https://productgrowth.in/insights/fintech/super-money-fy26-numbers-what-it-means-for-builders/"),
    ("fy25_revenue", 88.8, "Rs crore", "https://incbusiness.in/news/supermoney-fy26-revenue-triples-to-rs-2924-crore"),
    ("fy26_loan_revenue", LOAN_REV_CR, "Rs crore", "https://productgrowth.in/insights/fintech/super-money-fy26-numbers-what-it-means-for-builders/"),
    ("fy26_net_loss", 263.8, "Rs crore", "https://productgrowth.in/insights/fintech/super-money-fy26-numbers-what-it-means-for-builders/"),
    ("fy26_marketing", 341.0, "Rs crore", "https://productgrowth.in/insights/fintech/super-money-fy26-numbers-what-it-means-for-builders/"),
    ("monthly_users", 20.0, "million", "https://www.retailintel.in/brand/super-money"),
]


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def payers(seed: int = SEED, n: int = N) -> dict:
    rng = np.random.default_rng(seed)
    young = rng.random(n) < 0.72
    tenure = np.clip(rng.exponential(9, n).astype(int) + 1, 1, 28)  # months since joining; launch Aug 2024
    txns = rng.lognormal(np.where(young, 2.95, 2.7), 0.7)
    txns = np.maximum(1, np.round(txns * TXN_PER_USER / txns.mean())).astype(int)
    ticket = rng.lognormal(np.where(young, 5.9, 6.3), 0.6)
    ticket = np.round(ticket * TICKET * txns.sum() / (txns * ticket).sum(), 2)
    merchant = np.round(rng.beta(np.where(young, 4.5, 3.5), 3, n), 3)

    # cashback on merchant payments: Rs 2-7 on a new payer's first 5, then Rs 0.10
    m_pay = np.round(txns * merchant).astype(int)
    first = np.where(tenure == 1, np.minimum(m_pay, 5), 0)
    cashback = np.round(first * rng.uniform(2, 7, n) + (m_pay - first) * 0.10, 2)

    # funnel (assumed shape): history -> eligible, ticket and age -> approved, shopping -> adopted
    lt, lk = np.log(txns / TXN_PER_USER), np.log(ticket / TICKET)
    eligible = rng.random(n) < sigmoid(-1.3 + 0.07 * np.minimum(tenure, 24) + 0.6 * lt)
    approved = eligible & (rng.random(n) < sigmoid(-0.1 + 0.7 * lk + 0.4 * ~young))
    u, p_adopt = rng.random(n), 1.2 * (merchant - 0.58) + 0.4 * lt
    target = round(n * LOAN_REV_CR * 1e7 / REV_PER_CREDIT_USER / MAU)  # 61.95 per 1,000
    lo, hi = -6.0, 6.0
    for _ in range(60):  # bisection on the adoption intercept: hit FY26 loan revenue at the default assumption
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if (approved & (u < sigmoid(mid + p_adopt))).sum() < target else (lo, mid)
    adopted = approved & (u < sigmoid(hi + p_adopt))
    w = np.stack([np.full(n, 1.0), 2.5 * merchant, np.where(~young, 1.2, 0.4) * np.exp(lk)], 1)
    pick = (rng.random(n)[:, None] > np.cumsum(w / w.sum(1, keepdims=True), 1)).sum(1)
    product = np.where(adopted, np.array(["secured_card", "checkout_credit", "personal_loan"])[np.minimum(pick, 2)], "none")
    repaying = adopted & (rng.random(n) < sigmoid(2.3 + 0.3 * lk - 0.6 * (young & (tenure < 6))))
    return dict(payer_id=np.arange(1, n + 1), age_band=np.where(young, "under_30", "30_plus"), tenure_months=tenure,
                txns_month=txns, avg_ticket=ticket, merchant_share=merchant, cashback_rs_month=cashback,
                eligible=eligible.astype(int), approved=approved.astype(int), adopted=adopted.astype(int),
                product=product, repaying=repaying.astype(int))


def generate(seed: int = SEED) -> Path:
    DATA.mkdir(exist_ok=True)
    with (DATA / "published_figures.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value", "unit", "source"])
        w.writerows(PUBLISHED)
    cols = payers(seed)
    out = DATA / "payers.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(zip(*[c.tolist() for c in cols.values()]))
    return out


if __name__ == "__main__":
    print(f"wrote {generate()}")
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from model.cohorts import run as cohorts
    print(cohorts())
