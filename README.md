# super.money must grow credit users 1.38x to pay for marketing and 2.06x to break even

An independent project on **super.money**, built with public information by Aditya Gupta, B.Tech, NSUT.
It is not affiliated with or endorsed by super.money.

**Live prototype:** https://super-money-how-many-upi-users-must.vercel.app  ·  **Report:** [report/report.pdf](report/report.pdf)

> NPCI app volumes are live public data and the FY26 figures are published. The payer funnel, cohorts and cashback
> are **synthetic**, generated to match public totals. Funnel findings are illustrative, not the company's real numbers.

![Credit users needed per 1,000 monthly UPI users](report/chart.png)

## Problem

UPI brings super.money its users, but credit brings its money. In FY26 the loan marketplace earned Rs 247.8 crore of
Rs 292.4 crore operating revenue (84.7%), marketing cost Rs 341 crore and the net loss was Rs 263.8 crore
([productgrowth.in](https://productgrowth.in/insights/fintech/super-money-fy26-numbers-what-it-means-for-builders/),
[IncBusiness](https://incbusiness.in/news/supermoney-fy26-revenue-triples-to-rs-2924-crore)). In November 2026 it
processed 403.96 million UPI payments worth Rs 21,192 crore, 1.63% of UPI, down 3.5% on October and up 52.4% on a year
earlier ([Inc42](https://inc42.com/buzz/navi-gains-upi-market-share-in-november-google-pay-and-paytm-slip/),
[MediaNama](https://www.medianama.com/2026/12/223-phonepe-google-pay-upi-share-november-2026/)). Volume is growing; the
open question is how many of those payers must turn into credit users for the business to pay for itself.

## The customer

Two people. The **growth or consumer credit manager** decides whether the next rupee goes to UPI cashback, secured
cards from an FD of Rs 100, checkout credit or personal loans. Their published North Stars are eligibility, approval,
adoption, repayment, delinquency and collection efficiency
([LinkedIn PM Consumer Credit](https://www.linkedin.com/jobs/view/product-manager-at-super-money-4503359576)).

The **young payer** (72% of users are under 30, a company claim) feels the other end:

1. Pays a shop by UPI, Rs 525 on average.
2. Gets Rs 2-7 on the first 5 payments, then Rs 0.10.
3. Tries to withdraw and hits the Rs 20 minimum: at the low end, 99 more payments, about 4.9 months.
4. Is never moved toward the credit products that actually pay super.money.

> "For the first 5 payments, you get Rs 2-Rs 7, after which it drops to just Rs 0.10 per transaction. With a minimum
> withdrawal limit of Rs 20, reaching that amount at Rs 0.10 per payment will take forever!"
> ([Google Play review, 30 Nov 2026, via StoreTally](http://storetally.com/android/money.super.payments/reviews?stars=all&page=2))

> "Cashback amounts have decreased significantly, and direct bank withdrawals have been discontinued"
> ([Google Play review, 14 Dec 2026, via StoreTally](https://storetally.com/android/money.super.payments))

## Findings

1. **FY26 loan revenue implies 62 credit users per 1,000 monthly UPI users** at Rs 2,000 a year per credit user
   (my assumption). That is Rs 1,23,900 of loan revenue a year per 1,000 users.
2. **Covering marketing needs 85.3 per 1,000; breaking even needs 127.9.** Whatever a credit user earns, that is
   1.38x and 2.06x today's credit users, because target and today both scale with one over revenue per user.
3. **The approved pool can cover marketing but not break-even.** In the synthetic funnel (320 eligible, 147 approved,
   62 adopted, 55 repaying per 1,000), 84.7 per 1,000 are approved but not using credit. 28% of them starting closes the
   23.3 marketing gap; break-even (66.0) would need 78%, so it also needs more payers approved.
4. **Frequent shoppers and transfer payers each hold enough approved non-users (23.8 and 23.6 per 1,000) to close the
   marketing gap.** Small-ticket shoppers convert least (42 per 1,000) and cost the most cashback per credit user
   (Rs 936 a year).
5. **super.money's average ticket is Rs 525, against Rs 1,339 on PhonePe and Rs 1,322 on Google Pay**: many small
   payments, the behaviour Rs 0.10 cashback rewards most slowly.

## Recommendations

1. **Make credit users per 1,000 monthly UPI users the growth North Star, with the marketing line next to it.** Owner:
   growth and product analytics. Swap my Rs 2,000 for the real revenue per credit user; the line moves, the 1.38x does
   not. Report it monthly beside the NPCI volume.
2. **Offer an FD-backed secured card to approved non-users in place of Rs 0.10 cashback, starting with frequent
   shoppers.** Owner: consumer credit PM with growth. In this model, 28% of approved non-users starting covers marketing.
3. **A/B test it first:** approved non-users in the frequent-shopper cohort, control keeps cashback, variant sees the
   card offer after a payment, eight weeks. Ship if credit users per 1,000 rise significantly (95%) while on-time
   repayment holds and payments a month fall less than 5%.

## Product thinking

- **Why this first:** about 85% of revenue is loans and marketing is above total revenue, so payer-to-credit
  conversion is the binding number, not transaction growth.
- **Success metric:** credit users per 1,000 monthly UPI users. **Guardrail:** on-time repayment rate (89.4% in the
  synthetic funnel), so growth does not come from worse borrowers.
- **Smallest version worth shipping:** this one screen, a monthly number against a marketing line, before any model.
- **Trade-off:** user-level funnel, cashback and repayment data are not public, so I calibrated a synthetic funnel to
  the public totals and show revenue per credit user as a slider, never as super.money's real conversion.
- **Next to test:** whether the card offer pulls payers away from UPI frequency, the engagement the funnel is built on.

## Business questions

- How many of every 1,000 monthly UPI users must become credit users to cover FY26 marketing, or the FY26 loss?
- How does that change with revenue per credit user?
- Where in the eligible, approved, adopted, repaying funnel can the extra credit users come from?
- Which payer cohorts hold the approved non-users, and what does cashback cost per credit user in each?
- How do super.money's volume, share and ticket compare with the challenger set?

## SQL queries

| Query | Purpose | Rows |
|---|---|---|
| `app_scorecard` | Latest-month rank, share of UPI, average ticket, MoM and YoY per app (RANK, self-joins) | 7 |
| `app_monthly` | Every app-month with change since the previous figure (LAG) | 20 |
| `fy26_economics` | FY26 ratios: loan share, marketing per rupee, loan revenue per 1,000 users, growth needed (FILTER) | 1 |
| `funnel` | Synthetic funnel per 1,000 with step conversion (FIRST_VALUE, LAG) | 5 |
| `funnel_by_product` | Adopters and repayment by product | 3 |
| `cohort_funnel` | Funnel and cashback per k-means cohort (window share) | 4 |
| `breakeven_grid` | Needed and implied credit users per 1,000 for Rs 500-5,000 (generate_series) | 19 |
| `cohort_gap` | Each cohort's approved non-users against the gap (RANK) | 4 |
| `cashback_economics` | Synthetic cashback cost, per credit user, against marketing | 1 |

## Walkthrough

1. Customer view, "With the scorecard": tap **Pay Rs 525**, then **Open card with Rs 100 FD**, then **Pay first bill**.
   The timeline beside the phone walks eligible, approved, adopted, repaying with the synthetic count per 1,000.
2. Tap **Today's app**, **Pay Rs 525**, **Withdraw cashback**: the Rs 20 minimum is 99 payments away.
3. Flip the switch to the **super.money team view**. Drag **Revenue per credit user**: needed and implied move, the
   growth needed stays 1.38x. Change **Target** to break even: 2.06x, and the verdict says adoption alone is not enough.
   Drag **Cashback per payer** to see cashback as a share of each credit user's revenue.
4. The cohort table recomputes each cohort's share of the gap; the NPCI table ranks the apps.
5. **Check the numbers** links every figure to its SQL lines and CSV.

## Tested with

From PLAN.md, all in `tests/test_metrics.py`:

1. **Rs 500 per credit user:** 341 needed per 1,000 against 146.6 approved, so the target is out of reach of the
   approved pool. Passes.
2. **Rs 5,000 per credit user:** 34.1 needed against 62.0 today, so FY26 loan revenue already covers marketing. Passes.
3. **A different seed (7):** credit users stay within 1 per 1,000 of 61.95, payments within 2% of 20.2, ticket within
   2% of Rs 525. Passes.

## How I used AI

Claude (Opus) wrote first drafts of the scraper, the generator, the SQL, the clustering script, the page and this
README. I checked the scraped rows against the figures quoted in RESEARCH.md (403.96 million, Rs 21,192 crore, 418.74
million in October, +52.4% year on year) and recomputed the headline by hand (Rs 341 crore / Rs 2,000 / 20 million x
1,000 = 85.25). One correction: the first cohort names came from comparing cluster medians with the overall median,
which gave two cohorts the same name ("Occasional large-ticket"); I changed it to name each cohort by its most
distinctive centroid feature. I also did not repeat the research's "Rs 1.91 per rupee earned": revenue plus loss over
revenue gives 1.90, so I quote marketing per rupee (1.17), which the figures support directly.

## Decisions

- **Rs 2,000 a year per credit user as the default.** No public figure exists; it is shown as a Rs 500-5,000 slider,
  and the headline multiples do not depend on it.
- **"Credit user" means adopted** (took a card, checkout credit or loan). Repaying is the guardrail, not the target.
- **Break-even holds all FY26 costs flat** and asks loan revenue to rise by the loss.
- **About 20 million monthly users** (Sep 2026) is the base for every per-1,000 figure.
- **Calibrated adoption to FY26 loan revenue at Rs 2,000.** When the slider moves, the funnel keeps its shape and is
  scaled to what FY26 implies at that revenue.
- **Challenger set = apps in the scraped articles.** BHIM, FamApp and Amazon Pay only appear as shares in the research
  without a matching UPI base, so they are left out.
- **k from 3 to 6 by silhouette** (k = 4 won, 0.235). Two cohorts are too coarse to target.
- **No logo file was provided,** so the phone bar shows the name "super.money". The research gives no brand colours or
  font, so the page uses the design master's Figtree and an indigo accent.

## Limitations

- The funnel, cohorts and cashback are synthetic. Only the FY26 totals and NPCI volumes are real.
- Revenue per credit user is an assumption; the absolute per-1,000 numbers move with it.
- FY26 (Apr 2025 to Mar 2026) revenue is divided by Sep 2026 monthly users, when volume was higher, so FY26 per-user
  figures are understated.
- Break-even ignores the extra cost of serving more credit users, so the real point is higher.
- The k-means silhouette is 0.235: the cohorts are loose and are a hypothesis to test, not segments to trust.

## Reproduce

Needs a Postgres connection string in `.env` as `DATABASE_URL` (a free Neon database works).

```bash
pip install -r requirements.txt
python scraper/scrape.py        # optional: re-fetch data/live/upi_app_volume.csv
python generate_dataset.py      # writes data/*.csv (fixed seed) and runs model/cohorts.py
python helpers.py               # loads the CSVs into Postgres and runs every query in sql/queries.sql
python analysis.py              # Tableau extracts in tableau/ and report/chart.png
python -m pytest -q
```
