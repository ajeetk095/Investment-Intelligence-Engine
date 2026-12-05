"""Cached market-data loaders shared by every page (one cache, one TTL)."""
from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from services import data_sources as ds

PRICE_TTL = 900  # seconds: Yahoo daily data is end-of-day/delayed, so polling faster only wastes API calls


@st.cache_data(ttl=PRICE_TTL, show_spinner="Fetching latest available data…")
def _load_prices(tickers: tuple, start: str, end: str, allow_missing: bool) -> pd.DataFrame:
    prices = ds.fetch_prices(list(tickers), start, end, allow_missing=allow_missing)
    prices.attrs["fetched_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return prices


def load_prices(tickers: tuple, start: str, end: str, *, allow_missing: bool = False) -> pd.DataFrame:
    """Prices (cached 15 min). `prices.attrs` carries `fetched_at` (UTC) and `missing` (tickers dropped)."""
    return _load_prices(tuple(tickers), start, end, allow_missing)


def load_returns(tickers: tuple, start: str, end: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    prices = load_prices(tuple(tickers), start, end)
    return prices, ds.compute_returns(prices)


@st.cache_data(ttl=3600, show_spinner=False)
def live_rf() -> tuple[float | None, str | None]:
    """Latest FRED 10y yield as a decimal and its date, or (None, None)."""
    return ds.live_risk_free_rate()


def fetched_at(prices: pd.DataFrame) -> str:
    """'HH:MM UTC' the prices were downloaded (from the cache entry), or '' if unknown."""
    stamp = prices.attrs.get("fetched_at")
    return pd.Timestamp(stamp).strftime("%d %b %H:%M UTC") if stamp else ""


def data_epoch() -> int:
    """Increments whenever the user forces a refresh; results computed in an older epoch are flagged stale."""
    return int(st.session_state.get("data_epoch", 0))


def refresh() -> None:
    st.cache_data.clear()
    st.session_state["data_epoch"] = data_epoch() + 1
