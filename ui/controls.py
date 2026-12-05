"""Page-level data & settings panel (replaces the old sidebar 'Market controls').

The chosen data view and risk-free rate are remembered across pages through shared
session keys, so users set them once instead of on every page.
"""
from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from config.settings import END_DATE, RISK_FREE_RATE_DEFAULT, START_DATE
from services import market

VIEW_LIVE = "Live market data · last 3 years"
VIEW_STUDY = "Original GWP2 study window"
_RESET_KEYS = ("data_view", "rf", "rf_user", "sb_result", "mvo_result", "k_result")


def window_for(view: str) -> tuple[str, str]:
    if view == VIEW_STUDY:
        return START_DATE, END_DATE
    today = date.today()
    return (today - timedelta(days=365 * 3)).isoformat(), (today + timedelta(days=1)).isoformat()


def _remember(widget_key: str, shared_key: str) -> None:
    st.session_state[shared_key] = st.session_state[widget_key]
    if shared_key == "rf":
        st.session_state["rf_user"] = True  # the user's value now wins over the live default


def _default_rf(view: str, rf_mode: str) -> tuple[float, str]:
    """(default, caption). Live FRED 10y when asked for and available, else the study's 4%."""
    if rf_mode == "live" and view == VIEW_LIVE:
        rate, as_of = market.live_rf()
        if rate is not None:
            return min(0.15, max(0.0, rate)), f"Default is the live FRED 10-year yield dated {as_of}."
    return RISK_FREE_RATE_DEFAULT, "Default is the original study's 4% assumption (FRED unavailable or study window selected)."


def data_panel(page_key: str, *, rf: str | None = "live", extra_label: str = "Page settings"):
    """Render the filter section. rf: None (no input) | 'live' (FRED default, falls back to 4%) | 'manual' (4% default).

    Returns (cfg, extra): cfg has mode/start/end/rf; `extra` is a container inside the panel for page-specific controls.
    """
    st.session_state.setdefault("data_view", VIEW_LIVE)
    with st.expander("⚙️ Data & settings", expanded=True):
        wkey = f"{page_key}_data_view"
        st.session_state[wkey] = st.session_state["data_view"]
        c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
        mode = c1.radio("Data view", [VIEW_LIVE, VIEW_STUDY], key=wkey, horizontal=True, on_change=_remember,
                        args=(wkey, "data_view"), help="Live = latest available Yahoo Finance data (end-of-day, delayed).")
        if c2.button("Reset", key=f"{page_key}_reset", help="Back to the default data view and risk-free rate."):
            for k in _RESET_KEYS:
                st.session_state.pop(k, None)
            st.rerun()
        rf_val = None
        if rf:
            default, note = _default_rf(mode, rf)
            if not st.session_state.get("rf_user"):  # follow the live default until the user types their own value
                st.session_state["rf"] = default
            rkey = f"{page_key}_rf"
            st.session_state[rkey] = min(0.15, max(0.0, float(st.session_state["rf"])))
            rf_val = st.number_input("Risk-free rate (annual)", 0.0, 0.15, step=0.005, format="%.3f", key=rkey,
                                     on_change=_remember, args=(rkey, "rf"), help=note)
        st.caption(f"{extra_label} · prices refresh at most every 15 minutes.")
        extra = st.container()
    start, end = window_for(mode)
    return {"mode": mode, "start": start, "end": end, "rf": rf_val}, extra
