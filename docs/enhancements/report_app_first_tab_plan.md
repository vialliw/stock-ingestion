# Revised plan — Enhanced Weekly Combined tab

Decisions locked in: **(1)** collapsed expander (chosen below), **(2)** sparkline in detail card only, **(3)** app-wide theme unchanged (no dark-mode/global `.streamlit/config.toml` change — all tabs keep the current default theme; only per-chart heights/titles/legends are fixed).

> **Revision (2026-12-20, Devin orchestrator review — approved by user):**
>
> - **Display table keeps numeric dtypes.** The v1 spec formatted numbers
>   into strings (`+23.96%`, `$19.15B`), which would make `st.dataframe`
>   column sorting lexical and wrong — and the requirements explicitly
>   demand sortable columns. Instead `build_enhanced_display_df` keeps
>   numeric dtypes and a `pandas.Styler` supplies display formatting
>   (`$19.15B` abbreviations, signed pct), regime text colors, and
>   pct/rvol conditional colors — Streamlit renders Styler text
>   formatting/colors/weights but not `Styler.bar` data bars, and
>   sorting still uses the underlying numeric values. Metric-explainer
>   `?` tooltips degrade to a short caption legend + the interpretation
>   guide (`column_config` help is unreliable combined with Styler).
> - **"Total Screened" KPI counts the raw df** (the screened universe);
>   the other four KPIs follow the active filters.
> - **Row selection is bounds-checked** against the filtered df; a stale
>   selection index (filter changed since last rerun) falls back to the
>   "Select a row" empty state instead of retargeting another ticker.
> - **Descoped from the requirements brainstorm** (explicit, not lost):
>   in-table sparkline column (locked decision 2), click-a-chart-bar to
>   open detail (table row selection only), "Pin to Watchlist" checkbox
>   column, dark/global theme (locked decision 3), top-2 callout (top 1).
> - Task IDs renamed **F12-T* → EWC-T***: `F12-T1` already denotes the
>   completed weekly_close/weekly_indicators persistence task.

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
| **EWC‑T1** | Add enhanced tab `Weekly — Combined (Enhanced)` in first position; legacy tab untouched. Tier‑1 presentation builders (KPIs, Styler formatting + column-config help, filters, 4 chart specs, callout, exports) + Tier‑2 selection/detail/sparkline. Params in **collapsed** expander with `wc2_*` keys | Focused suites, import-safety, loop gate |
| **EWC‑T2** | Parity verification: identical rows/tickers/order vs legacy for identical params; KPI spot-checks vs raw df; enhanced Excel value-identical to legacy; live side-by-side smoke | Full suite + **your explicit satisfaction** |
| **EWC‑T3** | Delete legacy tab **only after EWC‑T2 gate passes**: remove `_render_weekly_combined_tab`, its `st.tabs` entry, `wc_*` keys; enhanced tab drops the `(Enhanced)` suffix and keeps first position; update tab-order/label tests and docs | Full suite; `git grep` clean for legacy symbols |

**Deletion gate (EWC‑T2 → EWC‑T3):** your explicit go-ahead after confirming — same rows/order as legacy, KPIs match raw data, all charts render with thresholds/legends, detail sparkline works, exports match, no widget-key errors.

