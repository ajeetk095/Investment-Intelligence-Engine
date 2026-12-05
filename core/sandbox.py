"""What-if sandbox: bootstrap paths after a hypothetical initial shock (no UI code)."""
from __future__ import annotations

import numpy as np


def whatif_paths(sample: np.ndarray, shock_pct: float, horizon: int, n_paths: int = 800, seed: int | None = None) -> dict:
    """Resample historical daily returns and compound them after an initial shock.

    Returns percentile bands (p10/median/p90) of the value of 100 units and the share of
    paths finishing below the start. Raises ValueError with fewer than 30 observations.
    """
    sample = np.asarray(sample, dtype=float)
    if len(sample) < 30:
        raise ValueError("At least 30 observations are needed.")
    seed = int(seed) if seed is not None else int(np.random.SeedSequence().entropy % 2**31)
    rng = np.random.default_rng(seed)
    draws = rng.choice(sample, size=(n_paths, int(horizon)), replace=True)
    paths = 100 * (1 + shock_pct / 100) * np.cumprod(1 + np.clip(draws, -0.95, 5.0), axis=1)
    return {
        "days": np.arange(1, int(horizon) + 1),
        "p10": np.percentile(paths, 10, axis=0),
        "median": np.percentile(paths, 50, axis=0),
        "p90": np.percentile(paths, 90, axis=0),
        "below_start": float((paths[:, -1] < 100).mean()),
        "n_paths": n_paths,
        "seed": seed,
    }
