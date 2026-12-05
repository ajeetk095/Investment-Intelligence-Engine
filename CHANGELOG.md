# Changelog

## 2.0.1: Simulation Lab and live-data fixes
- **Failed ticker zeroed the dataset:** one empty Yahoo column made `compute_returns` return 0 rows, breaking every page. `fetch_prices` now names
  unusable tickers (strict) or drops and reports them (`allow_missing`, used by the 20-stock universe); short gaps / a partial last bar are
  forward-filled so the newest day is kept.
- **Risk-free rate looked static:** the Lab defaulted to a fixed 4% and, once set, never followed FRED again. All pages now default to the live
  FRED 10y yield (4% fallback) until the user types their own value; an explicit 0% is now respected (`rf or 0.04` bug).
- **Results looked static:** every simulation used a fixed seed, so a shock only rescaled one identical curve. Seed 0 now means a fresh draw each run;
  the seed used is shown, and entering one makes a run reproducible.
- **Stale answers were invisible:** results now carry the data window, latest price date, settings and a refresh epoch; if any change, the page
  flags the result as stale. Results show compute time, seed and data-through date.
- **MVO vs 1/N used only fixed 2022-2024 history:** added a live "latest 3 years (2y train / 1y test)" window (default) alongside the original.
- Data status line on the Lab and Market Overview: latest price row, download time, on-page Refresh button, quality warnings, per-ticker coverage.
- Tests: 47 -> 59 (data-layer and Simulation Lab regressions).

## 2.0.0: full-stack refactor and UI/UX redesign
**Structure:** `src/` + `pages/` replaced by `core/` (pure engine), `services/` (data, cached analytics, contact), `ui/` (design system) and
`views/` (pages); `st.navigation` router; no more `sys.path` hacks; runtime vs dev requirements split; CI (ruff + pytest) added.
**UI/UX:** navigation-only sidebar; every page owns a "Data & settings" panel; Overview redesigned as a dashboard (no controls); new global
header/footer; token-based stylesheet; focus rings, skip link, breadcrumbs, reduced-motion support; consistent empty/error states.
**New:** Simulation Lab page (what-if sandbox, MVO vs 1/N study, Kelly lab) - the MVO/Kelly engines had no UI before.
**Fixes:**
- Risk page passed daily returns to `max_drawdown` (expects cumulative) so all drawdowns were wrong.
- MVO vs 1/N: the 1/N return was understated by ~250/k; both legs now share `period_return`. Re-run any earlier results.
- Predictive page ignored its portfolio selector; it now uses the real 20%-cap max-Sharpe weights.
- Investor Insights showed generic guidance; it now receives the real optimisation results.
- Kelly path simulation was O(n^2) (DataFrame concat per day); now ~50x faster with identical output.
- Contact form no longer reveals secret key names or server errors; adds length limits and a 60 s cooldown; tokenised hotlinked photo removed.
**Performance:** one shared 15-minute price cache (was 60 s on every page); live brief polling removed; heavy ML model and optimisations cached;
PDF/notebook previews load on demand.
**Tests:** 27 -> 47, all offline (synthetic-price fixture), incl. regression tests for each fix.
