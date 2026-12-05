"""Overview dashboard: monitoring and navigation only. No parameters, filters or run buttons live here."""
import plotly.express as px
import streamlit as st

from config.settings import TICKERS
from services import analytics, market
from ui import activity, nav
from ui import components as C
from ui import layout as L
from ui.controls import VIEW_LIVE, window_for

L.page_header("home")
start, end = window_for(VIEW_LIVE)
rf_live, rf_date = market.live_rf()
rf = rf_live if rf_live is not None else 0.04

try:
    ov = analytics.overview(start, end, round(rf, 4))
except Exception as exc:  # no data: the rest of the page (navigation, activity) still works
    ov, err = None, exc

# ---------------- hero ----------------
pills = ""
if ov:
    pills = (f"<br><span class='af-pill'>{len(TICKERS)} assets</span>"
             f"<span class='af-pill'>Avg correlation {ov['avg_corr']:.2f}</span>"
             f"<span class='af-pill'>20% cap Sharpe {ov['capped']['sharpe']:.2f}</span>")
st.markdown(f"""<section class="af-hero" aria-label="Introduction"><h2>{nav.TAGLINE}</h2>
<p>True max-Sharpe optimisation, Black-Litterman views, VaR/CVaR, bootstrap forecasts and a Kelly lab, explained in plain language.{pills}</p></section>""",
            unsafe_allow_html=True)
b1, b2, _ = st.columns([2, 2, 3])
b1.page_link(L.nav_page("market"), label="Explore the market", icon="📊")
b2.page_link(L.nav_page("simulation"), label="Open the Simulation Lab", icon="🧪")

# ---------------- quick overview ----------------
st.subheader("Overview")
if ov is None:
    st.warning(f"Live market data is unavailable right now ({err}). Navigation still works; use **↻ Refresh data** in the menu to retry.")
else:
    st.caption(f"🕒 Latest price row {ov['as_of']:%d %b %Y} · Yahoo Finance (delayed, unofficial) · "
               + (f"risk-free rate {rf:.2%} (FRED DGS10, {rf_date})" if rf_live is not None else "risk-free rate 4.00% (FRED unavailable)"))
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Basket, last 20 days", C.pct(ov["basket_move"]), help="Equal-weight average of the seven assets.")
    k2.metric("Basket daily volatility", C.pct(ov["basket_vol"], 2))
    k3.metric("Avg correlation", f"{ov['avg_corr']:.2f}", help="Lower means more diversification benefit.")
    k4.metric("20% cap portfolio Sharpe", f"{ov['capped']['sharpe']:.2f}", help="Max-Sharpe long-only portfolio with a 20% cap per asset.")
    left, right = st.columns([3, 2], gap="large")
    with left:
        w = ov["capped"]["weights"]
        w = w[w > 1e-4].sort_values()
        fig = px.bar(w, orientation="h", labels={"value": "Weight", "index": ""}, text=w.map(lambda v: f"{v:.1%}"), template="plotly_dark")
        fig.update_layout(showlegend=False, height=320, xaxis_tickformat=".0%", margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
    with right:
        st.markdown("**Portfolio snapshot (20% cap)**")
        cp = ov["capped"]
        st.markdown(f"- Expected return **{cp['return']:.1%}**, volatility **{cp['volatility']:.1%}** (historical estimates)\n"
                    f"- {int((cp['weights'] > 1e-4).sum())} of {len(TICKERS)} assets receive weight\n"
                    "- Estimates are backward-looking and noisy; see Risk Analysis before drawing conclusions.")

# ---------------- feature access ----------------
st.subheader("Explore")
cols = st.columns(3)
for i, key in enumerate(nav.FEATURE_KEYS):
    p = nav.BY_KEY[key]
    with cols[i % 3]:
        C.card(f"{p.icon} {p.title}", p.blurb)
        st.page_link(L.nav_page(key), label="Open →")
st.caption("Reference: " + " · ".join(f"{nav.BY_KEY[k].icon} {nav.BY_KEY[k].title}" for k in ("methodology", "about")) + " are in the sidebar.")

# ---------------- recent activity ----------------
st.subheader("Recent activity")
recent = activity.recent(5)
if recent:
    for e in recent:
        a, b = st.columns([6, 2], vertical_alignment="center")
        a.markdown(f"**{e['kind']}** · {e['detail']} · {e['at']:%H:%M}")
        b.page_link(L.nav_page(e["page"]), label="Open", icon="↗️")
else:
    C.empty_state("Nothing yet this session. Run an optimisation or a simulation and it will show up here.")

# ---------------- insights ----------------
st.subheader("Insights")
if ov:
    scores = ov["scores"]
    top, bottom = scores.index[0], scores.index[-1]
    s = ov["stats"]
    hi_corr = ov["avg_corr"] > 0.5
    (st.warning if hi_corr else st.info)(
        f"Average correlation is {ov['avg_corr']:.2f}: " + ("assets are moving together, so diversification is limited right now."
                                                         if hi_corr else "diversification benefit looks reasonable in this sample."))
    i1, i2, i3 = st.columns(3)
    i1.metric("Highest model score", top, help="Blend of historical Sharpe, Black-Litterman view and momentum. Not a recommendation.")
    i2.metric("Lowest model score", bottom)
    i3.metric("Best historical Sharpe", s["Sharpe Ratio"].idxmax(), f"{s['Sharpe Ratio'].max():.2f}")
    regimes = ov["regimes"]
    st.markdown("**Regime flags (descriptive, not a forecast):** " + " · ".join(f"{t}: {r}" for t, r in regimes.items()))
st.caption("Signals are research outputs, not personalised investment advice.")
