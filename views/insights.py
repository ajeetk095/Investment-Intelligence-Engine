import pandas as pd
import streamlit as st

from config.settings import TICKERS
from core import recommendations as rec
from services import analytics
from ui import components as C
from ui import layout as L
from ui.controls import data_panel

L.page_header("insights", "Model signals summarize historical data and assumptions. They are not personalized instructions to buy or sell.")
cfg, extra = data_panel("insights")
tk = tuple(TICKERS)
try:
    sig = analytics.signals(tk, cfg["start"], cfg["end"], cfg["rf"])
    portfolios = analytics.optimal_portfolios(tk, cfg["start"], cfg["end"], cfg["rf"])
except Exception as exc:
    C.data_unavailable(exc)
stats, bl_mu, scores = sig["stats"], sig["bl_mu"], sig["scores"]

with st.expander("How to read these signals", expanded=True):
    st.markdown("Score = 0.5·z(historical Sharpe) + 0.3·z(Black-Litterman posterior return) + 0.2·z(momentum). BUY ≥ +0.5, SELL ≤ −0.5, "
                "otherwise HOLD. A higher rank means stronger model output within this sample, not certainty of future performance.")
t1, t2, t3 = st.tabs(["🛍️ Everyday view", "🏛️ Quantitative view", "🏢 Business context"])
with t1:
    st.markdown("**Simple takeaway:** compare the leading score with volatility and historical drawdown, and consider whether you could tolerate a fall in value.")
    st.dataframe(scores.style.format({"Score": "{:.2f}", "Momentum (ann.)": "{:.1%}", "Hist. Sharpe": "{:.2f}"}), width="stretch")
with t2:
    st.dataframe(pd.DataFrame({"BL posterior μ": bl_mu, "Hist μ (ann.)": stats["Ann. Return"], "Hist σ (ann.)": stats["Ann. Volatility"]})
                 .style.format("{:.2%}"), width="stretch")
    for line in rec.strategy_guidance(cfg["rf"], portfolios):
        st.markdown(f"- {line}")
with t3:
    st.markdown("- Portfolio weights respond to estimates and the risk-free-rate assumption.\n"
                "- Diversification can reduce one-company exposure, but not market-wide losses.\n"
                "- Black-Litterman analyst views are assumptions, not verified forecasts.")
C.download_df("Download signals CSV", scores, "asset_signals.csv")
C.notice("Signals are research outputs, not personalized investment advice or recommendations.")
