"""Cached market-data loaders shared by every page (one cache, one TTL)."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from services import data_sources as ds

PRICE_TTL = 900  # seconds: Yahoo daily data is end-of-day/delayed, so polling faster only wastes API calls


@st.cache_data(ttl=PRICE_TTL, show_spinner="Fetching latest available data…")
def load_prices(tickers: tuple, start: str, end: str) -> pd.DataFrame:
    return ds.fetch_prices(list(tickers), start, end)


def load_returns(tickers: tuple, start: str, end: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    prices = load_prices(tuple(tickers), start, end)
    return prices, ds.compute_returns(prices)


@st.cache_data(ttl=3600, show_spinner=False)
def live_rf() -> tuple[float | None, str | None]:
    """Latest FRED 10y yield as a decimal and its date, or (None, None)."""
    return ds.live_risk_free_rate()
