"""Runs the named queries on Neon and writes the Tableau extracts (tableau/*.csv) and the chart used in the README
and the report (report/chart.png). Run after helpers.py has loaded the data: .venv/bin/python analysis.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from helpers import engine, run  # noqa: E402

ROOT = Path(__file__).parent
EXTRACTS = ["app_scorecard", "app_monthly", "funnel", "cohort_funnel", "breakeven_grid", "cohort_gap"]


def main() -> None:
    eng = engine()
    views = {n: run(n, eng) for n in EXTRACTS}
    for n, df in views.items():
        df.to_csv(ROOT / "tableau" / f"{n}.csv", index=False)
    g = views["breakeven_grid"]
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    for col, label, colour, style in [("needed_break_even", "Needed to break even", "#4433cc", "-"),
                                      ("needed_cover_marketing", "Needed to cover marketing", "#0a8f8a", "-"),
                                      ("fy26_implied", "What FY26 loan revenue implies", "#6b7785", "--")]:
        ax.plot(g.rev_per_credit_user_rs, g[col], style, color=colour, lw=2, label=label)
    d = g.set_index("rev_per_credit_user_rs").loc[2000]
    ax.axvline(2000, color="#ccd3db", lw=1, zorder=0)
    for v in (d.needed_break_even, d.needed_cover_marketing, d.fy26_implied):
        ax.annotate(f"{v:.0f}", (2000, v), xytext=(6, 4), textcoords="offset points", fontsize=9, color="#0a1317")
    ax.set_ylim(0, 300)
    ax.set_xlabel("Revenue per credit user, Rs a year (assumption)")
    ax.set_ylabel("Credit users per 1,000 monthly UPI users")
    ax.grid(axis="y", color="#e1e6eb", lw=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=9)
    ax.set_title("Credit users needed per 1,000 monthly UPI users, FY26 costs", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(ROOT / "report" / "chart.png")
    print("wrote tableau extracts and report/chart.png")


if __name__ == "__main__":
    main()
