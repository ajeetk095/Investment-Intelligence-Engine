"""Cached, UI-free analytics shared by several pages (one definition each, no per-page copies)."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from config.settings import TICKERS, TRADING_DAYS
from core import models
from core import processing as dp
from core import recommendations as rec
from core.analyst_views import MARKET_CAPS_B, VIEWS
from core.forecasting import regime_up_probability
from core.risk import regime_flag
from services import market

CAP = 0.20


@st.cache_data(ttl=market.PRICE_TTL, show_spinner="Optimising portfolios…")
def optimal_portfolios(tickers: tuple, start: str, end: str, rf: float) -> dict:
    """Steps 1-3: long-only, 20% cap and short-allowed max-Sharpe portfolios."""
    _, returns = market.load_returns(tickers, start, end)
    mu, cov = returns.mean() * TRADING_DAYS, returns.cov() * TRADING_DAYS
    return {
        "step1": models.max_sharpe_portfolio(mu, cov, rf, allow_short=False, max_weight=1.0),
        "step2": models.max_sharpe_portfolio(mu, cov, rf, allow_short=False, max_weight=CAP),
        "step3": models.max_sharpe_portfolio(mu, cov, rf, allow_short=True),
        "mu": mu, "cov": cov,
    }


@st.cache_data(ttl=market.PRICE_TTL, show_spinner="Computing Black-Litterman posterior…")
def black_litterman_mu(tickers: tuple, start: str, end: str) -> pd.Series:
    _, returns = market.load_returns(tickers, start, end)
    cov = returns.cov() * TRADING_DAYS
    caps = pd.Series(MARKET_CAPS_B)[list(tickers)].fillna(0)
    P, Q, omega, _ = models.views_matrices(list(tickers), VIEWS, cov)
    return models.black_litterman(cov, caps / caps.sum(), P, Q, omega)["posterior_mu"]


@st.cache_data(ttl=market.PRICE_TTL, show_spinner=False)
def signals(tickers: tuple, start: str, end: str, rf: float) -> dict:
    prices, returns = market.load_returns(tickers, start, end)
    stats = dp.annualized_stats(returns, rf)
    bl_mu = black_litterman_mu(tickers, start, end)
    return {"prices": prices, "returns": returns, "stats": stats, "bl_mu": bl_mu,
            "scores": rec.asset_scores(stats, bl_mu, returns)}


@st.cache_data(ttl=market.PRICE_TTL, show_spinner="Training the regime model…")
def regime_model(tickers: tuple, start: str, end: str, ticker: str):
    _, returns = market.load_returns(tickers, start, end)
    return regime_up_probability(returns, ticker)


@st.cache_data(ttl=market.PRICE_TTL, show_spinner="Building the overview…")
def overview(start: str, end: str, rf: float) -> dict:
    tickers = tuple(TICKERS)
    sig = signals(tickers, start, end, rf)
    returns = sig["returns"]
    basket = returns.mean(axis=1).tail(20)
    capped = optimal_portfolios(tickers, start, end, rf)["step2"]
    return {
        **sig,
        "as_of": sig["prices"].index.max(),
        "basket_move": float((1 + basket).prod() - 1), "basket_vol": float(basket.std()),
        "avg_corr": dp.avg_pairwise_correlation(returns),
        "capped": capped,
        "regimes": {t: regime_flag(returns[t]) for t in tickers},
    }
