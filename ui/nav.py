"""Single source of truth for navigation: sidebar, Overview cards and breadcrumbs all read this."""
from __future__ import annotations

from dataclasses import dataclass

from config.settings import APP_TITLE

APP_NAME = APP_TITLE
APP_ICON = "📈"
APP_VERSION = "2.0.0"
TAGLINE = "Bridging code & capital: quantitative portfolio research on live market data."
REPO_URL = "https://github.com/ajeetk095/GWP2-Investment-Intelligence"


@dataclass(frozen=True)
class PageDef:
    key: str
    title: str
    icon: str
    path: str
    group: str
    blurb: str
    default: bool = False


PAGES: tuple[PageDef, ...] = (
    PageDef("home", "Overview", "🏠", "views/home.py", "Overview", "Market pulse, portfolio snapshot, signals and shortcuts.", True),
    PageDef("market", "Market Overview", "📊", "views/market_overview.py", "Analysis",
            "Prices, returns, volatility and how the seven assets move together."),
    PageDef("quant", "Quantitative Analysis", "🧮", "views/quantitative.py", "Analysis",
            "Max-Sharpe weights under long-only, 20% cap and short-allowed constraints, plus the efficient frontier."),
    PageDef("risk", "Risk Analysis", "🛡️", "views/risk.py", "Analysis",
            "Historical VaR/CVaR with bootstrap intervals, drawdowns and regime flags."),
    PageDef("predict", "Predictive Analytics", "🔮", "views/predictive.py", "Forecast & Signals",
            "Block-bootstrap outcome ranges and a walk-forward validated regime model."),
    PageDef("insights", "Investor Insights", "💡", "views/insights.py", "Forecast & Signals",
            "Transparent BUY/HOLD/SELL scores blending Sharpe, Black-Litterman and momentum."),
    PageDef("simulation", "Simulation Lab", "🧪", "views/simulation.py", "Lab",
            "What-if sandbox, the MVO vs 1/N study (5,000 draws) and the Kelly criterion paths."),
    PageDef("methodology", "Research Methodology", "📚", "views/methodology.py", "Reference",
            "How the original GWP2 study was conducted, with the source documents."),
    PageDef("about", "About the Developer", "👤", "views/about.py", "Reference", "Who built this and how to get in touch."),
)

BY_KEY = {p.key: p for p in PAGES}
FEATURE_KEYS = ("market", "quant", "risk", "predict", "insights", "simulation")
