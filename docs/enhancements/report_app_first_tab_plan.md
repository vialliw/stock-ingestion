# Revised plan — Enhanced Weekly Combined tab

Decisions locked in: **(1)** collapsed expander (chosen below), **(2)** sparkline in detail card only, **(3)** app-wide theme unchanged (no dark-mode/global `.streamlit/config.toml` change — all tabs keep the current default theme; only per-chart heights/titles/legends are fixed).

## 1. Collapsed expander vs sidebar — decision: **collapsed expander**

| | Collapsed expander (in-tab) | Sidebar |
|---|---|---|
| Space when idle | One ~40px-high strip, **only on the enhanced tab** | ~336px-wide column (21rem), **on every tab**, foreshortening all wide tables/charts |
| Space when open | Expands inline over content (user-controlled, temporary) | Still reserves the 336px column permanently |
| Correctness | Widgets live inside the tab they belong to | Streamlit executes *all* tab blocks on every rerun, so sidebar params would show even on the Deep Dive tab |

The expander occupies strictly less space where it matters (content width is the scarce resource for this dashboard) and has no cross-tab side effects. Sidebar rejected on both counts.

## 2. Final layout (unchanged from v1 except decisions locked)

```
[Header: Week Ending <max latest_week_end> · Lookback 30W · Liquidity Top 50]
[KPI strip: Total Screened | Regime Split | Avg Pct Change | Total $ Volume | Top Performer]
[Parameters expander — collapsed by default, wc2_* keys]
[Regime filter + ticker search ......... Strong-Acceleration callout]
[Table (formatted, sortable, row-select) | Detail card (stats + 30W sparkline)]
[RVOL bar by regime + 1.80/2.50 threshold lines | Regime donut]
[Quadrant scatter | Latest-vs-Avg volume grouped bars]
[Excel · CSV · Copy tickers]  [Interpretation guide]
```

- **Sparkline:** detail card only (selected ticker, `build_weekly_history_sql(ticker, weeks=30)` via the existing cached Flight fetch). No in-table sparkline column.
- **Theme:** unchanged app-wide. Charts get fixed heights, titles, axis labels, legends; KPI callouts use standard Streamlit components.

## 3. Tasks (unchanged structure, decisions folded in)

| Task | Scope | Gate |
|---|---|---|
| **F12‑T1** | Add enhanced tab `Weekly — Combined (Enhanced)` in first position; legacy tab untouched. Tier‑1 presentation builders (KPIs, column-config formatting/help, filters, 4 chart specs, callout, exports) + Tier‑2 selection/detail/sparkline. Params in **collapsed** expander with `wc2_*` keys | Focused suites, import-safety, loop gate |
| **F12‑T2** | Parity verification: identical rows/tickers/order vs legacy for identical params; KPI spot-checks vs raw df; enhanced Excel value-identical to legacy; live side-by-side smoke | Full suite + **your explicit satisfaction** |
| **F12‑T3** | Delete legacy tab **only after F12‑T2 gate passes**: remove `_render_weekly_combined_tab`, its `st.tabs` entry, `wc_*` keys; enhanced tab drops the `(Enhanced)` suffix and keeps first position; update tab-order/label tests and docs | Full suite; `git grep` clean for legacy symbols |

**Deletion gate (F12‑T2 → F12‑T3):** your explicit go-ahead after confirming — same rows/order as legacy, KPIs match raw data, all charts render with thresholds/legends, detail sparkline works, exports match, no widget-key errors.

