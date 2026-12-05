"""Simulation Lab: every simulation run lives here (what-if sandbox, MVO vs 1/N study, Kelly paths).

Each result is stamped with the data and settings it was computed from; if either changes the page says so
instead of silently showing an old answer.
"""
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import streamlit as st

from config.settings import SIMULATION_END, SIMULATION_START, TICKERS, UNIVERSE_20
from core import kelly
from core import simulation as sim
from core.sandbox import whatif_paths
from services import data_sources as ds
from services import market
from ui import activity
from ui import charts as viz
from ui import components as C
from ui import layout as L
from ui.controls import data_panel

L.page_header("simulation", "Run what-if projections, replicate the MVO vs 1/N study and compare Kelly sizing, all from one place. "
              "Nothing runs until you press a Run button; every result shows the data and seed it used.")
cfg, extra = data_panel("sim")
tk = tuple(TICKERS)
rf = cfg["rf"] if cfg["rf"] is not None else 0.04  # NB: 0.0 is a legitimate rate

# ---------------- data status (live window used by the sandbox and the Kelly lab) ----------------
prices = rets = None
try:
    prices, rets = market.load_returns(tk, cfg["start"], cfg["end"])
    C.freshness(prices, refresh_key="sim")
    report = ds.quality_checks(prices)
    for issue in report["issues"]:
        st.warning(f"Data quality: {issue}")
except Exception as exc:
    st.error(f"Market data for the {len(TICKERS)} core assets is unavailable ({exc}). The sandbox and Kelly lab need it; "
             "the MVO study loads its own universe. Use **↻ Refresh** to retry.")
last_row = str(prices.index.max().date()) if prices is not None else None
epoch = market.data_epoch()


def _new_seed(entered: int) -> int:
    """0 means 'draw a fresh random seed for this run'; any other value is used as given (reproducible)."""
    return int(entered) or int(np.random.SeedSequence().entropy % 2**31)


def _stale_banner(sig) -> None:
    st.warning("⚠️ The data or settings changed since this result was computed. Press **Run** again to update it.")


def _stamp(res: dict) -> str:
    return f"Computed {res['at']:%H:%M:%S} UTC · seed {res['seed']} · data through {res['last_row']}"


with st.expander("Data used by the simulations"):
    if prices is not None:
        info = pd.DataFrame({"First price": prices.apply(lambda c: c.first_valid_index()).dt.date,
                             "Last price": prices.apply(lambda c: c.last_valid_index()).dt.date,
                             "Rows": prices.notna().sum()})
        st.dataframe(info, width="stretch")
        st.caption(f"Risk-free rate used: {rf:.2%}. Window: {cfg['start']} → {cfg['end']}.")
    else:
        C.empty_state("No data loaded.", "📉")

tab_sb, tab_mvo, tab_kelly = st.tabs(["🌪️ What-if sandbox", "⚔️ MVO vs 1/N study", "🎰 Kelly lab"])

# ------------------------------------------------------------------ what-if sandbox
with tab_sb:
    st.markdown("Explore a hypothetical shock by resampling the last year of daily returns from the data above.")
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.3, 1, 1, 1])
        asset = c1.selectbox("Asset / group", ["Market basket", *TICKERS], key="sb_asset")
        shock = c2.slider("Hypothetical initial shock", -30, 30, 0, 1, format="%d%%", key="sb_shock")
        horizon = c3.slider("Horizon (trading days)", 5, 252, 63, 5, key="sb_horizon")
        seed_in = c4.number_input("Seed (0 = new draw each run)", 0, 2**31 - 1, 0, key="sb_seed")
    sb_sig = ("sb", cfg["start"], cfg["end"], last_row, epoch, asset, shock, horizon, round(rf, 4))
    if st.button("▶ Run what-if projection", type="primary", key="sb_run", disabled=rets is None):
        try:
            series = rets.mean(axis=1) if asset == "Market basket" else rets[asset]
            res = whatif_paths(series.dropna().tail(252).to_numpy(), shock, horizon, seed=_new_seed(seed_in) if seed_in else None)
            st.session_state["sb_result"] = {**res, "sig": sb_sig, "asset": asset, "shock": shock, "at": datetime.now(timezone.utc),
                                             "last_row": last_row}
            activity.log("What-if", f"{asset} · shock {shock:+d}% · {horizon}d", "simulation")
        except ValueError as exc:
            st.warning(str(exc))
        except Exception as exc:
            st.error(f"Could not run the simulation: {exc}")
    st.subheader("Results")
    res = st.session_state.get("sb_result")
    if res is None:
        C.empty_state("No projection yet. Choose a shock and horizon, then run.", "🌪️")
    else:
        if res["sig"] != sb_sig:
            _stale_banner(sb_sig)
        st.plotly_chart(viz.sandbox_fan(res), width="stretch")
        st.markdown(f"**Plain-language read:** {res['below_start']:.0%} of the {res['n_paths']} resampled paths finish below the starting value; "
                    f"the median finishes at {res['median'][-1]:.1f} per 100 starting units.")
        st.caption(f"{res['asset']} · initial shock {res['shock']:+d}% · " + _stamp(res) +
                   ". Omits future news, fees, taxes and changing conditions.")
        C.download_df("Download percentile bands CSV", pd.DataFrame({k: res[k] for k in ("days", "p10", "median", "p90")}), "sandbox_paths.csv", index=False)

# ------------------------------------------------------------------ MVO vs 1/N
STUDY_LIVE = "Live: latest 3 years (2y train / 1y test)"
STUDY_ORIG = f"Original study ({SIMULATION_START[:4]}–{SIMULATION_END[:4]}, fixed history)"


def _study_window(mode: str):
    """(start, end, train/test split date) for the MVO study."""
    if mode == STUDY_ORIG:
        start = pd.Timestamp(SIMULATION_START)
        return SIMULATION_START, SIMULATION_END, start + pd.DateOffset(years=2)
    start = date.today() - timedelta(days=3 * 365)
    return start.isoformat(), (date.today() + timedelta(days=1)).isoformat(), pd.Timestamp(start) + pd.DateOffset(years=2)


with tab_mvo:
    st.markdown("Replicates Step 5 of the study: random asset draws from a 20-stock universe, 2-year training / 1-year test, "
                "true SLSQP optimisation, paired tests. Use the live window to see how the answer behaves on current data.")
    with st.container(border=True):
        w1, w2 = st.columns([2, 1])
        mode = w1.radio("Study window", [STUDY_LIVE, STUDY_ORIG], key="mvo_mode")
        seed_m = w2.number_input("Seed (0 = new draw each run)", 0, 2**31 - 1, 0, key="mvo_seed")
        m1, m2 = st.columns(2)
        n_sims = m1.select_slider("Simulations", [100, 250, 500, 1000, 2500, 5000], value=250, key="mvo_n",
                                  help="The original study used 5,000; large runs take several minutes.")
        k = m2.slider("Assets per draw", 3, 7, 5, key="mvo_k")
    s_start, s_end, s_split = _study_window(mode)
    mvo_sig_base = ("mvo", mode, s_start, s_end, str(date.today()), epoch, int(n_sims), int(k), round(rf, 4))
    if st.button("▶ Run MVO vs 1/N study", type="primary", key="mvo_run"):
        try:
            uni = market.load_prices(tuple(UNIVERSE_20), s_start, s_end, allow_missing=True)
            dropped = uni.attrs.get("missing", [])
            if dropped:
                st.warning(f"Dropped {len(dropped)} ticker(s) with missing or too-short history: {', '.join(dropped)}.")
            u_rets = ds.compute_returns(uni)
            train, test = u_rets.index < s_split, u_rets.index >= s_split
            if uni.shape[1] <= int(k) + 1:
                st.warning(f"Only {uni.shape[1]} tickers usable; reduce 'Assets per draw' or try again later.")
            elif train.sum() < 400 or test.sum() < 150:
                st.warning(f"Not enough history for a 2-year train / 1-year test split ({train.sum()} / {test.sum()} days).")
            else:
                seed_used = _new_seed(int(seed_m))
                bar = st.progress(0.0, "Running simulations…")
                out = sim.run_simulation(u_rets, pd.Series(train, u_rets.index), pd.Series(test, u_rets.index), n_sims=int(n_sims), k=int(k),
                                         rf=rf, seed=seed_used, progress_every=max(1, int(n_sims) // 50),
                                         progress_cb=lambda i, n: bar.progress(i / n, f"Simulation {i:,} of {n:,}"))
                bar.empty()
                st.session_state["mvo_result"] = {"out": out, "sm": sim.summarize(out, rf), "sig": mvo_sig_base, "seed": seed_used,
                                                  "at": datetime.now(timezone.utc), "last_row": str(uni.index.max().date()),
                                                  "n_assets": uni.shape[1], "test_days": int(test.sum())}
                activity.log("MVO vs 1/N", f"{len(out):,} simulations · {k} assets · {'live' if mode == STUDY_LIVE else 'original'}", "simulation")
        except Exception as exc:
            st.error(f"Could not run the study: {exc}")
    st.subheader("Results")
    mres = st.session_state.get("mvo_result")
    if mres is None:
        C.empty_state("No study results yet.", "⚔️")
    else:
        if mres["sig"] != mvo_sig_base:
            _stale_banner(mvo_sig_base)
        out, sm = mres["out"], mres["sm"]
        a, b, c, d = st.columns(4)
        a.metric("Simulations kept", f"{sm['n_sims']:,}")
        b.metric("MVO beat 1/N", C.pct(sm["win_rate_mvo"], 0))
        c.metric("Paired t-test p", f"{sm['t_test']['p']:.3f}")
        d.metric("Variance test p", f"{sm['variance_test']['p']:.3f}", help=sm["variance_test"]["note"])
        st.plotly_chart(viz.histogram_compare({"MVO": out["MVO_Return"], "1/N": out["1N_Return"]}, "Out-of-sample 1-year returns"), width="stretch")
        summary = pd.DataFrame({"MVO": sm["MVO"], "1/N": sm["1N"]}).T
        st.dataframe(summary.style.format("{:.3f}"), width="stretch")
        st.caption(f"Sharpe from return distributions: MVO {sm['sharpe']['MVO']:.2f} vs 1/N {sm['sharpe']['1N']:.2f}. "
                   f"{mres['n_assets']} tickers in the universe, {mres['test_days']} test days. " + _stamp(mres) +
                   ". A p-value above 0.05 means the difference is not statistically distinguishable from noise.")
        C.download_df("Download simulation results CSV", out, "mvo_vs_1n.csv", index=False)

# ------------------------------------------------------------------ Kelly
with tab_kelly:
    st.markdown("General multivariate Kelly weights w* = f·Σ⁻¹(μ − rf) with correlations included, then bootstrap paths with rebalancing "
                "every 63 days using only information available at the time.")
    with st.container(border=True):
        k1, k2, k3, k4 = st.columns(4)
        chosen = k1.multiselect("Kelly fractions", list(kelly.KELLY_FRACTIONS), default=list(kelly.KELLY_FRACTIONS), key="k_frac")
        n_paths = k2.slider("Paths per fraction", 50, 500, 100, 50, key="k_paths")
        k_h = k3.slider("Horizon (trading days)", 63, 504, 252, 21, key="k_h")
        seed_k = k4.number_input("Seed (0 = new draw each run)", 0, 2**31 - 1, 0, key="k_seed")
    k_sig = ("kelly", cfg["start"], cfg["end"], last_row, epoch, tuple(chosen), int(n_paths), int(k_h), round(rf, 4))
    if not chosen:
        st.warning("Pick at least one Kelly fraction.")
    if st.button("▶ Run Kelly lab", type="primary", key="k_run", disabled=(not chosen) or rets is None):
        try:
            seed_used = _new_seed(int(seed_k))
            bar = st.progress(0.0, "Simulating paths…")
            res = kelly.compare_strategies(rets, rf, n_paths=int(n_paths), horizon_days=int(k_h), seed=seed_used,
                                           fractions={c: kelly.KELLY_FRACTIONS[c] for c in chosen},
                                           progress_cb=lambda i, n: bar.progress(i / n, f"{i} of {n} fractions done"))
            bar.empty()
            st.session_state["k_result"] = {**res, "sig": k_sig, "seed": seed_used, "at": datetime.now(timezone.utc), "last_row": last_row}
            activity.log("Kelly lab", f"{len(chosen)} fractions · {n_paths} paths", "simulation")
        except Exception as exc:
            st.error(f"Could not run the Kelly lab: {exc}")
    st.subheader("Results")
    kres = st.session_state.get("k_result")
    if kres is None:
        C.empty_state("No Kelly results yet.", "🎰")
    else:
        if kres["sig"] != k_sig:
            _stale_banner(k_sig)
        st.plotly_chart(viz.weights_bar(kres["weights"], "Kelly weights (can exceed 100% = leverage)"), width="stretch")
        rows = [{"Strategy": name, "Median return": p["terminal_return"].median(), "5th pct": p["terminal_return"].quantile(0.05),
                 "P(loss)": (p["terminal_return"] < 0).mean(), "Median max drawdown": p["max_drawdown"].median(),
                 "Worst max drawdown": p["max_drawdown"].min()} for name, p in kres["paths"].items()]
        table = pd.DataFrame(rows)
        st.dataframe(table.style.format({c: "{:.1%}" for c in table.columns if c != "Strategy"}), width="stretch")
        st.caption(_stamp(kres) + ". Cash and borrowing earn 0% (as in the original study), so leveraged results are optimistic. "
                   "Full Kelly is notoriously volatile; double Kelly typically does worse than half Kelly.")
        C.download_df("Download Kelly summary CSV", table, "kelly_summary.csv", index=False)

C.notice("Simulations resample the past; they omit future news, fees, taxes and regime changes. Not investment advice.")
