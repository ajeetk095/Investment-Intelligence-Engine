"""Data-layer regressions: partial Yahoo failures must never zero out the dataset or hide what was dropped."""
from unittest import mock

import numpy as np
import pandas as pd
import pytest

from services import data_sources as ds

IDX = pd.bdate_range("2023-01-02", periods=300)


def _raw(cols_nan=(), last_nan=(), short=()):
    df = pd.DataFrame({t: 100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0004, 0.01, 300)) for i, t in enumerate("ABC")}, index=IDX)
    for c in cols_nan:
        df[c] = np.nan
    for c in last_nan:
        df.loc[df.index[-1], c] = np.nan
    for c in short:
        df.loc[df.index[:150], c] = np.nan
    return pd.concat({"Close": df}, axis=1)


def _fetch(raw, **kw):
    with mock.patch("yfinance.download", return_value=raw), mock.patch("time.sleep"):
        return ds.fetch_prices(["A", "B", "C"], "2023-01-01", "2026-12-05", retries=2, **kw)


def test_failed_ticker_is_named_not_silently_zeroing_returns():
    with pytest.raises(ds.DataError, match="no usable data for: C"):
        _fetch(_raw(cols_nan=["C"]))


def test_allow_missing_drops_and_reports():
    p = _fetch(_raw(cols_nan=["C"]), allow_missing=True)
    assert list(p.columns) == ["A", "B"] and p.attrs["missing"] == ["C"]
    assert len(ds.compute_returns(p)) > 250


def test_short_history_ticker_is_dropped_when_allowed():
    assert _fetch(_raw(short=["C"]), allow_missing=True).attrs["missing"] == ["C"]


def test_partial_last_bar_keeps_newest_day():
    p = _fetch(_raw(last_nan=["B"]))
    assert ds.compute_returns(p).index.max() == p.index.max()


def test_fetch_time_survives_the_cache(fake_market):
    from services import market

    first = market.load_prices(("AAPL", "NVDA"), "2024-01-01", "2024-12-31")
    again = market.load_prices(("AAPL", "NVDA"), "2024-01-01", "2024-12-31")
    assert first.attrs["fetched_at"] == again.attrs["fetched_at"] and market.fetched_at(again)
