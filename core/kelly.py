"""GWP2 Part 4 (Step 8): Kelly criterion via the GENERAL multivariate formula
w* = f * Sigma^{-1} (mu - rf). Correlations ARE captured (no gambling formula).
Includes a discrete-rebalancing path simulation to compare growth/drawdowns honestly."""
from __future__ import annotations

import numpy as np
import pandas as pd

from config.settings import TRADING_DAYS


def kelly_weights(returns: pd.DataFrame, rf: float, fraction: float = 1.0) -> pd.Series:
    """Full/half/double Kelly from the general continuous formula."""
    mu = returns.mean().values * TRADING_DAYS
    cov = returns.cov().values * TRADING_DAYS
    try:
        raw = np.linalg.solve(cov, mu - rf)
    except np.linalg.LinAlgError:
        raw = np.linalg.pinv(cov) @ (mu - rf)
    return pd.Series(fraction * raw, index=returns.columns, name=f"kelly_f{fraction}")


KELLY_FRACTIONS = {"Half Kelly (f=0.5)": 0.5, "Full Kelly (f=1.0)": 1.0, "Double Kelly (f=2.0)": 2.0}


def kelly_paths(returns: pd.DataFrame, rf: float, fraction: float,
                horizon_days: int = 252, n_paths: int = 500, seed: int = 42,
                rebalance_every: int = 63, block: int = 21) -> pd.DataFrame:
    """Block-bootstrap market paths; the portfolio is rebalanced to Kelly weights every
    `rebalance_every` days using only data available at that time (history before the
    path start plus the path days already realised).

    Cash and borrowing earn 0% (as in the original study). Returns per-path terminal
    return and max drawdown. Vectorised: weights are re-estimated only on rebalance days.
    """
    rng = np.random.default_rng(seed + int(fraction * 10))
    R = returns.values
    n = R.shape[0]
    cols = returns.columns
    n_blocks = int(np.ceil(horizon_days / block))
    finals, mdds = np.empty(n_paths), np.empty(n_paths)
    for p in range(n_paths):
        starts = rng.integers(0, n - block, size=n_blocks)
        path_idx = np.concatenate([np.arange(i, i + block) for i in starts])[:horizon_days]
        base = R[: max(path_idx[0], 60)]
        path_r = R[path_idx]                                   # (horizon, assets)
        port = np.empty(len(path_idx))
        w = None
        for day in range(len(path_idx)):
            if day % rebalance_every == 0:
                hist = pd.DataFrame(np.vstack([base, path_r[:day]]), columns=cols)
                w = kelly_weights(hist, rf, fraction).values
            port[day] = path_r[day] @ w
        wealth = np.cumprod(1.0 + port)
        peak = np.maximum.accumulate(np.concatenate([[1.0], wealth]))[1:]
        finals[p] = wealth[-1] - 1.0
        mdds[p] = min(0.0, float((wealth / peak - 1.0).min()))
    return pd.DataFrame({"terminal_return": finals, "max_drawdown": mdds})


def compare_strategies(returns: pd.DataFrame, rf: float = 0.04, n_paths: int = 300, seed: int = 42,
                       horizon_days: int = 252, fractions: dict[str, float] | None = None,
                       progress_cb=None) -> dict:
    """Weights and simulated path statistics for each Kelly fraction."""
    fractions = fractions or {"Full Kelly (f=1.0)": 1.0, "Half Kelly (f=0.5)": 0.5, "Double Kelly (f=2.0)": 2.0}
    out = {"weights": {}, "paths": {}}
    for i, (label, frac) in enumerate(fractions.items()):
        out["weights"][label] = kelly_weights(returns, rf, frac)
        out["paths"][label] = kelly_paths(returns, rf, frac, horizon_days=horizon_days, n_paths=n_paths, seed=seed)
        if progress_cb:
            progress_cb(i + 1, len(fractions))
    return out
