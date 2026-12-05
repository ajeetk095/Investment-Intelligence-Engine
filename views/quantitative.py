import numpy as np
import pandas as pd
import streamlit as st

from config.settings import TICKERS
from core import models
from services import analytics
from ui import activity
from ui import charts as viz
from ui import components as C
from ui import layout as L
from ui.controls import data_panel

L.page_header("quant", "Optimization compares hypothetical portfolios using historical data; it does not identify a guaranteed winner.")
cfg, extra = data_panel("quant")
try:
    res = analytics.optimal_portfolios(tuple(TICKERS), cfg["start"], cfg["end"], cfg["rf"])
except Exception as exc:
    C.data_unavailable(exc)
activity.log("Optimization", f"{len(TICKERS)} assets · rf {cfg['rf']:.1%}", "quant")

labels = {1: "Long-only", 2: "20% cap", 3: "Short allowed"}
weights = {f"Step {i} – {name}": res[f"step{i}"]["weights"] for i, name in labels.items()}
st.subheader("Optimal weights")
st.plotly_chart(viz.weights_bar(weights, "Illustrative optimal weights under each constraint"), width="stretch")
table = pd.DataFrame({"Strategy": list(weights), **{t: [weights[k][t] for k in weights] for t in TICKERS},
                      "Ann. Return": [res[f"step{i}"]["return"] for i in labels],
                      "Ann. Volatility": [res[f"step{i}"]["volatility"] for i in labels],
                      "Sharpe": [res[f"step{i}"]["sharpe"] for i in labels]})
st.dataframe(table.style.format({t: "{:.2%}" for t in TICKERS} | {"Ann. Return": "{:.2%}", "Ann. Volatility": "{:.2%}", "Sharpe": "{:.3f}"}),
             width="stretch")
failed = [labels[i] for i in labels if not res[f"step{i}"]["success"]]
if failed:
    st.warning(f"The optimizer did not fully converge for: {', '.join(failed)}. Treat those weights with caution.")
C.download_df("Download weights CSV", table, "optimal_weights.csv", index=False)

st.subheader("Efficient frontier (long-only)")
if st.button("Compute efficient frontier", type="primary"):
    with st.spinner("Tracing the frontier…"):
        f = models.efficient_frontier(res["mu"], res["cov"], cfg["rf"])
    if f.empty:
        C.empty_state("The frontier could not be computed for this data window.", "📉")
    else:
        vols = {t: float(np.sqrt(res["cov"].loc[t, t])) for t in TICKERS}
        st.plotly_chart(viz.frontier_chart(f, vols, {t: float(res["mu"][t]) for t in TICKERS},
                                           best={"volatility": res["step1"]["volatility"], "return": res["step1"]["return"]}), width="stretch")
        C.download_df("Download frontier CSV", f, "efficient_frontier.csv", index=False)
else:
    C.empty_state("Press the button to compute the frontier.", "📈")
C.notice("Optimised weights are highly sensitive to estimated returns; they are illustrations, not trade instructions.")
