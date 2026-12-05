"""Reusable presentational components."""
from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st


def pct(x, d: int = 1) -> str:
    return f"{x:.{d}%}"


def card(title: str, text: str) -> None:
    st.markdown(f'<article class="af-card"><b>{escape(title)}</b><br><span>{escape(text)}</span></article>', unsafe_allow_html=True)


def empty_state(message: str, icon: str = "🗂️") -> None:
    st.markdown(f'<div class="af-empty" role="status">{icon}<br>{escape(message)}</div>', unsafe_allow_html=True)


def data_unavailable(exc: Exception) -> None:
    """Consistent failure state. Nothing is fabricated: the page stops until real data is back."""
    st.error(f"Market data is unavailable right now ({exc}). Use **↻ Refresh data** in the header menu to retry.")
    st.stop()


def freshness(prices: pd.DataFrame, source: str = "Yahoo Finance (delayed, unofficial)", refresh_key: str | None = None) -> None:
    from services import market

    last = pd.Timestamp(prices.index.max())
    fetched = market.fetched_at(prices)
    msg = (f"🕒 Latest price row **{last:%d %b %Y}** · {len(prices):,} trading days · {source}"
           + (f" · downloaded {fetched} (cached up to 15 min)" if fetched else ""))
    if refresh_key:
        c1, c2 = st.columns([6, 1], vertical_alignment="center")
        c1.success(msg)
        if c2.button("↻ Refresh", key=f"{refresh_key}_refresh", help="Re-download prices now."):
            market.refresh()
            st.rerun()
    else:
        st.success(msg)


def notice(text: str) -> None:
    """Page-specific disclaimer shown just above the global footer."""
    st.caption(f"ℹ️ {text}")


def download_df(label: str, df: pd.DataFrame, filename: str, index: bool = True) -> None:
    st.download_button(label, df.to_csv(index=index).encode(), filename, "text/csv")
