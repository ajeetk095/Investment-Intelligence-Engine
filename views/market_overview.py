import streamlit as st

from config.settings import TICKERS
from core import processing as dp
from services import market
from ui import charts as viz
from ui import components as C
from ui import layout as L
from ui.controls import data_panel

L.page_header("market", "A return is how much an investment changed; volatility describes how widely returns have swung.")
cfg, extra = data_panel("market")
try:
    prices, returns = market.load_returns(tuple(TICKERS), cfg["start"], cfg["end"])
except Exception as exc:
    C.data_unavailable(exc)

C.freshness(prices, refresh_key="market")
st.subheader("Descriptive statistics")
stats = dp.annualized_stats(returns, cfg["rf"])
st.dataframe(stats.style.format({"Ann. Return": "{:.2%}", "Ann. Volatility": "{:.2%}", "Sharpe Ratio": "{:.3f}",
                                 "Skewness": "{:.3f}", "Excess Kurtosis": "{:.3f}"}), width="stretch")
C.download_df("Download statistics CSV", stats, "descriptive_statistics.csv")

c1, c2 = st.columns(2, gap="large")
with c1:
    st.subheader("Prices")
    norm = st.toggle("Show normalized (start = 100)")
    st.plotly_chart(viz.price_chart(prices, normalized=norm), width="stretch")
with c2:
    st.subheader("Co-movement")
    st.plotly_chart(viz.correlation_heatmap(dp.correlation_matrix(returns)), width="stretch")
    st.metric("Average pairwise correlation", f"{dp.avg_pairwise_correlation(returns):.3f}")
C.notice("Market data are end-of-day, delayed and unofficial. Past performance does not predict future results.")
