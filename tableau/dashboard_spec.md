# Tableau dashboard spec: UPI-to-credit scorecard

Aditya publishes this on Tableau Public from the extracts in `tableau/` (written by `analysis.py`).

- **Data sources (no joins needed, each extract is one sheet):**
  - `app_scorecard.csv`: one row per app, latest NPCI month (live).
  - `app_monthly.csv`: one row per app and month (live).
  - `breakeven_grid.csv`: one row per revenue-per-credit-user assumption, Rs 500 to 5,000.
  - `funnel.csv`, `cohort_funnel.csv`, `cohort_gap.csv`: the synthetic funnel and cohorts.
- **Sheets:**
  1. *Credit users needed* (line): columns `rev_per_credit_user_rs`, rows Measure Values of
     `needed_break_even`, `needed_cover_marketing`, `fy26_implied`; colour by Measure Names (implied as dashed grey).
     Parameter "Revenue per credit user" (500-5,000, step 250, default 2,000) drives a reference line.
  2. *Headline KPI* (text): `needed_cover_marketing` and `fy26_implied` where `rev_per_credit_user_rs` = parameter.
  3. *Funnel* (horizontal bar): rows `stage` sorted by `step`, columns `per_1000`, label `step_conversion_pct`.
  4. *Cohorts* (table with bars): rows `cohort_name`; columns `share_pct`, `txns_month`, `avg_ticket_rs`,
     `adopted_per_1000`; join `cohort_gap.csv` on `cohort` for `approved_not_adopted_per_1000`.
  5. *UPI apps* (bar): rows `app` sorted by `rank`, columns `share_pct`; highlight super.money in the accent colour;
     tooltip `txn_mn`, `avg_ticket_rs`, `mom_pct`, `yoy_pct`.
  6. *super.money trend* (line): `app_monthly.csv`, filter app = super.money, columns `month`, rows `txn_mn`.
- **Dashboard layout (1200 x 800):** top row the headline KPI ("85 needed vs 62 today per 1,000, at Rs 2,000")
  and the parameter control; middle the *Credit users needed* line (left, 2/3) and the *Funnel* (right, 1/3);
  bottom *Cohorts* (left) and *UPI apps* (right). Caption: "Funnel and cohorts are synthetic; targets are FY26
  filing figures; app volumes are NPCI via MediaNama and Inc42."
- **Click steps:**
  1. Connect > Text file > each CSV in `tableau/`.
  2. Create the parameter "Revenue per credit user" (integer, range 500-5,000, step 250, current 2,000).
  3. Calculated field `Selected` = `[rev_per_credit_user_rs] = [Revenue per credit user]`; use it as a filter on
     the KPI sheet and as a reference line on the line chart.
  4. Build sheets 1-6 as above; set the accent colour #4433cc for super.money and the break-even line.
  5. New dashboard, fixed size 1200 x 800, drop sheets in the layout above, show the parameter control.
  6. Publish to Tableau Public and paste the link below.
- **Published link:** not yet published. Until then the README shows `report/chart.png`.
