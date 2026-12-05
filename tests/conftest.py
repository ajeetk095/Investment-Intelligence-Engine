"""Shared fixtures. `fake_market` replaces the network layer with deterministic synthetic prices
so UI tests run offline. It exists only in tests: the application itself never fabricates data."""
import zlib

import numpy as np
import pandas as pd
import pytest
import streamlit as st


@pytest.fixture
def fake_market(monkeypatch):
    from services import data_sources as ds

    def fake_fetch(tickers, start, end, retries=3, **kwargs):
        idx = pd.bdate_range(start, min(pd.Timestamp(end), pd.Timestamp.today().normalize()))
        cols = {}
        for t in tickers:
            rng = np.random.default_rng(zlib.crc32(t.encode()))
            cols[t] = 100 * np.cumprod(1 + rng.normal(0.0005, 0.015, len(idx)))
        return pd.DataFrame(cols, index=idx)

    monkeypatch.setattr(ds, "fetch_prices", fake_fetch)
    monkeypatch.setattr(ds, "live_risk_free_rate", lambda: (0.043, "2026-12-01"))
    st.cache_data.clear()
    yield
    st.cache_data.clear()
