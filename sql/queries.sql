-- Every query starts with "-- name: <query_name>". helpers.py runs them by name.
-- Postgres (Neon). helpers.py sets the search_path to this project's schema, so use bare table names.
-- Tables: upi_app_volume (live, NPCI via MediaNama/Inc42), published_figures (FY26 filing, RESEARCH.md),
-- payers and payer_cohorts (synthetic, 1 payer = 1,000 monthly users).

-- name: app_scorecard
-- NPCI app volume in the latest month: share of UPI, average ticket, month-on-month and year-on-year growth.
WITH m AS (
  SELECT app, to_date(month, 'YYYY-MM') AS mon, txn_mn, value_cr FROM upi_app_volume
), latest AS (
  SELECT max(mon) AS mon FROM m
), upi AS (
  SELECT m.txn_mn FROM m JOIN latest USING (mon) WHERE app = 'UPI total'
)
SELECT RANK() OVER (ORDER BY cur.txn_mn DESC) AS rank,
       cur.app,
       cur.txn_mn,
       cur.value_cr,
       ROUND((100 * cur.txn_mn / upi.txn_mn)::numeric, 2) AS share_pct,
       ROUND((cur.value_cr * 1e7 / (cur.txn_mn * 1e6))::numeric, 0) AS avg_ticket_rs,
       ROUND((100 * (cur.txn_mn / prev.txn_mn - 1))::numeric, 1) AS mom_pct,
       ROUND((100 * (cur.txn_mn / ly.txn_mn - 1))::numeric, 1) AS yoy_pct
FROM m cur
JOIN latest ON cur.mon = latest.mon
CROSS JOIN upi
LEFT JOIN m prev ON prev.app = cur.app AND prev.mon = cur.mon - INTERVAL '1 month'
LEFT JOIN m ly ON ly.app = cur.app AND ly.mon = cur.mon - INTERVAL '12 months'
WHERE cur.app <> 'UPI total'
ORDER BY rank;

-- name: app_monthly
-- Every app-month in the live data with growth since the previous figure we have (LAG).
SELECT app, month, txn_mn, value_cr,
       LAG(month) OVER w AS prev_month,
       ROUND((100 * (txn_mn / LAG(txn_mn) OVER w - 1))::numeric, 1) AS change_pct
FROM upi_app_volume
WHERE app <> 'UPI total'
WINDOW w AS (PARTITION BY app ORDER BY month)
ORDER BY app, month;

-- name: fy26_economics
-- FY26 published figures and the ratios that frame the question.
WITH f AS (
  SELECT max(value) FILTER (WHERE metric = 'fy26_revenue') AS revenue_cr,
         max(value) FILTER (WHERE metric = 'fy25_revenue') AS fy25_revenue_cr,
         max(value) FILTER (WHERE metric = 'fy26_loan_revenue') AS loan_revenue_cr,
         max(value) FILTER (WHERE metric = 'fy26_net_loss') AS loss_cr,
         max(value) FILTER (WHERE metric = 'fy26_marketing') AS marketing_cr,
         max(value) FILTER (WHERE metric = 'monthly_users') AS monthly_users_mn
  FROM published_figures
)
SELECT revenue_cr, loan_revenue_cr, loss_cr, marketing_cr, monthly_users_mn,
       ROUND((revenue_cr / fy25_revenue_cr)::numeric, 2) AS revenue_growth_x,
       ROUND((100 * loan_revenue_cr / revenue_cr)::numeric, 1) AS loan_share_pct,
       ROUND(((revenue_cr + loss_cr) / revenue_cr)::numeric, 2) AS cost_per_revenue_rupee,
       ROUND((marketing_cr / revenue_cr)::numeric, 2) AS marketing_per_revenue_rupee,
       ROUND((loan_revenue_cr * 1e7 / (monthly_users_mn * 1e6) * 1000)::numeric, 0) AS loan_revenue_per_1000_users_rs,
       ROUND((marketing_cr / loan_revenue_cr)::numeric, 2) AS credit_multiple_to_cover_marketing,
       ROUND(((loan_revenue_cr + loss_cr) / loan_revenue_cr)::numeric, 2) AS credit_multiple_to_break_even
FROM f;

-- name: funnel
-- Synthetic funnel per 1,000 monthly UPI payers, with the step conversion from the stage before (LAG).
WITH s AS (
  SELECT 1 AS step, 'Monthly UPI payer' AS stage, COUNT(*) AS n FROM payers
  UNION ALL SELECT 2, 'Eligible for credit', SUM(eligible) FROM payers
  UNION ALL SELECT 3, 'Approved', SUM(approved) FROM payers
  UNION ALL SELECT 4, 'Adopted (credit user)', SUM(adopted) FROM payers
  UNION ALL SELECT 5, 'Repaying on time', SUM(repaying) FROM payers
)
SELECT step, stage,
       ROUND((1000.0 * n / FIRST_VALUE(n) OVER (ORDER BY step))::numeric, 1) AS per_1000,
       ROUND((100.0 * n / LAG(n) OVER (ORDER BY step))::numeric, 1) AS step_conversion_pct
FROM s
ORDER BY step;

-- name: funnel_by_product
-- Which credit product the synthetic adopters took, and how many repay on time.
SELECT product,
       COUNT(*) AS adopters,
       ROUND((1000.0 * COUNT(*) / (SELECT COUNT(*) FROM payers))::numeric, 1) AS per_1000_payers,
       ROUND((100.0 * AVG(repaying))::numeric, 1) AS repaying_pct
FROM payers
WHERE adopted = 1
GROUP BY product
ORDER BY adopters DESC;

-- name: cohort_funnel
-- The funnel and cashback cost for each KMeans cohort (model/cohorts.py).
SELECT c.cohort, c.cohort_name,
       COUNT(*) AS payers,
       ROUND((100.0 * COUNT(*) / SUM(COUNT(*)) OVER ())::numeric, 1) AS share_pct,
       ROUND(AVG(p.txns_month)::numeric, 1) AS txns_month,
       ROUND((SUM(p.txns_month * p.avg_ticket) / SUM(p.txns_month))::numeric, 0) AS avg_ticket_rs,
       ROUND((100 * AVG(p.merchant_share))::numeric, 0) AS merchant_pct,
       ROUND(AVG(p.cashback_rs_month)::numeric, 2) AS cashback_rs_month,
       ROUND((1000.0 * AVG(p.eligible))::numeric, 1) AS eligible_per_1000,
       ROUND((1000.0 * AVG(p.approved))::numeric, 1) AS approved_per_1000,
       ROUND((1000.0 * AVG(p.adopted))::numeric, 1) AS adopted_per_1000,
       ROUND((1000.0 * AVG(p.repaying))::numeric, 1) AS repaying_per_1000,
       ROUND((12 * SUM(p.cashback_rs_month) / NULLIF(SUM(p.adopted), 0))::numeric, 0) AS cashback_rs_per_credit_user_year
FROM payers p
JOIN payer_cohorts c USING (payer_id)
GROUP BY c.cohort, c.cohort_name
ORDER BY c.cohort;

-- name: breakeven_grid
-- Credit users per 1,000 monthly users needed at each revenue-per-credit-user assumption (Rs a year):
-- to cover FY26 marketing, and to close the FY26 loss with costs held flat. "fy26_implied" is what FY26 loan
-- revenue already implies; "synthetic_now" is the synthetic funnel (calibrated to fy26_implied at Rs 2,000).
WITH f AS (
  SELECT max(value) FILTER (WHERE metric = 'fy26_loan_revenue') * 1e7 AS loan_rs,
         max(value) FILTER (WHERE metric = 'fy26_net_loss') * 1e7 AS loss_rs,
         max(value) FILTER (WHERE metric = 'fy26_marketing') * 1e7 AS marketing_rs,
         max(value) FILTER (WHERE metric = 'monthly_users') * 1e6 AS mau
  FROM published_figures
), now AS (
  SELECT 1000.0 * AVG(adopted) AS per_1000, 1000.0 * AVG(approved) AS approved_per_1000 FROM payers
)
SELECT r AS rev_per_credit_user_rs,
       ROUND((f.marketing_rs / r / f.mau * 1000)::numeric, 1) AS needed_cover_marketing,
       ROUND(((f.loan_rs + f.loss_rs) / r / f.mau * 1000)::numeric, 1) AS needed_break_even,
       ROUND((f.loan_rs / r / f.mau * 1000)::numeric, 1) AS fy26_implied,
       ROUND(now.per_1000::numeric, 1) AS synthetic_now,
       ROUND(now.approved_per_1000::numeric, 1) AS synthetic_approved
FROM generate_series(500, 5000, 250) AS r, f, now
ORDER BY r;

-- name: cohort_gap
-- At the default Rs 2,000 a year per credit user: the extra credit users per 1,000 needed for each target, and
-- how much of that gap each cohort's approved-but-not-adopted payers could close if every one of them adopted.
WITH f AS (
  SELECT max(value) FILTER (WHERE metric = 'fy26_loan_revenue') * 1e7 AS loan_rs,
         max(value) FILTER (WHERE metric = 'fy26_net_loss') * 1e7 AS loss_rs,
         max(value) FILTER (WHERE metric = 'fy26_marketing') * 1e7 AS marketing_rs,
         max(value) FILTER (WHERE metric = 'monthly_users') * 1e6 AS mau
  FROM published_figures
), gap AS (
  SELECT f.marketing_rs / 2000 / f.mau * 1000 - 1000.0 * AVG(p.adopted) AS gap_marketing,
         (f.loan_rs + f.loss_rs) / 2000 / f.mau * 1000 - 1000.0 * AVG(p.adopted) AS gap_break_even
  FROM payers p, f
  GROUP BY f.marketing_rs, f.loan_rs, f.loss_rs, f.mau
), pool AS (
  SELECT c.cohort, c.cohort_name,
         1000.0 * SUM(p.approved - p.adopted) / (SELECT COUNT(*) FROM payers) AS open_pool_per_1000
  FROM payers p JOIN payer_cohorts c USING (payer_id)
  GROUP BY c.cohort, c.cohort_name
)
SELECT cohort, cohort_name,
       ROUND(open_pool_per_1000::numeric, 1) AS approved_not_adopted_per_1000,
       ROUND(gap_marketing::numeric, 1) AS gap_cover_marketing,
       ROUND(gap_break_even::numeric, 1) AS gap_break_even,
       ROUND(LEAST(100, 100 * open_pool_per_1000 / gap_marketing)::numeric, 0) AS max_pct_of_marketing_gap,
       ROUND(LEAST(100, 100 * open_pool_per_1000 / gap_break_even)::numeric, 0) AS max_pct_of_break_even_gap,
       RANK() OVER (ORDER BY open_pool_per_1000 DESC) AS pool_rank
FROM pool, gap
ORDER BY cohort;

-- name: cashback_economics
-- Synthetic cashback cost against the published marketing bill, per activated credit user.
WITH f AS (
  SELECT max(value) FILTER (WHERE metric = 'fy26_marketing') * 1e7 AS marketing_rs,
         max(value) FILTER (WHERE metric = 'monthly_users') * 1e6 AS mau
  FROM published_figures
), p AS (
  SELECT COUNT(*) AS n, SUM(cashback_rs_month) AS cashback_month, SUM(adopted) AS adopted, AVG(cashback_rs_month) AS per_payer
  FROM payers
)
SELECT ROUND(p.per_payer::numeric, 2) AS cashback_rs_per_payer_month,
       ROUND((p.cashback_month * 12 * f.mau / p.n / 1e7)::numeric, 1) AS cashback_cr_year,
       ROUND((100 * p.cashback_month * 12 * f.mau / p.n / f.marketing_rs)::numeric, 1) AS cashback_pct_of_marketing,
       ROUND((1000.0 * p.adopted / p.n)::numeric, 1) AS credit_users_per_1000,
       ROUND((f.marketing_rs / (p.adopted * f.mau / p.n))::numeric, 0) AS marketing_rs_per_credit_user,
       ROUND((p.cashback_month * 12 / p.adopted)::numeric, 0) AS cashback_rs_per_credit_user
FROM p, f;
