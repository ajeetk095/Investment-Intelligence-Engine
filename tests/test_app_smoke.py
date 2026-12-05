"""Headless UI tests: the router shell and every view render without exceptions (offline, synthetic prices)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
VIEWS = ["home", "market_overview", "quantitative", "predictive", "insights", "risk", "simulation", "methodology", "about"]


def _view(name: str, timeout: int = 180) -> AppTest:
    return AppTest.from_file(str(ROOT / "views" / f"{name}.py"), default_timeout=timeout).run()


def _click(at: AppTest, label: str) -> AppTest:
    for b in at.button:
        if label in b.label:
            return b.click().run()
    raise AssertionError(f"button {label!r} not found")


def test_nav_registry_matches_files():
    from ui import nav

    assert len(nav.PAGES) == len({p.key for p in nav.PAGES})
    for p in nav.PAGES:
        assert (ROOT / p.path).exists(), p.path


def test_router_shell_renders_with_navigation_only_sidebar(fake_market):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=180).run()
    assert not at.exception, at.exception
    assert not (at.sidebar.slider or at.sidebar.selectbox or at.sidebar.radio or at.sidebar.number_input), "sidebar must be navigation only"


@pytest.mark.parametrize("name", VIEWS)
def test_view_renders(name, fake_market):
    at = _view(name)
    assert not at.exception, at.exception


def test_home_has_no_execution_controls(fake_market):
    at = _view("home")
    assert not at.slider and not at.selectbox and not at.number_input and not at.radio
    assert not [b for b in at.button if "Run" in b.label]


def test_data_failure_is_reported_not_fabricated(monkeypatch):
    import streamlit as st

    from services import data_sources as ds

    def boom(*a, **k):
        raise RuntimeError("network down")

    monkeypatch.setattr(ds, "fetch_prices", boom)
    monkeypatch.setattr(ds, "live_risk_free_rate", lambda: (None, None))
    st.cache_data.clear()
    at = _view("market_overview")
    assert not at.exception, at.exception
    assert any("unavailable" in e.value for e in at.error)
    assert not at.dataframe, "no table may be shown when data failed"


def test_simulation_sandbox_runs(fake_market):
    at = _click(_view("simulation"), "Run what-if")
    assert not at.exception, at.exception
    assert "sb_result" in at.session_state


def test_simulation_mvo_study_runs(fake_market):
    at = _view("simulation")
    at.select_slider(key="mvo_n").set_value(100)
    at = _click(at.run(), "Run MVO vs 1/N")
    assert not at.exception, at.exception
    assert "mvo_result" in at.session_state


def test_simulation_kelly_runs(fake_market):
    at = _view("simulation")
    at.slider(key="k_paths").set_value(50)
    at = _click(at.run(), "Run Kelly lab")
    assert not at.exception, at.exception
    assert "k_result" in at.session_state


def test_quantitative_frontier_button(fake_market):
    at = _click(_view("quantitative"), "Compute efficient frontier")
    assert not at.exception, at.exception
