"""Simulation Lab: every simulation run lives here (what-if sandbox, MVO vs 1/N study, Kelly paths)."""
import pandas as pd
import streamlit as st

from config.settings import SIMULATION_END, SIMULATION_START, TICKERS, UNIVERSE_20
from core import kelly
from core import simulation as sim
from core.sandbox import whatif_paths
from services import market
from ui import activity
from ui import charts as viz
from ui import components as C
from ui import layout as L
from ui.controls import data_panel

L.page_header("simulation", "Run what-if projections, replicate the MVO vs 1/N study and compare Kelly sizing, all from one place. "
              "Nothing runs until you press a Run button.")
cfg, extra = data_panel("sim")
tk = tuple(TICKERS)
tab_sb, tab_mvo, tab_kelly = st.tabs(["🌪️ What-if sandbox", "⚔️ MVO vs 1/N study", "🎰 Kelly lab"])

# ------------------------------------------------------------------ what-if sandbox
with tab_sb:
    st.markdown("Explore a hypothetical shock using historical resampling. Results use the data view selected above.")
    with st.container(border=True):
        c1, c2, c3 = st.columns([1.3, 1, 1])
        asset = c1.selectbox("Asset / group", ["Market basket", *TICKERS], key="sb_asset")
        shock = c2.slider("Hypothetical initial shock", -30, 30, 0, 1, format="%d%%", key="sb_shock")
        horizon = c3.slider("Horizon (trading days)", 5, 252, 63, 5, key="sb_horizon")
    if st.button("▶ Run what-if projection", type="primary", key="sb_run"):
        try:
            _, rets = market.load_returns(tk, cfg["start"], cfg["end"])
            series = rets.mean(axis=1) if asset == "Market basket" else rets[asset]
            st.session_state["sb_result"] = (whatif_paths(series.dropna().tail(252).to_numpy(), shock, horizon), asset, shock)
            activity.log("What-if", f"{asset} · shock {shock:+d}% · {horizon}d", "simulation")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception as exc:
            st.error(f"Could not run the simulation: {exc}")
    st.subheader("Results")
    if "sb_result" not in st.session_state:
        C.empty_state("No projection yet. Choose a shock and horizon, then run.", "🌪️")
    else:
        res, a, s = st.session_state["sb_result"]
        st.plotly_chart(viz.sandbox_fan(res), width="stretch")
        st.markdown(f"**Plain-language read:** {res['below_start']:.0%} of historical-resampling paths finish below the starting value; "
                    f"the median finishes at {res['median'][-1]:.1f} per 100 starting units.")
        st.caption(f"{res['n_paths']} bootstrap paths for {a}; initial shock {s:+d}%. Omits future news, fees, taxes and changing conditions.")
        C.download_df("Download percentile bands CSV", pd.DataFrame({k: res[k] for k in ("days", "p10", "median", "p90")}), "sandbox_paths.csv", index=False)

# ------------------------------------------------------------------ MVO vs 1/N
with tab_mvo:
    st.markdown(f"Replicates Step 5 of the study: random asset draws from a 20-stock universe, 2-year training / 1-year test "
                f"({SIMULATION_START[:4]}–{SIMULATION_END[:4]}), true SLSQP optimisation, paired tests.")
    with st.container(border=True):
        m1, m2, m3 = st.columns(3)
        n_sims = m1.select_slider("Simulations", [100, 250, 500, 1000, 2500, 5000], value=250, key="mvo_n",
                                  help="The original study used 5,000; large runs take several minutes.")
        k = m2.slider("Assets per draw", 3, 7, 5, key="mvo_k")
        seed = m3.number_input("Random seed", 0, 99999, 42, key="mvo_seed")
    if st.button("▶ Run MVO vs 1/N study", type="primary", key="mvo_run"):
        try:
            prices = market.load_prices(tuple(UNIVERSE_20), SIMULATION_START, SIMULATION_END)
            rets = prices.pct_change().dropna(how="all").dropna(axis=0, how="any")
            split = pd.Timestamp(SIMULATION_START) + pd.DateOffset(years=2)
            train, test = rets.index < split, rets.index >= split
            if train.sum() < 400 or test.sum() < 150:
                st.warning(f"Not enough history for a 2-year train / 1-year test split ({train.sum()} / {test.sum()} days).")
            else:
                bar = st.progress(0.0, "Running simulations…")
                out = sim.run_simulation(rets, pd.Series(train, rets.index), pd.Series(test, rets.index), n_sims=int(n_sims), k=int(k),
                                         rf=cfg["rf"] or 0.04, seed=int(seed), progress_every=max(1, int(n_sims) // 50),
                                         progress_cb=lambda i, n: bar.progress(i / n, f"Simulation {i:,} of {n:,}"))
                bar.empty()
                st.session_state["mvo_result"] = (out, sim.summarize(out, cfg["rf"] or 0.04))
                activity.log("MVO vs 1/N", f"{len(out):,} simulations · {k} assets", "simulation")
        except Exception as exc:
            st.error(f"Could not run the study: {exc}")
    st.subheader("Results")
    if "mvo_result" not in st.session_state:
        C.empty_state("No study results yet.", "⚔️")
    else:
        out, sm = st.session_state["mvo_result"]
        a, b, c, d = st.columns(4)
        a.metric("Simulations kept", f"{sm['n_sims']:,}")
        b.metric("MVO beat 1/N", C.pct(sm["win_rate_mvo"], 0))
        c.metric("Paired t-test p", f"{sm['t_test']['p']:.3f}")
        d.metric("Variance test p", f"{sm['variance_test']['p']:.3f}", help=sm["variance_test"]["note"])
        st.plotly_chart(viz.histogram_compare({"MVO": out["MVO_Return"], "1/N": out["1N_Return"]}, "Out-of-sample 1-year returns"), width="stretch")
        summary = pd.DataFrame({"MVO": sm["MVO"], "1/N": sm["1N"]}).T
        st.dataframe(summary.style.format("{:.3f}"), width="stretch")
        st.caption(f"Sharpe from return distributions: MVO {sm['sharpe']['MVO']:.2f} vs 1/N {sm['sharpe']['1N']:.2f}. "
                   "A p-value above 0.05 means the difference is not statistically distinguishable from noise.")
        C.download_df("Download simulation results CSV", out, "mvo_vs_1n.csv", index=False)

# ------------------------------------------------------------------ Kelly
with tab_kelly:
    st.markdown("General multivariate Kelly weights w* = f·Σ⁻¹(μ − rf) with correlations included, then bootstrap paths with rebalancing "
                "every 63 days using only information available at the time.")
    with st.container(border=True):
        k1, k2, k3 = st.columns(3)
        chosen = k1.multiselect("Kelly fractions", list(kelly.KELLY_FRACTIONS), default=list(kelly.KELLY_FRACTIONS), key="k_frac")
        n_paths = k2.slider("Paths per fraction", 50, 500, 100, 50, key="k_paths")
        k_h = k3.slider("Horizon (trading days)", 63, 504, 252, 21, key="k_h")
    if st.button("▶ Run Kelly lab", type="primary", key="k_run", disabled=not chosen):
        try:
            _, rets = market.load_returns(tk, cfg["start"], cfg["end"])
            bar = st.progress(0.0, "Simulating paths…")
            res = kelly.compare_strategies(rets, cfg["rf"] or 0.04, n_paths=int(n_paths), horizon_days=int(k_h),
                                           fractions={c: kelly.KELLY_FRACTIONS[c] for c in chosen},
                                           progress_cb=lambda i, n: bar.progress(i / n, f"{i} of {n} fractions done"))
            bar.empty()
            st.session_state["k_result"] = res
            activity.log("Kelly lab", f"{len(chosen)} fractions · {n_paths} paths", "simulation")
        except Exception as exc:
            st.error(f"Could not run the Kelly lab: {exc}")
    if not chosen:
        st.warning("Pick at least one Kelly fraction.")
    st.subheader("Results")
    if "k_result" not in st.session_state:
        C.empty_state("No Kelly results yet.", "🎰")
    else:
        res = st.session_state["k_result"]
        st.plotly_chart(viz.weights_bar(res["weights"], "Kelly weights (can exceed 100% = leverage)"), width="stretch")
        rows = [{"Strategy": name, "Median return": p["terminal_return"].median(), "5th pct": p["terminal_return"].quantile(0.05),
                 "P(loss)": (p["terminal_return"] < 0).mean(), "Median max drawdown": p["max_drawdown"].median(),
                 "Worst max drawdown": p["max_drawdown"].min()} for name, p in res["paths"].items()]
        table = pd.DataFrame(rows)
        st.dataframe(table.style.format({c: "{:.1%}" for c in table.columns if c != "Strategy"}), width="stretch")
        st.caption("Cash and borrowing earn 0% (as in the original study), so leveraged results are optimistic. "
                   "Full Kelly is notoriously volatile; double Kelly typically does worse than half Kelly.")
        C.download_df("Download Kelly summary CSV", table, "kelly_summary.csv", index=False)

C.notice("Simulations resample the past; they omit future news, fees, taxes and regime changes. Not investment advice.")
