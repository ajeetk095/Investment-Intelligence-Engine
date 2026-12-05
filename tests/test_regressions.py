"""Regression tests for defects fixed in the 2.0 refactor."""
import numpy as np
import pandas as pd

from core.kelly import kelly_paths, kelly_weights
from core.risk import max_drawdown, max_drawdown_from_returns
from core.sandbox import whatif_paths
from core.simulation import period_return


def test_drawdown_from_daily_returns_compounds_first():
    r = pd.Series([0.1, -0.2, 0.05, -0.1, 0.02])
    # wealth: 1.1, 0.88, 0.924, 0.8316, 0.8482 -> trough/peak = 0.8316/1.1 - 1
    assert np.isclose(max_drawdown_from_returns(r), 0.8316 / 1.1 - 1)
    assert not np.isclose(max_drawdown(r), max_drawdown_from_returns(r)), "daily returns must not be fed to max_drawdown directly"


def test_equal_weight_period_return_matches_manual_compounding():
    rng = np.random.default_rng(0)
    test = pd.DataFrame(rng.normal(0.0006, 0.012, (252, 5)))
    manual = float(np.prod(1 + test.mean(axis=1)) - 1)
    assert np.isclose(period_return(test, np.repeat(0.2, 5)), manual)


def test_one_over_n_is_not_understated():
    """Old code gave ~k/252 of the right 1/N return; for positive drift the right answer is clearly above 0.5%."""
    test = pd.DataFrame(np.full((252, 5), 0.001))
    assert period_return(test, np.repeat(0.2, 5)) > 0.25


def test_kelly_paths_deterministic_and_shaped():
    rng = np.random.default_rng(1)
    R = pd.DataFrame(rng.normal(0.0005, 0.012, (500, 3)), columns=list("ABC"))
    a = kelly_paths(R, 0.04, 0.5, n_paths=8, seed=5)
    b = kelly_paths(R, 0.04, 0.5, n_paths=8, seed=5)
    assert a.equals(b) and list(a.columns) == ["terminal_return", "max_drawdown"] and (a["max_drawdown"] <= 0).all()
    assert np.isfinite(kelly_weights(R, 0.04, 1.0)).all()


def test_sandbox_shock_and_validation():
    sample = np.random.default_rng(2).normal(0.0004, 0.01, 252)
    res = whatif_paths(sample, shock_pct=-20, horizon=30)
    assert res["days"][-1] == 30 and res["p10"][0] < 90 < res["p90"][0] + 15
    assert 0 <= res["below_start"] <= 1
    try:
        whatif_paths(sample[:10], 0, 10)
    except ValueError:
        pass
    else:
        raise AssertionError("short samples must be rejected")
