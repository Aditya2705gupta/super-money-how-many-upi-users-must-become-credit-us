# Plan

## Who uses it at super.money
The growth or consumer credit manager who decides whether the next rupee goes to UPI cashback or to credit
(secured cards from an FD of Rs 100, checkout credit, personal loans). Also product analytics, whose credit North
Stars in the research are eligibility, approval, adoption and repayment.

## The one question
How many of every 1,000 monthly UPI users must become credit users for loan revenue to cover the Rs 341 crore
marketing bill, or to close the Rs 263.8 crore FY26 loss, at a given revenue per credit user?

## Data model
- `data/live/upi_app_volume.csv` (live, scraped): app, month, txn_mn, value_cr, kind, source, fetched_at.
  NPCI app figures for super.money, PhonePe, Google Pay, Paytm, Navi, CRED, WhatsApp and the UPI total,
  as reported by MediaNama and Inc42.
- `data/published_figures.csv` (published, from RESEARCH.md): metric, value, unit, source. FY26 revenue,
  loan-marketplace revenue, loss, marketing, about 20 million monthly users.
- `data/payers.csv` (synthetic, 20,000 payers, 1 per 1,000 real monthly users): payer_id, age_band,
  tenure_months, txns_month, avg_ticket, merchant_share, cashback_rs_month, eligible, approved, adopted,
  product, repaying. Calibrated: 20.2 payments per user per month (403.96M / 20M), Rs 525 value-weighted
  ticket (Rs 21,192 crore / 403.96M), 72% under 30, cashback Rs 2-7 on the first 5 payments then Rs 0.10.
  The adoption rate is calibrated so that at Rs 2,000 a year per credit user it reproduces FY26 loan revenue.
- `data/payer_cohorts.csv` (model output): payer_id, cohort, cohort_name.

## Analysis
- SQL (sql/queries.sql, 8 queries): app scorecard with share, average ticket, MoM and YoY (LAG, RANK);
  super.money monthly trend; FY26 unit economics; synthetic funnel per 1,000; funnel by product; funnel by cohort;
  break-even sensitivity grid over revenue per credit user (generate_series); cohort gap to break-even.
- Python: `generate_dataset.py` (synthetic data), `model/cohorts.py` (KMeans on log payments, log ticket and
  merchant share; k picked by silhouette from 2-6), `analysis.py` (Tableau extracts and the README chart).
- Formula: needed credit users per 1,000 = target rupees / revenue per credit user / 20M x 1,000.

## Prototype screen
Customer view: a super.money phone where a young payer pays Rs 525 and gets Rs 0.10 (today) or is offered a
secured card from a Rs 100 FD (fix), walking eligible, approved, adopted, repaying. Team view: the NPCI
challenger table, the break-even chart with a revenue-per-credit-user slider, target picker and cashback slider,
the cohort table, and "Check the numbers".

## Three test scenarios (differ from the main data)
1. Revenue per credit user Rs 500 (low fee): needed per 1,000 must exceed the 1,000-user ceiling check, i.e. the
   chart shows the target is out of reach of the approved pool.
2. Revenue per credit user Rs 5,000 (high fee): the current synthetic funnel already covers marketing.
3. A different seed for the synthetic payers: the calibration still lands within 1 per 1,000 of the FY26 target
   and the averages within 2% of 20.2 payments and Rs 525.

## Headline number
Credit users per 1,000 monthly UPI users needed to cover marketing at Rs 2,000 a year per credit user, against
what FY26 loan revenue implies today (computed by the SQL, filled in after running).
