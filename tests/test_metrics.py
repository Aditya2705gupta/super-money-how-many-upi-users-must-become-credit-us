"""Key metrics and the three test scenarios in PLAN.md."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from generate_dataset import MAU, TICKET, TXN_PER_USER, payers  # noqa: E402

FY26_PER_1000 = 247.8e7 / 2000 / MAU * 1000  # 61.95


@pytest.mark.parametrize("seed", [42, 7])
def test_calibration_holds_for_any_seed(seed):  # scenario 3 uses seed 7
    p = payers(seed)
    assert abs(1000 * p["adopted"].mean() - FY26_PER_1000) < 1
    assert abs(p["txns_month"].mean() / TXN_PER_USER - 1) < 0.02
    assert abs((p["txns_month"] * p["avg_ticket"]).sum() / p["txns_month"].sum() / TICKET - 1) < 0.02
    assert abs((p["age_band"] == "under_30").mean() - 0.72) < 0.02
    # the funnel only narrows
    assert np.all(p["approved"] <= p["eligible"]) and np.all(p["adopted"] <= p["approved"]) and np.all(p["repaying"] <= p["adopted"])


@pytest.fixture(scope="module")
def grid():
    from helpers import load, run
    load()
    return run("breakeven_grid").set_index("rev_per_credit_user_rs")


def test_low_fee_is_out_of_reach(grid):  # scenario 1: Rs 500 a year per credit user
    r = grid.loc[500]
    assert r.needed_cover_marketing > r.synthetic_approved


def test_high_fee_already_covers_marketing(grid):  # scenario 2: Rs 5,000 a year per credit user
    r = grid.loc[5000]
    assert r.needed_cover_marketing < r.synthetic_now


def test_default_matches_fy26(grid):
    r = grid.loc[2000]
    assert abs(r.synthetic_now - r.fy26_implied) < 1
    assert round(r.needed_cover_marketing / r.fy26_implied, 2) == round(341 / 247.8, 2)
