"""Simulation Lab behaviour: live defaults, fresh randomness, stale-result flags, resilient universe loading."""
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


def _lab() -> AppTest:
    return AppTest.from_file(str(ROOT / "views" / "simulation.py"), default_timeout=180).run()


def _click(at, label):
    for b in at.button:
        if label in b.label:
            return b.click().run()
    raise AssertionError(label)


def _texts(at):
    return " ".join([m.value for m in at.markdown] + [c.value for c in at.caption] + [w.value for w in at.warning])


def test_rf_defaults_to_live_fred_and_follows_it(fake_market, monkeypatch):
    from services import data_sources as ds

    at = _lab()
    assert at.number_input(key="sim_rf").value == 0.043
    monkeypatch.setattr(ds, "live_risk_free_rate", lambda: (0.051, "2026-12-04"))
    st.cache_data.clear()
    assert at.run().number_input(key="sim_rf").value == 0.051, "default must follow the live rate until the user overrides it"


def test_user_rf_override_wins_and_zero_is_respected(fake_market):
    at = _lab()
    at.number_input(key="sim_rf").set_value(0.0).run()
    assert at.session_state["rf"] == 0.0 and at.session_state["rf_user"] is True
    assert "Risk-free rate used: 0.00%" in _texts(at)


def test_each_run_uses_a_fresh_seed_unless_fixed(fake_market):
    at = _click(_lab(), "Run what-if")
    first = at.session_state["sb_result"]
    second = _click(at, "Run what-if").session_state["sb_result"]
    assert first["seed"] != second["seed"] and not np.allclose(first["median"], second["median"])
    at.number_input(key="sb_seed").set_value(7).run()
    a = _click(at, "Run what-if").session_state["sb_result"]["median"]
    b = _click(at, "Run what-if").session_state["sb_result"]["median"]
    assert np.allclose(a, b), "a fixed seed must be reproducible"


def test_shock_is_not_a_pure_rescale_of_one_curve(fake_market):
    at = _lab()
    at.slider(key="sb_shock").set_value(0).run()
    m0 = _click(at, "Run what-if").session_state["sb_result"]["median"][-1]
    at.slider(key="sb_shock").set_value(-10).run()
    m1 = _click(at, "Run what-if").session_state["sb_result"]["median"][-1]
    assert abs(m1 / m0 - 0.9) > 1e-6


def test_result_is_flagged_stale_when_settings_or_data_change(fake_market):
    at = _click(_lab(), "Run what-if")
    assert "changed since this result" not in _texts(at)
    at.slider(key="sb_horizon").set_value(120).run()
    assert "changed since this result" in _texts(at)
    at = _click(at, "Run what-if")
    assert "changed since this result" not in _texts(at)
    at.session_state["data_epoch"] = 1  # what the Refresh button does
    assert "changed since this result" in _texts(at.run())


def test_data_view_change_flags_stale(fake_market):
    at = _click(_lab(), "Run Kelly lab")
    at.radio(key="sim_data_view").set_value("Original GWP2 study window").run()
    assert "changed since this result" in _texts(at)


def test_mvo_study_defaults_to_live_window_and_survives_a_dead_ticker(monkeypatch):
    from services import data_sources as ds

    def flaky(tickers, start, end, retries=3, allow_missing=False, **kw):
        idx = pd.bdate_range(start, min(pd.Timestamp(end), pd.Timestamp.today().normalize()))
        cols = {t: 100 * np.cumprod(1 + np.random.default_rng(zlib.crc32(t.encode())).normal(0.0005, 0.015, len(idx))) for t in tickers if t != "BA"}
        df = pd.DataFrame(cols, index=idx)
        df.attrs["missing"] = ["BA"] if "BA" in tickers else []
        return df

    monkeypatch.setattr(ds, "fetch_prices", flaky)
    monkeypatch.setattr(ds, "live_risk_free_rate", lambda: (0.043, "2026-12-01"))
    st.cache_data.clear()
    at = _lab()
    assert at.radio(key="mvo_mode").value.startswith("Live")
    at.select_slider(key="mvo_n").set_value(100).run()
    at = _click(at, "Run MVO vs 1/N")
    assert not at.exception, at.exception
    assert "Dropped 1 ticker" in _texts(at) and "BA" in _texts(at)
    assert at.session_state["mvo_result"]["n_assets"] == 19
    st.cache_data.clear()
