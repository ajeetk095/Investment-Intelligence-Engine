import streamlit as st

from config.settings import TICKERS
from core.forecasting import bootstrap_forecast
from services import analytics, market
from ui import charts as viz
from ui import components as C
from ui import layout as L
from ui.controls import data_panel

L.page_header("predict", "Historical resampling and a validated classifier illustrate a range of outcomes. Neither is a prediction.")
cfg, extra = data_panel("predict")
tk = tuple(TICKERS)
try:
    _, returns = market.load_returns(tk, cfg["start"], cfg["end"])
except Exception as exc:
    C.data_unavailable(exc)

STRATEGIES = {"1/N equal weight": None, "Max-Sharpe, 20% cap": "step2"}
strategy = extra.selectbox("Portfolio illustration", list(STRATEGIES))
horizon = extra.slider("Horizon (trading days)", 21, 504, 252, 21)

st.subheader("1) Block-bootstrap portfolio range")
st.markdown("Resamples historical returns to illustrate a range of outcomes. This is not a forecast of what the market will do.")
if STRATEGIES[strategy]:
    try:
        weights = analytics.optimal_portfolios(tk, cfg["start"], cfg["end"], cfg["rf"])[STRATEGIES[strategy]]["weights"]
    except Exception as exc:
        C.data_unavailable(exc)
else:
    weights = {t: 1 / len(TICKERS) for t in TICKERS}
fc = bootstrap_forecast(returns, weights, horizon_days=int(horizon))
st.plotly_chart(viz.monte_carlo_fan(fc, f"{strategy} · {horizon} trading days"), width="stretch")
st.markdown(f"**Plain-language read:** resampled average outcome **{fc['mean']:.1%}**; paths ending below zero **{fc['prob_loss']:.1%}**; "
            f"middle 90% range [{fc[5]:.1%}, {fc[95]:.1%}]")

st.subheader("2) Regime probability")
ticker = st.selectbox("Ticker", TICKERS)
ml = analytics.regime_model(tk, cfg["start"], cfg["end"], ticker)
if ml is None:
    C.empty_state("The model is unavailable for this input (too little data). Nothing is fabricated.", "🤖")
else:
    c1, c2 = st.columns(2)
    c1.metric(f"Historical model P(next 63d up) — {ticker}", f"{ml['up_probability']:.1%}")
    c2.metric("Walk-forward accuracy", f"{ml['walkforward_accuracy']:.1%}", help="Accuracy on the last 30% of data, never seen in training.")
    st.caption(f"{ml['model']}. {ml['note']}")
C.notice("Forecast-style charts and regime probabilities are model estimates with substantial uncertainty, not predictions of future performance.")
