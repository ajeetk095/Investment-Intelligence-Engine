import pandas as pd
import streamlit as st

from config.settings import TICKERS
from core.risk import historical_cvar, historical_var, max_drawdown_from_returns, portfolio_return_series, regime_flag, var_confidence
from services import analytics, market
from ui import components as C
from ui import layout as L
from ui.controls import data_panel

L.page_header("risk", "VaR estimates a loss threshold from past days; CVaR averages the worse losses beyond it. Neither bounds the worst case.")
cfg, extra = data_panel("risk", rf="live")
tk = tuple(TICKERS)
try:
    _, returns = market.load_returns(tk, cfg["start"], cfg["end"])
except Exception as exc:
    C.data_unavailable(exc)

conf = extra.slider("VaR confidence", 0.90, 0.99, 0.95, 0.01)
choice = extra.selectbox("Portfolio for the summary", ["Equal weight (1/N)", "Max-Sharpe, 20% cap"])

st.subheader("Per-asset risk")
rows = []
for t in TICKERS:
    lo, hi = var_confidence(returns[t], conf)
    rows.append({"Asset": t, f"VaR {conf:.0%} (daily)": historical_var(returns[t], conf), "VaR 90% CI": f"[{lo:.2%}, {hi:.2%}]",
                 f"CVaR {conf:.0%}": historical_cvar(returns[t], conf), "Max Drawdown": max_drawdown_from_returns(returns[t]),
                 "Regime (desc.)": regime_flag(returns[t])})
table = pd.DataFrame(rows)
st.dataframe(table.style.format({f"VaR {conf:.0%} (daily)": "{:.2%}", f"CVaR {conf:.0%}": "{:.2%}", "Max Drawdown": "{:.2%}"}), width="stretch")
C.download_df("Download risk table CSV", table, "risk_table.csv", index=False)

st.subheader(f"Portfolio risk · {choice}")
if choice.startswith("Max-Sharpe"):
    weights = analytics.optimal_portfolios(tk, cfg["start"], cfg["end"], cfg["rf"])["step2"]["weights"]
else:
    weights = pd.Series({t: 1 / len(TICKERS) for t in TICKERS})
port = portfolio_return_series(weights, returns)
c1, c2, c3 = st.columns(3)
c1.metric("Daily VaR", f"{historical_var(port, conf):.2%}")
c2.metric("Daily CVaR", f"{historical_cvar(port, conf):.2%}")
c3.metric("Max Drawdown", f"{max_drawdown_from_returns(port):.2%}")
C.notice("Risk measures are historical estimates subject to sampling uncertainty; VaR and CVaR do not guarantee or bound worst-case losses.")
