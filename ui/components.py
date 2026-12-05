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


def freshness(prices: pd.DataFrame, source: str = "Yahoo Finance (delayed, unofficial)") -> None:
    last = pd.Timestamp(prices.index.max())
    st.success(f"🕒 Latest price row **{last:%d %b %Y}** · {len(prices):,} trading days · {source}")


def notice(text: str) -> None:
    """Page-specific disclaimer shown just above the global footer."""
    st.caption(f"ℹ️ {text}")


def download_df(label: str, df: pd.DataFrame, filename: str, index: bool = True) -> None:
    st.download_button(label, df.to_csv(index=index).encode(), filename, "text/csv")
