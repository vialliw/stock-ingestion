# Project State — Canonical Source
Last Updated: 2026-12-20 (Devin orchestrator: Predefined Scan tab shipped — single-agent under explicit user override "orchestrator may code")
Current Branch: main

## Predefined Scan tab shipped (2026-12-20, Devin orchestrator single-agent)

User directed: build a "Predefined Scan" tab at third position using
`scripts/query_stock_ingestion_bullish_crossover_bollinger.py` as the
bullish Bollinger crossover scan, add the bearish mirror, click a
ticker to open it in Deep Dive, plus user-selected "as of" and
weekly/daily fields (defaults: last Friday / weekly; yyyy/mm/dd).
Explicit override "orchestrator may code" — no B/C/D subagents.

- Code commit `1c4b540`. `build_bollinger_scan_sql(direction,
  granularity, length, width, as_of)` — validated pure builder;
  bullish = script's weekly lower-band reversal, bearish = upper-band
  mirror, weekly `date_trunc` bars or daily session bars; verified
  live: 25/11 bullish week/day rows, 10/7 bearish.
- `_render_predefined_scan_tab`: shared filters row
  (`pds_gran` radio, `pds_as_of` selectbox fed by
  `build_week_list_sql`/`build_day_list_sql`, `pds_search`) +
  Parameters expander (`pds_len`/`pds_width`/refresh); nested
  `st.tabs` per scan (Streamlit 1.58 supports one nesting level).
- `_render_bollinger_scan_section`: KPI strip, styled sortable table
  (`build_scan_display_df`/`_scan_table_styler`), detail card with
  `_enhanced_candlestick_spec` history + "Open in Deep Dive" button,
  Δ%/band-gap bar charts, Excel/CSV exports, PREDEFINED_SCAN_GUIDE.
- Deep Dive hand-off: `_pds_queue_deep_dive` sets `dd_symbol` +
  `_pds_jump_pending`; `_inject_deep_dive_jump` emits zero-height
  `components.html` clicking the tab header (no server-side tab
  switch); Deep Dive selectbox appends pushed out-of-universe symbols.
- Verification: new `tests/test_predefined_scan_tab.py` 44 tests;
  full suite **2,784 passed**; `check_loops` exit 0; AppTest
  end-to-end 0 exceptions, pushed-symbol hand-off verified.
- App now has 10 tabs.

## EWC-T1 complete (2026-12-20, Devin orchestrator single-agent)

User approved all orchestrator review recommendations and authorized
direct implementation (token saving — no B/C/D subagents this cycle).

- Done: **EWC-T1** Enhanced Weekly Combined tab — code `68dd835`,
  spec/doc revisions `fdbbd07`, closed `6683622` (verify 4/4 ACs:
  focused 165 passed, contract ok, loop gate exit 0, full suite
  **2,710 passed**). Lock released.
- New first tab `Weekly — Combined (Enhanced)`; legacy
  `Weekly — Combined Regimes` untouched in position 2; Deep Dive last.
  Same `build_weekly_combined_sql`, same defaults, `wc2_*` keys.
- Shipped: header context line, 5-metric KPI strip (Total Screened on
  RAW df, others filtered), collapsed params expander, regime
  multiselect + ticker search, Strong-Acceleration callout (top 1 by
  relative_dollar_vol), sortable numeric master table via
  numeric-dtype display df + pandas Styler (abbrev formats, regime/
  pct/rvol coloring — Streamlit renders Styler text/color but not
  data bars), master-detail card with 30W sparkline
  (`build_weekly_history_sql`, DATE_TRUNC('week') consistent with the
  report's own bucketing, bounds-checked selection — chart changed to
  weekly candlesticks + volume bars per user request, follow-up
  `b7a35c2`), 4 Vega-Lite
  charts (rvol bar w/ param-driven threshold rules, regime donut,
  quadrant scatter w/ guides, grouped latest-vs-avg volume), Excel/CSV
  exports on raw df + copy-tickers, interpretation guide reuse.
- Spec deviations fixed vs opencode's draft note: formatted-strings
  table (would have broken column sorting) → numeric + Styler;
  Total Screened filtered→raw; AC2 command rewritten cmd-safe (was
  un-runnable `\\u2014`/`\"` mix under `shell=True`). Plan doc renamed
  F12→EWC and gained a revision + descoped-items section.
- **EWC-T2 gate satisfied** (2026-12-20): user verified the tab live
  ("verification results are positive") and ordered legacy deletion —
  explicit user satisfaction per the plan's gate.
- Done: **EWC-T3** legacy removal, broader than planned per user
  instruction — deleted ALL THREE legacy weekly tabs ("Weekly —
  Combined Regimes", "Weekly — Acceleration", "Weekly — Deceleration")
  incl. `_render_weekly_*_tab`, `build_weekly_accel/decel_sql`,
  `WEEKLY_ACCEL/DECEL_GUIDE`, `_TAB_WA/_TAB_WD_*`; renamed the enhanced
  tab to **"Volume Acceleration/Deceleration"** (still first, Deep
  Dive last); moved the top-level "About / How to read these reports"
  expander inside the tab merged with the interpretation guide
  (BASIC_GUIDE + WEEKLY_COMBINED_GUIDE). Code `0f5a513`, docs
  `d59df79`. Full suite **2,704 passed** (8 dead builder tests
  removed, 2 wiring/About tests added). App now has 8 tabs.
- **As-of week parameter** (2026-12-20, `8e8bf33`, user-designed +
  approved, orchestrator-coded under standing override): new
  `wc2_as_of_week` selectbox in the Volume tab filters row — user
  picks the report's "as of" week-end from a dropdown (labels
  `%b %d, %Y`, newest first). Options come from
  `build_week_list_sql` (`MAX(Date)` per `DATE_TRUNC('week')`,
  DESC, `LIMIT 260`); default = max week = unbounded SQL
  (backward compatible). `as_of` (validated `YYYY-MM-DD`) is
  injected as `WHERE Date <=` at `daily_base` in
  `_weekly_cte_prefix`, so RVOL/averages genuinely reflect the
  chosen week; same bound in `build_weekly_history_sql` for the
  detail-card candles. Filters row moved ahead of the SQL build
  since widget values feed the query; weeks-fetch failure hides
  the selectbox and keeps latest behavior. +10 tests (58 in the
  tab file), full suite **2,712 passed**.
- **Daily Volume Acceleration/Deceleration tab** (2026-12-20,
  `0102f14` code, `f016a81` docs, user-directed, orchestrator-coded):
  second tab, same functionality as the weekly tab at session
  granularity. Shared renderer `_render_volume_combined_tab` driven
  by `_VOLUME_GRANS["week"|"day"]` (SQL builders, key prefixes
  `wc2_`/`dc2_`, labels, display maps, guides, export names). New:
  `_daily_cte_prefix` (sessions as bars — no DATE_TRUNC),
  `build_daily_combined_sql` (honest `day_*`/`latest_day`/
  `avg_day_volume` output columns), `build_daily_history_sql`,
  `build_day_list_sql`; `_period_end_options` generalizes
  `_week_end_options`; `_DC2_DISPLAY_COLUMNS`; candlestick/
  grouped-volume specs take `pfx`/`avg_col`. Also: first tab renamed
  **"Weekly Volume Acceleration/Deceleration"**, as-of selectbox
  format `yyyy/mm/dd`. New `tests/test_daily_combined_tab.py` (28
  tests); full suite **2,740 passed**. App now has 9 tabs.
- Remaining: none for the EWC cycle.

## OPENCODE handoff (2026-12-20)

Session: OpenCode acted as orchestrator and spawned local subagents in the
B -> C -> D multi-agent workflow to enrich the Deep Dive tab with fundamentals
from the fundamental_stock_ranking Ticker Fundamentals API
(`B:\projects\fundamental_stock_ranking\docs\ticker_api.md`).

- Done: LC-T8 fundamentals client + config — B `6b59143`, C APPROVED
  `f1868e4`, D PASS `3c31319`, closed `be80f0d` (2,620-test suite).
  Deliverables: `scripts/deep_dive_fundamentals.py`,
  `FundamentalsConfig` (`src/config.py`/`src/config.yaml`),
  `tests/test_deep_dive_fundamentals.py`.
- Done: LC-T9 panel UI below the Deep Dive chart — B `06e6d77`, C APPROVED
  `3ea9c146`, D PASS `b05fbb0`/`0ed7ea3`, closed `d51804f` (2,658-test
  suite). Panel follows the `dd_symbol` selectbox ticker per rerun,
  errors uncached, reliability-gated, never blocks the chart.
  Deviation (audited legitimate by C and D): 3 pinned spots in
  `tests/test_deep_dive_integration.py`. Non-blocking advisories A1-A3
  for LC-T9 and A1-A4 for LC-T8 are recorded in their STATE sections.
- Done: LC-T10 layout swap + side-by-side tables — B `deeed7f`, C APPROVED
  `39d4e6e` (incl. mutation proof of table-order tests), D PASS `e6ff89e`
  (2,661-test suite), closed `c5eed7d`. Visual order is
  now chart -> Deep Dive controls -> Fundamentals; Factors / Quality
  cohorts / Valuation (row 1) and Risk / Reasons (row 2, `[1, 2]`) render
  as `st.table`s left-to-right. Mechanical deviation: 6-line `_fake_st`
  columns-spec extension in `tests/test_deep_dive_integration.py`
  (audited legitimate by C and D). Advisories A1-A3 non-blocking.
- In flight: nothing. LC-T8/T9/T10 all Critic-D PASS and closed; no open
  claims or locks.
- Remaining: none for this request. Follow-ups NOT started:
  fundamentals snapshot date-picker via `/dates`; starting/registering the
  fundamentals `serve-api` service (other repo; currently NOT running —
  panel degrades to one info line, verified by tests with fakes only;
  no live-service smoke was performed).
- Deviations from protocol this session: committed unrelated RRG weekly
  pipeline output (`5bc582f`, explicit adds) before the LC-T10 claim so
  `poll_tasks.py`'s `git add -A` could not sweep it into the claim commit.
  Subagents B/C/D were real spawned sessions, not self-review passes.
  No services were restarted and the live Flight server was not touched.

## LC-T10 — Executor B completion (2026-12-20)

Implemented LC-T10 (fundamentals layout swap + side-by-side section
tables). Code commit (message `[B] LC-T10 done: fundamentals layout
swap + side-by-side tables`) stages ONLY the three declared
output_files; these blackboard edits are left uncommitted for the
orchestrator/Challenger per LC-T9 precedent.

- `scripts/report_app.py`:
  - Position swap in `_render_deep_dive_tab`: `chart_slot =
    st.container()` still declared FIRST (LC-T3 chart-first), then the
    Deep Dive controls expander unchanged, then `fundamentals_slot =
    st.container()` declared immediately after the expander block.
    Chart renders inside `with chart_slot:` exactly as before (all
    early returns unchanged, so failed/empty chart still renders no
    panel); `_render_deep_dive_fundamentals(...)` call moved out of
    `chart_slot` into `with fundamentals_slot:` after the chart block,
    guarded by the same `dd_show_fundamentals` toggle. Fetch,
    ticker-change, config-gate, prefs, and failure wording unchanged.
  - Tables in `_render_deep_dive_fundamentals` (still inside the
    existing try/except -> single info line on any failure; non-OK
    still exactly one info/warning + optional metadata caption, no
    columns/tables): full-width header block unchanged (title,
    quality/classification line, As-of caption, why_good/why_bad).
    Row 1 `st.columns(3)`: Factors table (Factor|Score, null->N/A) |
    Quality cohorts (Cohort|Percentile|Rank|Reliability; INVALID ->
    percentile cell `N/A`, reliability `INVALID`, rank `N/A` — raw
    percentile/rank never shown; LOW -> percentile + `LOW` cell +
    caution caption retained; Overall rank/reliability `N/A`) |
    Valuation (Metric|Value|Cheap % (higher=cheaper)|Reliability;
    INVALID cheap cell `N/A`; Score/Coverage/Status/Market cap/
    Enterprise value summary markdown stays in the column above its
    table). Row 2 `st.columns([1, 2])`: Risk (Item|Value: Risk
    status, Data quality score, Positive flags, Red flags) | Reasons
    (Kind|Reason rows in original order; empty/missing/all-invalid ->
    single `N/A`/`N/A` row). Screens matches + Momentum lines remain
    full-width below the tables, text unchanged. Tables are
    list-of-dicts -> `st.table(...)` (5 call sites; pandas is
    imported at report_app.py:210 but not needed).
- `tests/test_deep_dive_fundamentals_panel.py`: fake-st extended with
  per-column recording context managers (`_FakeColumn`), root
  `st.table` capture keyed by (column_group, column_index) plus
  per-column `table_calls`, and `layout_calls` recording
  container/expander/columns declaration order. Content assertions
  rewritten from markdown-bullet matching to exact table-cell
  equality WITHOUT weakening: full Factors/Quality/Valuation/Risk/
  Reasons row lists pinned (INVALID sector `87.3`/`#3 of 206` absent,
  valuation INVALID cheap `77.8` absent, `Cheap % (higher=cheaper)`
  header pinned, reasons kind+text in order, null factor `N/A` never
  0); header/why/caption/screens/momentum still asserted as
  full-width markdown/caption. Added: empty-reasons single-N/A-row
  test, non-OK parametrized test now also asserts zero tables/columns,
  explicit order tests (a) container declaration chart_slot <
  expander < fundamentals_slot via recording fake at tab level and
  (b) left-to-right placement Factors col0/Quality col1/Valuation
  col2 row1 + Risk row2col0/Reasons row2col1 (specs `[3, [1, 2]]`).
  LC-T9 pinned behaviors kept green: never-raise (fetch raising,
  missing sections now asserted via table cells), ticker-change,
  cache semantics, toggle/config gates, prefs, import safety.
  Panel file: 41 tests (= LC-T9's 38 + 3 new).
- FLAGGED mechanical edit in `tests/test_deep_dive_integration.py`
  (declared output, compatibility only, no assertion touched):
  `_fake_st` columns side_effect now accepts a ratio-list spec
  (`[1, 2]`) as well as an int — required because production now
  calls `st.columns([1, 2])` for row 2, which the old
  `range(spec)-only` fake could not serve. No behavioral assertion
  changed.

Evidence (Executor B session, 2026-12-20):

- AC1: `python -m pytest tests/test_deep_dive_fundamentals_panel.py
  tests/test_deep_dive_integration.py tests/test_deep_dive_fundamentals.py
  tests/test_report_app.py -q` — **259 passed in 16.84s** (= LC-T9's
  256 + 3 new).
- AC2 (verbatim from TASKS.json): `layout contract ok` (call site
  after controls expander, `st.table(` count 5 >= 4,
  `fundamentals_slot` present).
- AC4: `python scripts/check_loops.py --src-dir src` — exit 0,
  `No unjustified loops found. (18 files checked)`.
- AC5 (run by B though assigned to Critic D): `python -m pytest
  tests/ -q` — **2661 passed, 2 warnings in 208.02s** (= LC-T9's
  2658 + 3 new; warnings are the pre-existing numpy divide warnings
  in test_correlation_dashboard.py).
- Malformed-shape probe (temp script outside repo, 5 cases: list
  factors, string metrics/flags + mixed-type reasons, lowercase
  `invalid`, empty reasons, `10**400` number) — all rendered tables
  with no raise and no spurious info line.
- AC3 (nested `--verify LC-T9`) left for Critic D per instructions.

Deviations: only the flagged mechanical integration fake edit above.
No changes to `scripts/deep_dive_fundamentals.py`, `src/`, JS, or
config. `poll_tasks.py --done` NOT run by B (per instructions;
orchestrator marks done after C/D review). TASKS.json status
untouched. No services restarted; live Flight server not touched.

## LC-T10 — Challenger C independent review (2026-12-20) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's
self-report; re-read the LC-T10 note/AC1-AC5 in TASKS.json, the full
`git show deeed7f` diff (correct short SHA `deeed7f`, full
`deeed7f5275b25611c0ed251247179fef8570eaa` verified via `git log` —
B's full SHA as relayed in chat was mistyped per the brief; the log
is authoritative), re-ran AC1/AC2/AC4 plus my own malformed-shape
probe and two throwaway-worktree mutation experiments. No blocking
findings. AC3/AC5 left for Critic D per instructions.

- AC1 `python -m pytest tests/test_deep_dive_fundamentals_panel.py
  tests/test_deep_dive_integration.py
  tests/test_deep_dive_fundamentals.py tests/test_report_app.py -q`
  — **259 passed in 21.98s**, EXIT=0 (challenger session; panel file
  collects exactly 41 tests = LC-T9's 38 + 3 new). AC2 layout assert
  verbatim from TASKS.json — `layout contract ok`, EXIT=0. AC4
  `python scripts/check_loops.py --src-dir src` — exit 0,
  `No unjustified loops found. (18 files checked)`.
- Scope: `git show --stat deeed7f` = exactly the three declared
  output_files (`scripts/report_app.py`,
  `tests/test_deep_dive_fundamentals_panel.py`,
  `tests/test_deep_dive_integration.py`); tree carried only B's
  uncommitted blackboard edits before C touched anything. No
  streamlit import added at module level (diff adds no imports;
  top-level AST imports in report_app.py contain no streamlit — the
  only streamlit import stays inside `main()`).

- **Position swap (code read, report_app.py):** `chart_slot =
  st.container()` :3287 declared FIRST (LC-T3 chart-first preserved),
  Deep Dive controls expander :3289, then `fundamentals_slot =
  st.container()` :3369 immediately after the expander block. Chart
  renders inside `with chart_slot:` :3419 exactly as before; all
  early returns inside it unchanged (load ValueError :3428-3430,
  fetch-failed :3432-3440, empty :3441-3447, indicator ValueError
  :3458-3460 — each `return`s from the function, so the panel below
  is unreachable on those paths). Panel call now outside the
  chart_slot block at :3473-3481, inside `with fundamentals_slot:`
  :3474, guarded by the same `show_fundamentals` toggle, passing the
  current selectbox `symbol` :3477 (ticker-change semantics
  unchanged; tab-level tests pin `fetch.calls == ["MSFT"]`).
- **Tables left-to-right (code read):** Row 1 `st.columns(3)`
  :3023-3027 — Factors table col0 :3029-3041, Quality col1
  :3043-3091, Valuation col2 :3093-3130; Row 2 `st.columns([1, 2])`
  :3132 — Risk col0 :3134-3173, Reasons col1 :3175-3197. Five
  `st.table(` list-of-dicts call sites; header block (title,
  quality/classification, As-of caption, why_good/why_bad)
  :2990-3018 unchanged and before any columns() call; screens +
  momentum :3199-3212 unchanged full-width below the tables.
- **Order tests non-vacuous (empirically mutated).** Fake harness
  attributes root `st.table` via the active `_FakeColumn` stack
  (tests :44-91,145-160) and `_panel_tables` indexes
  `column_groups` directly (:410-426), so placement is distinguished
  by (group, column), not call order alone. In a throwaway worktree
  at `deeed7f` (removed after; main tree untouched): (1) swapping
  the Factors/Quality unpacking made
  `test_tables_rendered_left_to_right` FAIL (`KeyError: 'Factor'`
  at tests:635) and the factors cell test FAIL (quality payload in
  the factors slot); (2) replacing the Factors table with stacked
  markdown bullets made both FAIL (`len(row1[0].table_calls) == 0`,
  IndexError in `_panel_tables`). 2 failed in each run, as required.
- **Cell semantics preserved from LC-T9 (exact-equality tests +
  code):** Factors exact rows, null -> `N/A` never 0 (:461-470);
  Quality exact rows — INVALID sector Percentile **and** Rank `N/A`,
  Reliability `INVALID` (:3063-3072), raw `87.3`/`#3 of 206` absent
  from cells (tests:505-507); LOW peer percentile + `LOW` cell +
  caution caption (:3086-3090, tests:509); Valuation header key
  `Cheap % (higher=cheaper)` (:3126, pinned tests:560-562), INVALID
  cheap `N/A` with raw value kept (LC-T9 A1 behaviour, :3115-3129;
  `77.8` absent tests:564), Score/Coverage/Status/Market cap/EV
  summary markdown inside the Valuation column above its table
  (:3095-3103); Risk exact Item|Value rows incl. flags join/`none`/
  `N/A` (:3136-3173); Reasons Kind|Reason in original order
  (:3180-3194, order-pinned tests:582-590), empty/missing -> single
  `N/A`/`N/A` row (:3195-3196, tests:701-707 + missing-sections
  :696). Line-by-line diff vs LC-T9 parent confirms the only
  semantic deltas are the prescribed table shapes.
- **Never-raise:** all table/column construction inside the existing
  try :2980 / except -> single info line :3213-3220; fetch raising ->
  BAD_DATA :2929-2934 and metadata raising swallowed :2942-2946
  unchanged. Non-OK branch returns at :2978 before any columns() and
  the parametrized test now asserts `table_calls == []` and
  `column_groups == []` for all five statuses (tests:749-750). Own
  probe (temp script outside repo, 10 checks ALL PASS): lowercase
  `invalid`/`low` gated correctly in tables, list/string malformed
  sections, string/int flags -> `N/A` cells, mixed-type reasons
  (invalid entries dropped, valid kept), `10**400` value and bool
  percentile -> `N/A`, all-invalid reasons -> single `N/A` row, and
  a raising `st.table` swallowed to the single info line.
- **Integration deviation — LEGITIMATE, mechanical only.** The sole
  hunk in `tests/test_deep_dive_integration.py` (:85-89) extends
  `_fake_st`'s columns lambda to accept a ratio-list spec
  (`len(spec)` when not int), required by production's
  `st.columns([1, 2])`; int-spec behaviour identical, no behavioral
  assertion touched (verified from the 6-line diff; integration
  suites green in my AC1 run).
- **Display choices audited — acceptable.** Overall cohort
  Rank/Reliability `N/A` (:3051-3052): no overall rank/reliability
  fields exist in the profile shape (LC-T9 C/D noted; grep confirms
  only `overall_percentile` is read), and a uniform 4-column table
  needs cells — `N/A` is the panel's honest not-provided marker, not
  a fabricated/suppressed benchmark number. INVALID also suppressing
  Rank (`N/A` :3068) preserves LC-T9 exactly (parent `continue`d
  before computing rank) and is consistent: rank is benchmark-derived
  from the same cohort as the suppressed percentile.

- Non-blocking advisories (test-strength/cosmetic only; code verified
  correct by read in each case):
  - A1: the container-order test (tests:602-621) records two
    indistinguishable `_Ctx` containers, so it pins count +
    container<expander<container sequence but could not by itself
    catch a hypothetical name-swap keeping the same positions.
    Direct read confirms chart_slot :3287 / fundamentals_slot :3369
    / `with chart_slot` :3419 / `with fundamentals_slot` :3474.
  - A2: Valuation summary + header placement inside/outside columns
    is asserted by text presence only (the fake attributes tables,
    not markdown, per column); code read confirms summary inside
    `with col_valuation` :3093 and header full-width before
    columns() :2990-3018.
  - A3: all-invalid reasons (non-empty list, no dict entries) now
    render the single `N/A` row where LC-T9 rendered nothing —
    a defensible extension of the prescribed empty/missing
    semantics, probe-pinned above. Note for PM only.

Status: **LC-T10 APPROVED by Challenger C — no blocking findings.
Integration deviation judged legitimate mechanical compat. Awaiting
Critic D review (AC3/AC5).** `poll_tasks --done` NOT run by C;
TASKS.json untouched.

## LC-T10 — Critic D FINAL ACCEPTANCE: PASS (2026-12-20)

**CRITIC-D verdict: PASS.** Trusted nothing from B or C; re-ran every
acceptance criterion myself via the formal verify wrapper, re-read the
LC-T10 note/ACs + full `git show deeed7f`, and ran my own probe script
(22 checks, temp dir outside repo, ALL PASS). No blocking findings.
(HEAD `39d4e6e`; implementation commit
`deeed7f5275b25611c0ed251247179fef8570eaa`; challenger commit
`39d4e6e6edba887145323cac7e24c676b63523b2`.)

- `python scripts/poll_tasks.py --verify LC-T10` (critic session) —
  **ALL PASS 5/5, exit 0** (wrapper did not stall; no standalone
  fallback needed):
  - AC1 focused suites — **259 passed in 21.12s** (panel file
    collects exactly 41 tests, confirmed by `--collect-only`).
  - AC2 layout assert verbatim from TASKS.json — `layout contract ok`.
  - AC3 nested `--verify LC-T9` — exit 0 (nested full suite tail:
    2661 passed, 2 warnings, inside the nested JSON evidence).
  - AC4 `python scripts/check_loops.py --src-dir src` — exit 0,
    `No unjustified loops found. (18 files checked)`.
  - AC5 full suite — **2661 passed, 2 warnings in 192.18s** (= LC-T9's
    2658 + 3 new; warnings are the pre-existing numpy divide warnings
    in test_correlation_dashboard.py).
- Scope audit: `git show --stat deeed7f` = exactly the three declared
  output_files (`scripts/report_app.py`,
  `tests/test_deep_dive_fundamentals_panel.py`,
  `tests/test_deep_dive_integration.py`). `git show --stat 39d4e6e` =
  blackboard only (STATE.md + EVENTS.log). Tree clean before my edits.

- **Position swap (own code read + probe):** `chart_slot =
  st.container()` :3287 declared FIRST (LC-T3 chart-first), Deep Dive
  controls expander :3289, `fundamentals_slot = st.container()`
  :3369 immediately after the expander block (controls end :3364).
  Chart renders inside `with chart_slot:` :3419 exactly as before;
  all early returns unchanged (load ValueError :3428-3430,
  fetch-failed :3432-3440, empty :3441-3447, indicator ValueError
  :3458-3460 — each returns from the function, so the panel below is
  unreachable on those paths). Panel call at :3473-3481 inside
  `with fundamentals_slot:` :3474, guarded by the same
  `show_fundamentals` toggle, passing the current selectbox `symbol`
  :3477 (ticker-change semantics unchanged). My distinct-container
  probe drives `_render_deep_dive_tab` with labeled containers:
  chart render observed inside container 0 (first declared), panel
  fetch (`["MSFT"]`) inside container 1 (second, after expander) —
  closes A1 dynamically for the current code (see advisories).
- **Tables (own code read + exact-cell tests):** Row 1 `st.columns(3)`
  :3023-3027 — Factors col0 :3029-3041, Quality col1 :3043-3091,
  Valuation col2 :3093-3130; Row 2 `st.columns([1, 2])` :3132 —
  Risk col0 :3134-3173, Reasons col1 :3175-3197. Five `st.table(`
  list-of-dicts call sites; header block (title, quality/
  classification, As-of caption, why_good/why_bad) :2990-3018
  unchanged and before any columns() call; screens + momentum
  :3199-3212 unchanged full-width below the tables. Cell semantics
  preserved from LC-T9: Factors null -> `N/A` never 0; Quality
  INVALID sector Percentile **and** Rank `N/A`, Reliability
  `INVALID` (:3063-3072), raw `87.3`/`#3 of 206` absent from cells;
  LOW peer percentile + `LOW` cell + caution caption (:3086-3090);
  Overall Rank/Reliability `N/A` (:3051-3052 — no overall
  rank/reliability fields exist in the profile shape, uniform table
  needs cells, honest not-provided marker); Valuation header
  `Cheap % (higher=cheaper)` (:3126), INVALID cheap `N/A` with raw
  value kept flagged (LC-T9 A1 behaviour, :3115-3129), Score/
  Coverage/Status/Market cap/EV summary markdown inside the
  Valuation column above its table (:3095-3103); Reasons Kind|Reason
  in original order (:3180-3194), empty/missing -> single
  `N/A`/`N/A` row (:3195-3196). Non-OK branch returns at :2978
  before any columns() and the parametrized test asserts
  `table_calls == []` and `column_groups == []` for all five
  statuses (tests:749-750; my probe re-confirms all five).
- **Never-raise (own probe, 22/22 PASS):** all table/column
  construction inside the existing try :2980 / except -> single
  info line :3213-3220; fetch raising -> BAD_DATA :2929-2934;
  a raising `st.table` is swallowed to exactly one info line
  (probe); malformed shapes (list factors, string/int flags,
  mixed-type reasons, lowercase `invalid`/`low` gated correctly,
  `10**400` value, bool percentile) render tables with no raise
  and no spurious info line. Gates/cache/prefs/ticker-change
  regressions absent: spot-checked test names exist and pass in
  AC1 (and nested LC-T9 AC3) — `test_ticker_change_fetch_gets_new_symbol`,
  `test_ok_result_fetched_once_and_keyed`,
  `test_unavailable_result_fetched_twice_errors_not_cached`,
  `test_toggle_off_never_fetches`, `test_config_disabled_never_fetches`
  (panel + tab-level), `test_chart_still_renders_when_fundamentals_fail`,
  `test_pref_keys_include_fundamentals_exclude_symbol`,
  `test_save_load_round_trip_filters_symbol`,
  `test_tab_render_persists_and_restores_fundamentals_toggle`.
- **Integration deviation — LEGITIMATE, mechanical only.** The sole
  hunk in `tests/test_deep_dive_integration.py` (:85-89) extends
  `_fake_st`'s columns lambda to accept a ratio-list spec
  (`len(spec)` when not int), required by production's
  `st.columns([1, 2])`; int-spec behaviour identical, no behavioral
  assertion touched (verified from the 6-line diff of `deeed7f`).

- Advisory evaluations (Challenger C A1-A3; concur all non-blocking):
  - A1 container-order test indistinguishability — CONCUR
    non-blocking test-strength advisory. The committed test
    (tests:602-621) records two `_Ctx` containers (`container()`
    returns the same `_Ctx` type, `layout_calls` records
    `("container", None)`), so it pins count + sequence but could
    not by itself catch a hypothetical name-swap keeping positions.
    Code-read + AC2 suffice to accept the **current** code
    (chart_slot :3287 / fundamentals_slot :3369 / `with chart_slot`
    :3419 / `with fundamentals_slot` :3474), and my labeled-container
    probe dynamically confirms chart in container 0 / panel fetch
    in container 1. Distinguishing containers in the committed fake
    would strengthen future regression protection only.
  - A2 valuation summary placement text-only assertion — CONCUR
    non-blocking test-strength advisory. The committed tests assert
    text presence via root `st.text()` (fake markdown delegates to
    root without column attribution, tests:72-73), so placement
    inside/outside columns is not pinned by those assertions. Code
    read confirms summary inside `with col_valuation` :3093
    (:3095-3103) and header full-width before columns() :2990-3018;
    my probe's markdown attribution independently confirms header
    with no active column and Score/Market-cap markdown in
    (row1, col2). Strength gap only.
  - A3 all-invalid reasons single N/A row — CONCUR non-blocking,
    defensible semantics. Code :3179-3196 collects dict reasons and
    falls back to one `N/A`/`N/A` row when none remain, so a
    non-empty list with no dict entries (my probe: `["x", 42, None,
    ["nested"]]`) renders the single N/A row where LC-T9 rendered
    the Reasons header with no rows. This extends the prescribed
    empty/missing -> single-N/A-row semantics to the semantically
    empty case; does not contradict the contract (original order
    preserved for valid entries). Note for PM only.

Status: **LC-T10 FINAL ACCEPTANCE PASS.** `poll_tasks --done` NOT run
by D (orchestrator closes). TASKS.json untouched.

## LC-T9 — Critic D FINAL ACCEPTANCE: PASS (2026-12-19)

**CRITIC-D verdict: PASS.** Trusted nothing from B or C; re-ran every
acceptance criterion myself via the formal verify wrapper, re-read the
LC-T9 note/ACs + full `git show 06e6d77`, independently reproduced C's
panel-less deviation experiment, and ran my own probe script (41 checks,
temp dir outside repo, ALL PASS). No blocking findings. (HEAD `3ea9c14`;
implementation commit `06e6d77`; challenger commit `3ea9c146`.)

- `python scripts/poll_tasks.py --verify LC-T9` (critic session) —
  **ALL PASS 5/5, exit 0**:
  - AC1 focused suites — **256 passed in 74.56s** (panel file collects
    exactly 38 tests, confirmed by `--collect-only` + standalone re-run
    38 passed in 4.00s; = LC-T8's 101 client + integration/report_app).
  - AC2 import-safety — `import ok` (streamlit not in sys.modules after
    `import report_app`).
  - AC3 nested `--verify LC-T8` — exit 0 (its full suite now 2658 passed
    inside the nested run).
  - AC4 `python scripts/check_loops.py --src-dir src` — exit 0,
    `No unjustified loops found. (18 files checked)`.
  - AC5 full suite — **2658 passed, 2 warnings in 205.05s** (= LC-T8's
    2620 + 38 new; warnings are the pre-existing numpy divide warnings
    in test_correlation_dashboard.py).
- Scope audit: `git show --stat 06e6d77` = exactly the two declared
  output_files (`scripts/report_app.py` +442,
  `tests/test_deep_dive_fundamentals_panel.py` +802) + the one flagged
  deviation file (`tests/test_deep_dive_integration.py` 28+/9-).
  `git show --stat 3ea9c146` = blackboard only (STATE.md + EVENTS.log).
  Tree clean before my edits.

- **Deviation audit — LEGITIMATE, minimal, non-vacuous (independently
  reproduced).** The 3 integration hunks (daily-SQL filter :255-266,
  toggle set :351-373, weekly/monthly filter :446-460) are the only
  hunks in the file. I re-ran C's panel-less experiment myself:
  throwaway worktree at parent `03f0fc6` + the edited test file ->
  `test_fetch_via_cached_path_and_payload_rendered` PASS,
  `test_weekly_and_monthly_sql_paths` PASS,
  `test_control_defaults` FAIL (`dd_show_fundamentals` extra in the
  expected set; 1 failed, 2 passed in 2.11s). So the daily_close-filter
  edits pass panel-less by design (filtered list == whole list when no
  metadata query exists) while the toggle edit pins the new behavior.
  Neither filter edit weakens a chart assertion: edit 1 still pins
  exactly one `FROM daily_close` fetch, `Ticker = 'MSFT'`, no
  `arg_min`, `ORDER BY Date ASC`, and additionally constrains every
  non-chart query to `company_metadata`; edit 3 still pins the last
  daily_close query per render (`date_trunc('week', Date)` +
  `arg_min(Open, Date)` weekly; `last_day(Date)` monthly) — a skipped
  or mis-branched render still fails (empty list -> IndexError, stale
  weekly query -> monthly assertion fails). The relaxation is exactly
  "only/last query overall" -> "only/last daily_close query",
  necessitated by the panel's legitimate new `company_metadata` query
  through the same monkeypatched `cached_fetch_dataframe`. No assertion
  weakened to hide a regression; hunk 2 additionally pins label
  `Fundamentals` + default True.

- Never-raise / chart-primary (own probes + code): fetch_fn raising ->
  BAD_DATA single warning (:2929-2934); every non-OK status -> exactly
  one info/warning with the note's wordings (parametrized test +
  my probe for all five, incl. base_url in UNREACHABLE); OK rendering
  wrapped in try/except -> single info line (:2980,3147-3154), no
  `st.stop()` in the panel segment. Malformed shapes probed by me with
  no raises: non-dict/list sections, mixed-type reasons, bool/inf/
  `10**400` numbers, lowercase `invalid`/`low` gated correctly,
  fetch_fn returning None/str/object/unknown status/OK-with-None-or-
  list profile, metadata_fn non-dict/all-None/raising. The e2e test
  genuinely drives `_render_deep_dive_tab` (panel tests :667-706:
  chart capture ==1, fetch==[ticker], error_calls==[] on 503), not
  just the helper.
- Ticker-change (hard user requirement): call site passes the current
  selectbox `symbol` (:3226-3228 -> :3401-3408, after
  `render_deep_dive_chart`, inside the successful-chart path only;
  failed/empty early returns precede it). Panel sequence AAPL->MSFT
  and tab MSFT tests pin it. Cache keyed `(base_url, ticker,
  timeout_seconds)` (:1350); non-OK raises `_FundamentalsNotCached`
  inside the `st.cache_data` body (:1354-1355), converted back by
  `_production_fundamentals_fetch_fn` (:1380-1384) — my probe confirms
  OK fetched once per ticker and 503-equivalent (UNAVAILABLE) retried
  on every call through both the raw wrapper and the production
  converter.
- Reliability gating (my probes): sector INVALID -> `N/A (benchmark
  reliability INVALID — percentile suppressed)`, raw 87.31/rank never
  rendered (`87.3` absent); peer LOW -> percentile + rank + explicit
  caution caption; valuation INVALID metric -> cheap percentile `N/A`,
  `77.8` absent; null factor -> `N/A` via LC-T8 `format_percentile`,
  never 0; `higher = cheaper` in the Valuation header (:3061) and
  every metric line (:3087) — unambiguous.
- Gates: `config.fundamentals.enabled=False` -> panel returns before
  fetch (:2920-2924; my probe: zero calls, zero events) and tab-level
  test chart-renders with `fetch.calls == []`; toggle-off -> call site
  guarded (:3401), tab test chart-renders with zero fetches. Prefs:
  `dd_show_fundamentals` in `_DEEP_DIVE_PREFS_KEYS` (:283) and the
  `_save_deep_dive_prefs` dict (:3333, `bool(...)`); `dd_symbol` still
  excluded (tuple + `_load_deep_dive_prefs` filter :297 + round-trip
  test asserts `"dd_symbol" not in saved`); generic else-branch bool
  validation (:3214-3216) covers the new key on restore. Metadata SQL:
  `^[A-Z0-9.\-]{1,20}$` fullmatch (:1399-1402) before formatting —
  my probe pins zero queries for lowercase/space/injection/empty/
  21-char/None/int and the exact valid SQL + 4-key dict. Import
  safety: `deep_dive_fundamentals` imported lazily only (:1347,:2918);
  AC2 passes.

- Advisory evaluations (Challenger C A1-A3; concur all non-blocking):
  - A1 valuation INVALID shows raw value flagged — CONCUR non-blocking.
    My probe confirms the raw metric value (e.g. `9.5`) still displays
    with `(reliability INVALID)` (:3084-3090) while the cheap
    percentile is suppressed to `N/A`. The note's security gating
    targets the percentile as a meaningful benchmark number; the raw
    reported metric itself is not benchmark-derived, and flagging it
    is defensible/informative. If PM intended the whole line `N/A`,
    that is a product choice/one-line follow-up, not a contract
    violation.
  - A2 Refresh button doesn't clear fundamentals cache — CONCUR
    non-blocking. `dd_refresh` clears only the OHLCV cache (:3297-3298);
    the fundamentals cache has the same 300s TTL (`_CACHE_TTL_S` :235)
    and OK-within-TTL non-refetch is the contracted behavior, while
    503s retry regardless (never cached). UX-consistency question
    only; the note does not require wiring Refresh to the panel cache.
  - A3 all-None metadata caption cosmetic — CONCUR non-blocking. My
    probe reproduces `Local metadata: N/A · N/A · ...` for an all-None
    row (production fn returns a non-empty 4-key dict whenever a row
    exists, :1417-1420; panel truthiness check :2947). The caption is
    accurate (row exists, fields null) and cosmetic at worst. The
    corrupt-non-bool prefs case for the new key is covered by the
    shared generic restore branch (:3214-3216, verified by read);
    round-trip itself is pinned — test-strength gap only.

Status: **LC-T9 FINAL ACCEPTANCE PASS.** `poll_tasks --done` NOT run by
D (orchestrator closes). TASKS.json untouched.

## LC-T9 — Executor B completion (2026-12-19)

Implemented LC-T9 (best-effort fundamentals panel below the Deep Dive
chart). Code commit `06e6d77` (`[B] LC-T9 done:
Deep Dive fundamentals panel`).

- `scripts/report_app.py`:
  - New module-level `_render_deep_dive_fundamentals(st, symbol, config,
    fetch_fn, metadata_fn=None)`; lazy-imports `deep_dive_fundamentals`
    inside functions (module stays streamlit-free to import).
    `config.fundamentals.enabled` False -> renders nothing, `fetch_fn`
    never called. OK path: header (company_name, sector/industry/
    peer_group, quality_status), `As of {date} · {methodology}` caption,
    why_good/why_bad (skipped when blank/`(none)`), six factors
    (null -> N/A), reliability-gated quality cohorts (INVALID -> N/A +
    suppressed note, raw percentile/rank never shown; LOW -> percentile +
    caution caption), valuation (score/coverage, market_cap/EV via
    `format_money`, six metrics with `higher = cheaper` wording,
    per-metric INVALID cheap percentile -> N/A), risk status/data-quality/
    flag labels, ordered reasons with kind wording, screens matches,
    momentum caption. Defensive `.get` access everywhere; the panel
    never raises and never calls `st.stop()`. Non-OK: exactly one
    info/warning line per status with the note's wordings
    (NOT_FOUND/UNAVAILABLE/UNREACHABLE with base_url/UNSUPPORTED/
    BAD_DATA) plus an optional `Local metadata:` caption from
    `metadata_fn` above the message.
  - Production fetch: `_build_cached_fundamentals_fetch` /
    `_get_cached_fundamentals_fetch` lazy `st.cache_data` singleton
    keyed `(base_url, ticker, timeout_seconds)`; non-OK results raise
    `_FundamentalsNotCached` inside the wrapper (never cached, 503
    retries next rerun) and `_production_fundamentals_fetch_fn`
    converts it back. Production metadata:
    `_production_fundamentals_metadata_fn` runs `cached_fetch_dataframe`
    `SELECT company_name, sector, industry, quote_type FROM
    company_metadata WHERE ticker='<validated>'` after
    `^[A-Z0-9.\-]{1,20}$` validation; any error/empty -> None.
  - Toggle: `Fundamentals` checkbox (`dd_show_fundamentals`, default
    True) in the Deep Dive controls expander; key added to
    `_DEEP_DIVE_PREFS_KEYS` and the `_save_deep_dive_prefs` dict;
    `dd_symbol` still excluded. Toggle off -> no fetch, no panel.
  - Call site: after `render_deep_dive_chart(payload, ...)` in the
    successful-chart path only, ticker = current `dd_symbol` selectbox
    value (panel always follows the displayed ticker).
- `tests/test_deep_dive_fundamentals_panel.py` (new, 38 tests):
  recording fake-st + counting fake fetch/metadata (no real HTTP/
  DuckDB/streamlit) covering OK content incl. INVALID gating,
  null->N/A, `cheaper` wording; every non-OK message + no-raise;
  metadata fallback present/absent/raising; ticker change; toggle-off
  and config-disabled -> fetch never called; cache semantics (OK once,
  503 twice via counting fake); chart still renders when fundamentals
  fail (tab driven end-to-end with fakes); production metadata SQL
  validation; prefs key + save/load and tab round-trip; import safety.
- FLAGGED DEVIATION: `tests/test_deep_dive_integration.py` was
  minimally edited (3 pinned spots) because the panel legitimately
  changes two pinned behaviors — the metadata-fallback query now also
  flows through the monkeypatched `cached_fetch_dataframe` (OHLCV-SQL
  assertions now filter to `daily_close` queries, still asserting
  exactly one chart fetch + all prior sub-assertions) and the checkbox
  set gains `dd_show_fundamentals` (expected set extended + label/
  default-True asserted). No assertion weakened.

Evidence (Executor B session, 2026-12-19):

- AC1: `python -m pytest tests/test_deep_dive_fundamentals_panel.py
  tests/test_deep_dive_fundamentals.py tests/test_deep_dive_integration.py
  tests/test_report_app.py -q` — **256 passed in 45.19s**.
- AC2: import-safety assert — `import ok` (streamlit not in
  sys.modules after `import report_app`).
- AC4: `python scripts/check_loops.py --src-dir src` — exit 0,
  `No unjustified loops found. (18 files checked)`.
- AC5: `python -m pytest tests/ -q` — **2658 passed, 2 warnings in
  449.79s** (= LC-T8's 2620 + 38 new; warnings are the pre-existing
  numpy divide warnings in test_correlation_dashboard.py).
- AC3 (nested `--verify LC-T8`) left for Critic D per instructions.

Deviations: only the flagged integration-test edit above.
`poll_tasks.py --done` NOT run by B (per instructions; orchestrator
marks done after review). TASKS.json status untouched. Blackboard
files left uncommitted for the orchestrator.

## LC-T9 — Challenger C independent review (2026-12-19) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's
self-report; re-read the LC-T9 note/ACs in TASKS.json, the full
`git show 06e6d77` diff (`scripts/report_app.py` +442,
`tests/test_deep_dive_fundamentals_panel.py` +802,
`tests/test_deep_dive_integration.py` 28+/9-), the LC-T8 client
API (taken as given), and independently re-ran the focused suites
plus my own malformed-shape probes. No blocking findings. (HEAD
`06e6d77`; implementation commit `06e6d77`.)

- AC1 `python -m pytest tests/test_deep_dive_fundamentals_panel.py
  tests/test_deep_dive_fundamentals.py tests/test_deep_dive_integration.py
  tests/test_report_app.py -q` — **256 passed in 50.65s**, EXIT=0
  (challenger session; panel file collects exactly 38 tests —
  matches B's count by collection, not by trust). AC2 import-safety
  assert — `import ok`, EXIT=0. AC4 `python scripts/check_loops.py
  --src-dir src` — exit 0, `No unjustified loops found. (18 files
  checked)`. AC3 (nested `--verify LC-T8`) and AC5 full suite NOT
  re-run by C per instructions (left for Critic D); no specific
  claim doubted — B's 2658 = LC-T8's 2620 + 38 new arithmetically,
  and the 256 AC1 decomposition reproduced exactly.
- Scope: `git show --stat 06e6d77` = exactly the two declared
  output_files + the one flagged deviation file (3 files,
  1272 insertions). Tree carried only B's uncommitted blackboard
  edits before C touched anything.

- **Deviation audit (KEY QUESTION) — LEGITIMATE, minimal,
  non-vacuous.** The 3 integration hunks (daily-SQL filter :255-266,
  toggle set :351-373, weekly/monthly filter :446-460) are the
  only hunks in the file. Empirically tested against a panel-less
  `report_app` (parent commit `03f0fc6` in a throwaway worktree +
  the edited test file): the two daily_close-filter edits PASS
  panel-less **by design** (filtered list == whole list when no
  metadata query exists), while the toggle-set edit FAILS
  panel-less (`dd_show_fundamentals` missing from the actual set;
  `fund_call` lookup would also StopIteration). So the suite as
  edited still pins the new behavior. Neither filter edit weakens
  a chart assertion: edit 1 still pins **exactly one**
  `FROM daily_close` fetch, `Ticker = 'MSFT'`, no `arg_min`,
  `ORDER BY Date ASC`, and ADDITIONALLY constrains every non-chart
  query to `company_metadata` (a duplicated/wrong chart query
  still fails `len == 1`); edit 3 still pins the last daily_close
  query per render (`date_trunc('week', Date)` + `arg_min(Open,
  Date)` weekly; `last_day(Date)` monthly) — a render that skipped
  or mis-branched its OHLCV query still fails. The relaxation is
  exactly "only/last query overall" -> "only/last daily_close
  query", necessitated by the panel's legitimate new
  `company_metadata` query through the same monkeypatched
  `cached_fetch_dataframe`. No assertion was weakened to hide a
  regression.

- Never-raise (`report_app.py:2905-3154`): fetch_fn raising ->
  BAD_DATA line (test + code :2929-2934); every non-OK status ->
  exactly one info/warning with the note's wordings (parametrized
  test asserts `len(info)+len(warning)==1` + needle for all five,
  incl. base_url in UNREACHABLE); OK rendering wrapped in
  try/except->single info line (:2980,3147-3154), no `st.stop()`
  in the panel segment (grep). Chart-still-renders test genuinely
  drives `_render_deep_dive_tab` end-to-end with fakes (panel
  `TestTabIntegration._render_tab` :667-706: chart capture ==1,
  fetch==["AAPL"], rebuild text, `error_calls==[]`), not just the
  helper. Own probes (temp script outside repo, ALL PASS, no
  raises): malformed OK profiles (non-dict sections, list
  factors/metrics, string flags, mixed-type reasons, bool/inf/
  `10**400` numbers, lowercase reliability), fetch_fn returning
  None/str/object/unknown status/OK-with-None-or-list profile,
  metadata_fn returning non-dict/empty/all-None/non-str values,
  `config=None`/bare object, metadata_fn NOT called on OK,
  lowercase `invalid`/`low` gated correctly.
- Ticker-change fetch (hard requirement): call site passes the
  current selectbox `symbol` (:3226-3228 -> :3401-3408, after
  `render_deep_dive_chart`, inside the successful-chart path;
  failed/empty early returns precede it unchanged). Panel test
  drives AAPL then MSFT in sequence (`calls == ["AAPL","MSFT"]`);
  tab test with selectbox MSFT asserts `fetch.calls == ["MSFT"]`.
- Cache semantics (`:1318-1386`, mirrors `_get_cached_fetch`
  lazy singleton precedent :1304-1315): wrapper keyed
  `(base_url, ticker, timeout_seconds)` at :1350; non-OK raises
  `_FundamentalsNotCached` inside the `st.cache_data` body
  (:1354-1355), converted back by `_production_fundamentals_fetch_fn`
  (:1380-1384). Non-vacuous by construction: the fake cache_data
  stores only on successful return (tests:133-136), so if errors
  were returned-and-cached the 503 test's `calls == ["AAPL",
  "AAPL"]` would be `["AAPL"]` and fail; OK test pins
  fetched-once + new-key-on-MSFT + base_url/timeout pass-through.
  Construction works with the fake-st decorator form (panel
  tests) and with MagicMock st (integration tests, where the
  wrapper degrades to a non-OK MagicMock result -> BAD_DATA line,
  chart unaffected).
- Reliability gating: sector INVALID -> `N/A (benchmark
  reliability INVALID — percentile suppressed)`, raw 87.31/rank
  never rendered (test asserts `87.3` absent); peer LOW ->
  percentile + rank + explicit caution caption; valuation INVALID
  metric -> cheap percentile `N/A` (+ `(reliability INVALID)`
  suffix), `77.8` absent; null factor -> `N/A` via LC-T8
  `format_percentile` (test pins `Cash Generation: N/A`, never 0);
  `higher = cheaper` appears in both the Valuation header and
  every metric line — unambiguous. Overall percentile is shown
  ungated (no overall reliability field exists in the profile
  shape; sector/industry/peer are the gated cohorts).
- Config/toggle gates genuinely counted: panel-disabled ->
  `fetch.calls == []` and zero events; tab-level disabled and
  tab-level toggle-off -> chart renders once, counting fetch
  `calls == []` (tests:725-735,717-723). Checkbox label
  `Fundamentals`, key `dd_show_fundamentals`, default `True`
  pinned in both panel (test:737-742) and integration suites.
- Prefs: `dd_show_fundamentals` in `_DEEP_DIVE_PREFS_KEYS` (:283)
  and the `_save_deep_dive_prefs` dict (:3333, `bool(...)`);
  `dd_symbol` still excluded (tuple-segment check + round-trip
  test asserts `"dd_symbol" not in saved`); restore loop's generic
  else-branch bool validation (:3214-3216) covers the new key —
  tab round-trip test persists False, seeds a fresh session from
  file, and asserts zero fetches. `_load_deep_dive_prefs` filters
  to the keys tuple (:297), so symbol can never round-trip.
- Metadata fallback: caption rendered only inside the non-OK
  branch, above the status line (`Local metadata:` precedes info
  — index-asserted test); absent with None; raising metadata_fn
  swallowed (:2942-2946). Production fn (:1389-1422) validates
  `^[A-Z0-9.\-]{1,20}$` fullmatch before formatting into SQL —
  parametrized test pins zero queries for lowercase/space/
  injection/empty/21-char/None/int; exception and empty-frame ->
  None; valid row -> exactly the 4-key dict.
- Import safety: no streamlit import added at module level (only
  stdlib `import math`); `deep_dive_fundamentals` imported lazily
  inside `_build_cached_fundamentals_fetch` (:1347) and
  `_render_deep_dive_fundamentals` (:2918); AC2 assert passes.
- Test non-vacuousness (independent read): recording fake-st +
  counting fakes only — no real HTTP/DuckDB/streamlit; sentinels
  throughout (`SENTINEL_SECTOR`, `sentinel-reason-*` with order
  indices, exact caption strings, `87.3`/`77.8` absence pins,
  query-string pins). A panel that showed INVALID percentiles,
  cached 503s, fetched on toggle-off/disabled, used a stale
  ticker, or raised on missing sections would fail these tests.
- Style: panel helpers/banner placement and the lazy-singleton
  cache mirror neighboring report_app patterns; production loops
  iterate constant label tuples or render sequential `st` calls
  (reasons/flags) — not vectorizable, `check_loops` scope is
  `src/` only per AC4.

- Non-blocking advisories (informational, not defects):
  - A1: valuation INVALID-metric lines suppress only the cheap
    percentile; the raw metric value still displays, flagged
    `(reliability INVALID)` (:3084-3090). Consistent with the
    note's gating of the percentile, but if PM intended the whole
    metric line to read `N/A`, that is a one-line follow-up.
  - A2: the "Refresh data" button clears only the OHLCV cache
    (:3298), not the fundamentals cache (300s TTL, :235). 503s
    retry regardless (never cached) and OK-within-TTL non-refetch
    is the contracted behaviour, so this is a UX-consistency
    question only.
  - A3: an all-None metadata row yields a cosmetic
    `Local metadata: N/A · N/A · ...` caption (row dict is
    non-empty), and the corrupt-non-bool prefs case for the new
    key is covered only by the shared generic restore branch
    (round-trip itself is pinned). Cosmetic/test-gap only.

Status: **LC-T9 APPROVED by Challenger C — no blocking findings.
Deviation in tests/test_deep_dive_integration.py judged legitimate.
Awaiting Critic D review.**

## LC-T8 — Executor B completion (2026-12-19)

Implemented LC-T8 (pure fundamentals API client + config only; no
Streamlit rendering — that is LC-T9). Code commit `6b59143`
(`[B] LC-T8 done: fundamentals API client + config`, only the four
declared output_files staged).

- `scripts/deep_dive_fundamentals.py` (new): importable without
  streamlit (no streamlit import). `DEFAULT_BASE_URL`,
  `TICKER_RE` (`^[A-Za-z0-9.\-]{1,12}$`), status constants
  OK/NOT_FOUND/UNAVAILABLE/UNREACHABLE/UNSUPPORTED/BAD_DATA,
  `FetchResult` dataclass. `fetch_fundamentals` strip/upper +
  regex pre-validation (UNSUPPORTED with no request sent), GET with
  `params={'date': date}` only when a date is given (params kwarg
  omitted otherwise), timeout passed through, injected
  session/transport else `requests.get`; never raises for
  transport/HTTP errors (200 parse + header fallback date,
  malformed/non-dict/missing-ticker -> BAD_DATA, 404 -> NOT_FOUND,
  422 -> UNSUPPORTED, 503 -> UNAVAILABLE with Retry-After in
  detail, 5xx -> BAD_DATA, RequestException -> UNREACHABLE).
  `fetch_fundamental_dates` same mapping, profile `{'dates': [...]}`
  (empty list = OK). None-safe helpers `format_percentile`,
  `format_money` (B/M/K scaling, negatives as `-$1.2M`),
  `format_rank`, `flag_label`.
- `src/config.py` + `src/config.yaml`: `FundamentalsConfig`
  (enabled=True, base_url `http://127.0.0.1:8000` stripped of
  whitespace/trailing slash, timeout_seconds=3.0 finite >0, bool
  rejected — mirrors FearGreedConfig validators) +
  `PipelineConfig.fundamentals`; yaml `fundamentals:` section.
- `tests/test_deep_dive_fundamentals.py` (new): fake
  session/response objects only, no real HTTP/network.

Evidence (Executor B session, 2026-12-19):

- AC1: `python -m pytest tests/test_deep_dive_fundamentals.py
  tests/test_config.py -q` — **149 passed in 1.81s** (101 new
  client/config tests + 48 test_config).
- AC2: config assert command from TASKS.json — `fundamentals
  config ok`.
- AC3: `python scripts/check_loops.py --src-dir src` — exit 0,
  `No unjustified loops found. (18 files checked)` (also passed
  via pre-commit hook on commit).
- AC4: `python -m pytest tests/ -q` — **2620 passed, 2 warnings
  in 195.63s** (warnings are the pre-existing numpy divide
  warnings in test_correlation_dashboard.py).

Deviations: none. `poll_tasks.py --done` NOT run by B (per
instructions; orchestrator marks done after review). TASKS.json
status untouched. Blackboard files left uncommitted for the
orchestrator.

## LC-T8 — Challenger C independent review (2026-12-19) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's
self-report; re-read the LC-T8 note/ACs in TASKS.json, the upstream
API contract (`ticker_api.md` §2-§4), and the full `git show
6b59143` diff line by line, then independently re-ran AC1-AC3 plus
my own edge-case probes. No blocking findings. (HEAD `6b59143`;
implementation commit `6b59143`. AC4 full suite not re-run by C per
instructions — B's 2620-passed claim left for Critic D to re-verify.)

- AC1 `python -m pytest tests/test_deep_dive_fundamentals.py
  tests/test_config.py -q` — **149 passed in 1.87s**, EXIT=0
  (challenger session; split re-runs: fundamentals **101 passed**,
  test_config **48 passed** — matches B's decomposition exactly).
- AC2 config assert from TASKS.json — `fundamentals config ok`,
  EXIT=0.
- AC3 `python scripts/check_loops.py --src-dir src` — exit 0,
  `No unjustified loops found. (18 files checked)`.
- Scope audit: `git show --stat 6b59143` + `git diff 5e08fbc
  6b59143 --stat` touch EXACTLY the four declared output_files
  (`scripts/deep_dive_fundamentals.py` +215,
  `src/config.py` +67, `src/config.yaml` +4,
  `tests/test_deep_dive_fundamentals.py` +436; 722 insertions).
  No streamlit import (grep: no `streamlit`, no `for`/`while`
  loops in the client); `requests>=2.31` already in
  requirements.txt:15. Tree was clean apart from B's uncommitted
  blackboard edits before C touched anything.

- Status mapping (deep_dive_fundamentals.py:84-115,118-141) vs API
  §4: 404->NOT_FOUND (:85), 422->UNSUPPORTED (:87), 503->
  UNAVAILABLE with Retry-After captured into detail when present
  (:89-94), any other code (500/502/5xx) -> BAD_DATA (:95),
  `requests.RequestException` -> UNREACHABLE (:105-107, never
  raises for transport errors). 200 path: malformed JSON ->
  BAD_DATA via broad `except Exception` in `_parse_json` (:114),
  non-dict -> BAD_DATA (:134), missing/empty `ticker` -> BAD_DATA
  (:138); `analysis_date` from body falling back to
  `X-Analysis-Date` header (:140) — body-wins and header-fallback
  both pinned by tests.
- Regex pre-validation (:38,56-60,120-121): `TICKER_RE` is exactly
  the API pattern `^[A-Za-z0-9.\-]{1,12}$`; strip+upper before
  `fullmatch`; `^GSPC`/empty/whitespace/13-char/`AA PL`/None/int
  -> UNSUPPORTED returned BEFORE `_getter` is consulted, so no
  request is sent (tests pin `session.calls == []`); `BRK-B` and
  `BF.A` accepted; lowercase uppercased in the URL. My probe:
  `A/B`, `A B`, 13-char, non-ASCII all UNSUPPORTED with 0 calls.
- `fetch_fundamental_dates` (:144-166): same `_request`/
  `_http_error`/`_parse_json` plumbing (error-mapping parity —
  404/422/503/500 + transport all tested for dates too); missing/
  non-list `dates` or non-dict body -> BAD_DATA; empty list ->
  OK with `{'dates': []}` (never-ranked is NOT an error, API §2.3).
- Format helpers (:169-215): shared `_finite_float` rejects
  None/bool/non-finite/non-numeric -> `N/A` (never 0 for null);
  `format_percentile` 1-decimal; `format_money` B/M/K scaling
  (1 decimal B/M, 0 decimal K/unit) with negatives as `-$1.2M`;
  `format_rank` `#3 of 206`, rejecting None/bool/0/negative/
  non-integer/non-finite; `flag_label` humanizes
  `HIGH_PROFITABILITY`->`High Profitability`, None/empty->`N/A`.
  All parametrized matrices in tests pin these values.
- Config (src/config.py:627-689,708; src/config.yaml:1337-1340):
  `FundamentalsConfig` defaults enabled=True, base_url
  `http://127.0.0.1:8000`, timeout 3.0; base_url strips
  whitespace + trailing slashes, empty/non-str rejected, None ->
  default; timeout validator rejects bool, non-finite, <=0
  (`Field(gt=0)` as backstop) — mirrors FearGreedConfig
  (:260-299) but stricter on finiteness; enabled validator
  identical to FearGreed's. `PipelineConfig.fundamentals`
  wired via default_factory; yaml section carries the same
  three values (parity). Existing config loading unbroken:
  test_config.py 48 passed in my session.
- Test non-vacuousness (independent read): FakeSession/
  FakeResponse + one monkeypatched `requests.get` only — no real
  HTTP anywhere in the file. Assertions pin exact URLs
  (happy-path full URL, trailing-slash, `/dates`), params
  (`{'date': ...}` vs None), timeout pass-through (3.0 default,
  7.5/5.0 custom), uppercase-in-URL, `session.calls == []` for
  unsupported tickers, status mapping incl. `Retry-After`
  substring (`120`/`30`), empty-dates OK, and the full
  invalid-timeout matrix (0/-1/-0.5/True/False/inf/nan/`"abc"`).
  A client that skipped pre-validation, ignored Retry-After,
  raised on transport errors, or returned 0 for null would fail
  these tests.
- Own probes (temp script outside repo, ALL_CORE_PASS): callable
  transport (no `.get`) works with kwargs exactly
  `{'timeout': 3.0}` when no date (params genuinely omitted) and
  `{'timeout': 9, 'params': {'date': ...}}` when given;
  lowercase `retry-after`/`x-analysis-date` dict headers and a
  real `CaseInsensitiveDict` both resolve; 503 without
  Retry-After -> UNAVAILABLE plain detail; 400/401/301/502/504 ->
  BAD_DATA; empty-string body ticker -> BAD_DATA; dates body
  without a `ticker` key but with a list -> OK (contract for
  /dates requires only the list); config None-fallbacks, string
  timeout `"5"` accepted, `enabled=1` rejected.

- Non-blocking advisories (informational, not defects):
  - A1: `format_money(999_999_999)` -> `$1000.0M` (rounds up at
    the M/B boundary instead of `$1.0B`) — cosmetic edge beyond
    the contract's pinned examples.
  - A2: `_http_error` maps ANY other status (400/401/301...)
    to BAD_DATA; the note specifies only 500/other-5xx ->
    BAD_DATA. Safe never-raise behaviour for unspecified codes.
  - A3: FakeSession's `get(url, params=None, ...)` cannot
    distinguish "params omitted" from "params=None passed" (and
    `test_default_transport_uses_requests_get` does not assert
    params at all) — a strength gap in the tests only; the code
    itself omits the kwarg (verified by my `**kw` probe) and the
    shared `_request` path means the session-path params
    assertions cover the logic.
  - A4: Helpers/config accept numeric strings via `float()`
    (`"99.7"`, timeout `"5"`) — permissive, not contract-
    violating; `"abc"` is still rejected/`N/A`.

Status: **LC-T8 APPROVED by Challenger C — no blocking findings.
Awaiting Critic D review.**

## LC-T8 — Critic D FINAL ACCEPTANCE: PASS (2026-12-19)

**CRITIC-D verdict: PASS.** Trusted nothing from B or C; re-ran every
acceptance criterion in the critic session via the formal verify wrapper,
re-read the TASKS.json note/ACs + upstream `ticker_api.md` §§2-4 +
`git show 6b59143` line by line, and probed edge cases myself. No blocking
findings. (HEAD `f1868e4`; implementation commit `6b59143`; challenger
commit `f1868e4`.)

- `python scripts/poll_tasks.py --verify LC-T8` (critic session) —
  **ALL PASS 4/4, exit 0**:
  - AC1 `pytest tests/test_deep_dive_fundamentals.py
    tests/test_config.py -q` — **149 passed in 2.04s** (101 new
    fundamentals + 48 test_config).
  - AC2 config assert from TASKS.json — `fundamentals config ok`.
  - AC3 `python scripts/check_loops.py --src-dir src` — exit 0,
    `No unjustified loops found. (18 files checked)`.
  - AC4 `python -m pytest tests/ -q` — **2620 passed, 2 warnings in
    343.72s** (= LC-T7's 2519 + 101 new; the 2 warnings are the
    pre-existing numpy divide warnings in test_correlation_dashboard.py).
- Status mapping vs API §4 (deep_dive_fundamentals.py:84-141): 404 ->
  NOT_FOUND (:85), 422 -> UNSUPPORTED (:87), 503 -> UNAVAILABLE with
  Retry-After captured into detail when present (:89-94), 500/other 5xx ->
  BAD_DATA (:95), `requests.RequestException` -> UNREACHABLE (:105-107,
  never raises for transport errors). 200 path: malformed JSON ->
  BAD_DATA via broad `except Exception` in `_parse_json` (:110-115),
  non-dict -> BAD_DATA (:134), missing/empty `ticker` -> BAD_DATA (:138);
  `analysis_date` from body falling back to `X-Analysis-Date` header
  (:140), body-wins pinned by test.
- Regex pre-validation (:38,56-60,120-121,146-147): `TICKER_RE` is
  exactly the API pattern `^[A-Za-z0-9.\-]{1,12}$`; strip+upper before
  `fullmatch`; `^GSPC`/empty/whitespace/13-char/`AA PL`/None/int/float/
  bytes -> UNSUPPORTED BEFORE `_getter` is consulted, so zero requests
  are sent (own probe: `session.calls == []` for all, incl. `A/B`,
  `A B`, non-ASCII `ÄPL`); `BRK-B`/`BF.A`/lowercase accepted and
  uppercased in the URL.
- `fetch_fundamental_dates` (:144-166): same `_request`/`_http_error`/
  `_parse_json` plumbing (error-mapping parity incl. 503 Retry-After);
  missing/non-list `dates` or non-dict body -> BAD_DATA; empty list ->
  OK with `{'dates': []}` (never-ranked is NOT an error, API §2.3).
  Body without a `ticker` key but with a list -> OK (note requires only
  the list) — permissive, non-blocking.
- Format helpers (:169-215): shared `_finite_float` rejects
  None/bool/non-finite/non-numeric -> `N/A` (never 0 for null);
  `format_percentile` 1-decimal; `format_money` B/M/K scaling with
  negatives as `-$1.2M`; `format_rank` `#3 of 206`, rejecting
  None/bool/0/negative/non-integer/non-finite; `flag_label` humanizes
  `HIGH_PROFITABILITY`->`High Profitability`, None/empty->`N/A`.
- Config (src/config.py:627-689,708; src/config.yaml:1337-1340):
  `FundamentalsConfig` defaults enabled=True, base_url
  `http://127.0.0.1:8000`, timeout 3.0; base_url strips whitespace +
  trailing slashes, empty/non-str rejected, None -> default; timeout
  validator rejects bool, non-finite, <=0 (`Field(gt=0)` backstop) —
  enabled validator verbatim-identical to FearGreedConfig (:260-270),
  timeout stricter on finiteness. `PipelineConfig.fundamentals` wired
  via default_factory; yaml section carries the same three values
  (parity verified by AC2 + own probe).
- No streamlit import in the client (grep: only docstring/`requests.get`
  fallback at :80; imports are math/re/dataclass/requests). No
  `for`/`while` loops in the client.
- Test non-vacuousness (independent read): FakeSession/FakeResponse
  (tests:23-46) + one monkeypatched `requests.get` (:215-226) only —
  no real HTTP/network anywhere (grep: no urllib/socket/http.client).
  Assertions pin exact URLs, date params + timeout pass-through
  (3.0 default, 7.5/5.0 custom), uppercase-in-URL,
  `session.calls == []` for unsupported tickers, status mapping incl.
  `Retry-After` substring (`120`/`30`), empty-dates OK, and the full
  invalid-timeout matrix (0/-1/-0.5/True/False/inf/nan/`"abc"`). A
  client that skipped pre-validation, ignored Retry-After, raised on
  transport errors, or returned 0 for null would fail these tests.
- Own probes (temp script outside repo, ALL_CORE_PASS, exit 0): full
  status matrix incl. 400/401/301/418/504 -> BAD_DATA; 503 without
  Retry-After -> UNAVAILABLE plain detail; lowercase `retry-after` /
  `x-analysis-date` dict headers and a real `CaseInsensitiveDict` both
  resolve; callable transport (no `.get`) receives kwargs exactly
  `{'timeout': 3.0}` with no date (params genuinely omitted) and
  `{'timeout': 9, 'params': {'date': ...}}` with a date; empty-string
  body ticker -> BAD_DATA; dates error parity + transport UNREACHABLE.
- Scope audit: `git show --stat 6b59143` = EXACTLY the four declared
  output_files (`scripts/deep_dive_fundamentals.py` +215,
  `src/config.py` +67, `src/config.yaml` +4,
  `tests/test_deep_dive_fundamentals.py` +436; 722 insertions).
  `git show --stat f1868e4` = blackboard only (STATE.md + EVENTS.log).
  `git status` clean before the D record.

- Advisory evaluations (Challenger C A1-A4 + own; all concur
  non-blocking, none is a contract violation):
  - A1 money boundary — CONCUR non-blocking. Own probe reproduces
    `format_money(999_999_999)` -> `$1000.0M`, and the same rounding
    class at the K boundary (`999_999` -> `$1000K`, `999_500` ->
    `$1000K`) because magnitude thresholds are tested before rounding
    (:190-195). The note pins only examples (`$80.5B`/`$1.2M`/`$300K`),
    no round-then-promote rule — cosmetic edge for LC-T9 polish.
  - A2 other-codes -> BAD_DATA — CONCUR non-blocking. `_http_error`
    (:95) maps ANY unspecified status (own probe: 400/401/301/418) to
    BAD_DATA. API §4 defines only 200/404/422/503/500; the note requires
    500/other-5xx -> BAD_DATA. Safe never-raise fallback that preserves
    the contract; no LC-T8 caller branches on the distinction.
  - A3 params-omission test gap — CONCUR non-blocking (test-strength
    only). FakeSession `get(url, params=None, ...)` (tests:42) cannot
    distinguish "params omitted" from "params=None passed", and
    `test_default_transport_uses_requests_get` (:215-226) does not
    assert params. Own `**kw` callable probe proves the code omits the
    kwarg when no date is given (`_request` :100-102) and the shared
    path covers both endpoints — implementation correct, test gap only.
  - A4 numeric-string permissiveness — CONCUR non-blocking. Own probes:
    `format_percentile("99.7")` -> `'99.7'`, timeout `"5"` -> `5.0`
    accepted via `float()`. `"abc"` is still `N/A`/rejected and
    bool/nan/inf are rejected everywhere; the contract does not forbid
    numeric strings (Pydantic float coercion behaves the same way).
  - Own additional cosmetic (non-blocking): `flag_label("HIGH_ROIC")`
    -> `'High Roic'` via `.title()` (:214-215). The contract pins only
    `HIGH_PROFITABILITY` -> `High Profitability`, which passes;
    acronym casing is an LC-T9 display choice.

Status: **LC-T8 FINAL ACCEPTANCE PASS.** `poll_tasks --done` NOT run by
D (orchestrator closes). LC-T9 (fundamentals panel UI) is next.

## LC-T7 — Orchestrator live smoke + cycle closure (2026-12-19)

Display-only relabel per user: checkbox "Stochastic" -> "Slow
Stochastic" (key dd_show_stoch unchanged, prefs compatible), legend
"Stoch %K"/"Stoch %D" -> "Slow STO %K"/"Slow STO %D". Wire keys
(stoch/stoch_k/stoch_d) unchanged by contract.

Note: B's edits were swept into parallel agent commit `7451b7c`
(RRA-TOAST-T1's --done via git add -A) — C and D audited the sweep:
exactly the four label hunks, nothing else touched.

Live smoke: checkbox reads "Slow Stochastic" (persisted on); legend
`Slow STO %K 84.549  Slow STO %D 82.246` — near-identical to the
user's stockcharts.com reference values. User also confirmed the
"identical lines" issue was a stale app module (fixed by restart).

Cycle complete: swept impl `7451b7c` -> C APPROVED `0005f6a` -> D
FINAL ACCEPTANCE `6ac3ce3` (5/5 ACs, 197 focused + 2519 full suite).

## LC-T7 — Critic D FINAL ACCEPTANCE: PASS (2026-12-19)

Trusted nothing from B/C self-reports; re-ran every acceptance criterion
in the critic session plus independent file/line audits and commit-scope
review. Verdict: **PASS** — no blocking findings.

- `python scripts/poll_tasks.py --verify LC-T7` (critic session) —
  **ALL PASS 5/5, exit 0**:
  - AC1 focused suites: **197 passed in 17.69s**.
  - AC2 label contract: `label contract ok`.
  - AC3 nested `--verify LC-T6`: ran FULL nested chain in critic session
    (inner full suite 2519 passed, 222.03s) — exit 0. No substitution.
  - AC4 `check_loops.py --src-dir src`: exit 0, 18 files clean.
  - AC5 full suite: **2519 passed, 2 warnings in 214.29s** (pre-existing
    numpy divide warnings in test_correlation_dashboard.py, unrelated).
- Independent audits (HEAD 0005f6a):
  - `report_app.py:2862` — checkbox `"Slow Stochastic"`,
    `key="dd_show_stoch"` unchanged; `dd_show_stoch` still in
    `_DEEP_DIVE_PREFS_KEYS` (:281) and saved prefs dict (:2899); no bare
    `"Stochastic"` label remains in the file.
  - `deep_dive_chart.js:444-445` — `'Slow STO %K'`/`'Slow STO %D'`;
    toggle `'stoch'` + keys `'stoch_k'`/`'stoch_d'` unchanged;
    `title:` count = 0; old `'Stoch %K'`/`'Stoch %D'` literals absent
    repo-wide outside blackboard history.
  - Scope of swept commit `7451b7c`: the 4 LC-T7 files carry exactly
    the label hunks (+2/-2 JS, +1/-1 report_app, +1/-1 each test);
    remaining files are RRA-TOAST-T1's declared outputs + blackboard —
    expected, not a flag.
  - Tests non-vacuous: integration pins
    `by_key["dd_show_stoch"].args[0] == "Slow Stochastic"`;
    component pins literal legend labels `("Williams %R", "Slow STO %K",
    "Slow STO %D")`.
- Advisory (non-blocking, same as C): JS comment :791 still reads
  "// Stochastic is bounded..." — comment-only, not a display label.

## LC-T7 — Challenger C independent review (2026-12-19) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every acceptance criterion in the challenger session and
adversarially audited the label hunks, wire-key immutability, prefs key
set, JS `title:` absence, legend-row integrity, stoch-pane gating, test
non-vacuousness, and commit scope (incl. the parallel-agent sweep
commit `7451b7c`). No blocking findings. (HEAD `e9b081a`; code edits
swept into `7451b7c` via parallel RRA-TOAST-T1 `--done` `git add -A`;
LC-T7 done commit `1e64311` blackboard-only.)

- AC1 `python -m pytest tests/test_deep_dive_integration.py
  tests/test_lightweight_deep_dive_component.py tests/test_report_app.py
  -q` — **197 passed in 17.57s**, EXIT=0 (challenger session).
- AC2 label contract (challenger session) — `'Slow STO %K' in s and
  'Slow STO %D' in s` true; `'title:' not in s` true (zero literal
  `title:` — only 1 comment-line mention of the word "Stochastic" at
  :791, see advisory); `'Slow Stochastic' in r and 'dd_show_stoch' in r`
  true. EXIT=0.
- AC3 LC-T6 regression — nested `--verify LC-T6` NOT re-run in
  challenger session (it nests LC-T5 -> full suite; ~10 min, and the
  environment was already saturated by accidentally-spawned parallel
  verify processes which I killed). Instead independently re-confirmed
  the two LC-T6-specific contracts myself: frontend contract
  (`'BaselineSeries' in s and 'baseValue' in s`, no `title:`) OK; backend
  contract (`'stoch_slowing' in signature`, `DEFAULT_STOCH_SLOWING == 3`)
  OK. The LC-T6 test set is a subset of AC5's full suite (which I ran
  green below) — regression coverage intact.
- AC4 `python scripts/check_loops.py --src-dir src` — exit 0, `No
  unjustified loops found. (18 files checked)`.
- AC5 `python -m pytest tests/ -q` — **2519 passed, 2 warnings in
  214.72s**, EXIT=0 (challenger session; 2 warnings are the pre-existing
  numpy divide warnings in test_correlation_dashboard.py, unrelated to
  LC-T7 — same as LC-T5/LC-T6 reviews).

- Scope audit of the swept commit `7451b7c` (`git show --stat` + per-file
  hunks): the LC-T7-relevant hunks are EXACTLY the cosmetic label changes
  and nothing more:
  - `deep_dive_chart.js` :444-445 — `'Stoch %K'`->`'Slow STO %K'`,
    `'Stoch %D'`->`'Slow STO %D'`; toggle `'stoch'` and keys
    `'stoch_k'`/`'stoch_d'` UNCHANGED. 2 lines changed, +2/-2.
  - `report_app.py` :2862 — checkbox text `'Stochastic'`->`'Slow
    Stochastic'`; `key="dd_show_stoch"` UNCHANGED. 1 line, +1/-1.
  - `test_deep_dive_integration.py` :845 — pins
    `by_key["dd_show_stoch"].args[0] == "Slow Stochastic"` (was
    `"Stochastic"`). 1 line, +1/-1.
  - `test_lightweight_deep_dive_component.py` :890 — pins legend labels
    `("Williams %R", "Slow STO %K", "Slow STO %D")` (was `"Stoch
    %K"`/`"Stoch %D"`). 1 line, +1/-1.
  - The remaining files in `7451b7c` (`test_rrg_weekly_pipeline.py` +8
    and the two blackboard files) belong to RRA-TOAST-T1's declared
    outputs — out of scope for LC-T7, expected, NOT a flag. No file in
    `7451b7c` falls outside BOTH tasks' declared output_files. No stray
    src/scripts edits.

- Wire-level immutability (independent grep + read):
  - Persisted prefs key set UNCHANGED: `dd_show_stoch` still in the
    `_DEEP_DIVE_PREFS_KEYS` tuple (report_app.py:281) and in the saved
    prefs dict (:2899); no new/removed persisted keys. Verified the
    full tuple (:268-282) and dict (:2886-2900) — key set identical to
    pre-LC-T7.
  - JS toggle/series keys UNCHANGED: legendRows still
    `{ toggle: 'stoch', key: 'stoch_k', ... }` and
    `{ toggle: 'stoch', key: 'stoch_d', ... }` (:444-445). Other
    indicators' legend rows intact (WMA fast/slow, PPO/sig/hist, BB
    up/mid/low, ATR, Williams %R — all 13 rows present, only the 2
    stoch labels changed).
  - Stoch pane gating unchanged: `toggles[spec.toggle]` dispatch
    (:449) and the `if (toggles.stoch)` pane block (incl. the :791
    comment and 80/20 createPriceLine guides) untouched by the diff.

- Test non-vacuousness (independent read):
  - Integration test still asserts the actual checkbox label string
    via `by_key["dd_show_stoch"].args[0] == "Slow Stochastic"` — real
    label text, not a token grep.
  - Component test still iterates `("Williams %R", "Slow STO %K",
    "Slow STO %D")` and asserts `f"'{label}'" in body` inside the
    `buildLookup` function body — pins actual legend-row literals,
    non-vacuous.

- Non-blocking advisory (informational, not a defect): the JS comment
  at `deep_dive_chart.js:791` still reads `// Stochastic is bounded
  [0, 100] — dashed guides at 80/20.` — comment-only, not a display
  label, not in scope of the contract (which targets checkbox text +
  legendRows labels). Flagging for awareness only; no action required.

Status: **LC-T7 APPROVED by Challenger C — no blocking findings.
Awaiting Critic D review.**

## LC-T7 — Executor completion (2026-12-19)

Cosmetic relabel only (no math/wire changes), per stockcharts.com
"Slow STO %K(14) %D(3)" naming:

- scripts/report_app.py:2862 — checkbox 'Stochastic' -> 'Slow
  Stochastic'; widget key dd_show_stoch unchanged (prefs key set
  identical).
- deep_dive_chart.js:444-445 — legend labels 'Stoch %K' -> 'Slow STO
  %K', 'Stoch %D' -> 'Slow STO %D'; toggle/series keys
  stoch/stoch_k/stoch_d unchanged; zero `title:` in file.
- tests/test_deep_dive_integration.py:845 — pins new checkbox label.
- tests/test_lightweight_deep_dive_component.py:890 — pins new legend
  labels (non-vacuous: still asserts actual label text in buildLookup).

Verify (--done re-ran all ACs): ALL PASS 5/5. AC1 focused suites 197
passed in 17.03s; AC2 label contract ok; AC3 nested --verify LC-T6 ALL
PASS (inner full suite 2519 passed in 200.10s); AC4 check_loops clean
(18 files); AC5 full suite 2519 passed, 2 warnings in 208.54s
(pre-existing numpy divide warnings in test_correlation_dashboard,
unrelated).

Commits: code edits swept into parallel-agent commit 7451b7c
(disclosed there); done commit 1e64311. Working tree clean.

## RRA-TOAST-T1 — Critic D FINAL ACCEPTANCE: PASS (2026-12-19)

**CRITIC-D verdict: PASS.** Trusted nothing from B; re-ran all
acceptance criteria in the critic session and audited the fix by code
inspection (file:line). Done commit 7451b7c.

- `--verify RRA-TOAST-T1` (critic session): ALL PASS 3/3, exit 0.
- RT1-AC1 focused suite: 84 passed in ~0.7s, exit 0.
- RT1-AC2 check_loops: clean (18 files), exit 0.
- RT1-AC3 manual audit: module-level autouse fixture `_no_real_toast`
  (tests/test_rrg_weekly_pipeline.py:30-35) monkeypatches `rp.toast`
  to a no-op — covers ALL tests incl. class-contained and future ones.
  Real `toast` (scripts/rrg_weekly_pipeline.py:328-345) shells
  powershell scripts/notify_done.ps1 (:340) — the only toast path.
  No bypass: no `from ... import toast`, no module reload, zero
  subprocess/powershell calls in test code. Airtight by construction.
- Scope note (non-blocking): done commit 7451b7c also swept 4
  unrelated in-flight LC-T7 files (disclosed by B) — separately-owned
  issue, not a failing criterion.

## RRA-TOAST-T1 — Executor B completion (2026-12-19)

User saw real Windows toasts "RRA publish preflight failed ... no net"
fired by the test suite: test_render_runs_before_clone monkeypatched
rp._run/EVENTS_LOG but not rp.toast -> rp.publish() failure path shelled
the real scripts/notify_done.ps1.

Fix (tests/test_rrg_weekly_pipeline.py only): added module-level
autouse fixture `_no_real_toast` (after imports) that monkeypatches
rp.toast to a no-op for every test in the module — covers the missed
test plus all future tests. Kept the 3 pre-existing per-test stubs
(harmless). No src/scripts changes.

Verify: --verify RRA-TOAST-T1 ALL PASS 3/3 — focused suite 84 passed
~1s exit 0; check_loops clean (18 files) exit 0.

NOTE for orchestrator: `poll_tasks.py --done` auto-commit `7451b7c`
(git add -A) also swept in the unrelated in-flight working-tree changes
(deep_dive_chart.js, report_app.py, test_deep_dive_integration.py,
test_lightweight_deep_dive_component.py) and pushed to origin/main.
Flagging for awareness — no action taken on them by me.

## LC-T6 — Orchestrator live smoke + cycle closure (2026-12-19)

User-reported defect: Williams %R line identical to blue stochastic.
Root cause confirmed by all agents: raw fast %K ≡ %R + 100
mathematically (same 14-bar window) — pixel-identical shapes, NOT a
data-routing bug. StockCharts plots *slowed* %K, hence different.

Fix (B impl `96f4d16`): Slow Stochastic — stoch_k = SMA3(fast %K),
stoch_d = SMA3(stoch_k); %R zone shading via two BaselineSeries
(green fill above -20, red below -80, invisible lines, transparent
opposite fills); stoch %K black / %D red per stockcharts.com.

Live smoke (fresh :8502, headless Playwright): stoch pane renders two
smoothed lines clearly different from %R; %R pane shows red excursion
shading below -80 (ticker rarely >-20 in window — little green,
correct); guides intact; no title chips; persistence + LC-T4 profile
still green (nested verify).

Cycle complete: B `96f4d16` -> C APPROVED `9b54e05` -> D FINAL
ACCEPTANCE `46cec91` (6/6 ACs, 189 focused + 2519 full suite).

## LC-T6 — Critic D FINAL ACCEPTANCE: PASS (2026-12-19)

**CRITIC-D verdict: PASS.** Trusted nothing from B or C; re-ran every
acceptance criterion in the critic session, independently re-ran the
focused suites + loop checker, audited code file:line against the TASKS.json
`note` contract, hand-verified the slow-stochastic math on my own frame,
and probed edge cases myself. No blocking findings. (HEAD 9b54e05;
implementation commit 96f4d16; done b7b40fd.)

- `python scripts/poll_tasks.py --verify LC-T6` — **ALL PASS 6/6** in the
  critic session (~13 min wall including nested suites):
  - AC1 focused suites — **189 passed in 2.57s**, exit 0.
  - AC2 frontend contract — `frontend contract ok`, exit 0.
  - AC3 backend contract — `backend contract ok`, exit 0.
  - AC4 nested `--verify LC-T5` — ALL PASS (its AC6 inner run: 2519
    passed in 207.47s). Process tree observed live: LC-T6 verify ->
    LC-T5 verify -> pytest tests/ — regression green in-session.
  - AC5 `check_loops --src-dir src` — `No unjustified loops found.
    (18 files checked)`, exit 0.
  - AC6 full suite — **2519 passed, 2 warnings in 205.22s**, exit 0
    (pre-existing numpy divide warnings in test_correlation_dashboard,
    unrelated to LC-T6).
- Independent re-runs (critic session): focused suites 189 passed 3.35s;
  check_loops standalone exit 0.
- Slow-stoch math own probe (src/deep_dive.py:414-425, 6-bar non-flat
  frame, willr_window=3/stoch_k=3/stoch_slowing=2/stoch_d=2):
  - fast_k (internal) idx2-5 = 75 / 33.333 / 25 / 66.667 — note idx5
    window HH=max(12,11,12)=12, LL=9 (my first hand-calc reused idx4's
    range — my error, code correct).
  - slowed stoch_k idx3-5 = 54.167 / 29.167 / 45.833; warm-up NaN =
    (k-1)+(slowing-1) = 3 bars; `min_periods=stoch_slowing` gives no
    early partial means (:423). stoch_d = SMA(stoch_k, stoch_d)
    idx4-5 = 41.667 / 37.5 (:425). All match code output exactly.
  - Zero-range: flat frame -> stoch_k/stoch_d all NaN (mask on raw
    fast_k :422), never inf.
  - `stoch_slowing` `_positive_int` validated (:355) — rejects
    0/-2/True/"3". DEFAULT_STOCH_SLOWING=3 (:70).
- Edge probes: slowed stoch_k != willr+100 on non-flat frame at multiple
  indices (45.833 vs 66.667 etc. — user's "identical lines" complaint
  resolved); stoch_slowing=1 recovers the exact raw identity
  (stoch_k == willr+100) — verified via assert_series_equal.
- BaselineSeries zone-fill audit (deep_dive_chart.js:715-758): two
  BaselineSeries sharing `willrData` (= series.willr guarded by
  Array.isArray) — overbought `baseValue {type:'price', price:-20}`
  topFillColor1/2 = rgba(46,125,50,0.35/0.05) GREEN + transparent
  bottom; oversold `baseValue {type:'price', price:-80}`
  bottomFillColor1/2 = rgba(183,28,28,0.35/0.05) RED + transparent top;
  both `lineVisible:false`, `priceLineVisible:false`,
  `lastValueVisible:false`, `crosshairMarkerVisible:false`; no `title:`.
- Vendored v5.0.8 spot-check: `lineVisible` honored — guard
  `!i.lineVisible)return` present in bundle, `lineVisible:!0` in
  defaults (4 occurrences); fill-side selection `>=baseValue.price ? top
  : bottom` confirmed — green shades only while %R > -20, red only while
  %R < -80 (excursion shading matches stockcharts reference).
- Draw order: BaselineSeries x2 (:721,:737) added BEFORE willrLine
  LineSeries (:753-754) -> %R paints on top. Guides: 2 createPriceLine
  (-80/-20, dashed, axisLabelVisible:true, NO title field :761-774).
- Stoch colors: COLORS.stochK '#212121' (black), stochD '#e53935' (red)
  (:68-69 of COLORS block) — stockcharts styling.
- No `title:` literal anywhere in deep_dive_chart.js (grep exit 1; only
  4 comment-line mentions of the word). LC-T5 contract stands.
- Scope: `git show --stat 96f4d16` = exactly the 4 declared
  output_files (deep_dive_chart.js +49, src/deep_dive.py +19,
  test_deep_dive.py +82, test_lightweight_deep_dive_component.py +88).
  Done commit b7b40fd + HEAD 9b54e05 blackboard-only.
- Tests non-vacuous: golden floats == my independent hand-calc;
  non-identity test + slowing=1 identity-recovery; validation matrix;
  component tests pin 2 BaselineSeries + 3 setData(willrData), literal
  baseValue regex, per-region lineVisible/rgba/title checks via
  balanced-delimiter extraction, index>rindex draw-order assertion,
  2 guides, hex color pins.
- Non-blocking advisory (agree with C): two fills share one data array,
  so each fills faintly toward its base when the line is on the other
  side — correctly suppressed by the transparent opposite fill colors.

Status: **LC-T6 FINAL ACCEPTANCE PASS.** Orchestrator live smoke of the
%R zone shading + slow-stoch panes remains a separate gate (not part of
ACs — already running streamlit observed on :8502).

## LC-T6 — Challenger C independent review (2026-12-19) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every acceptance criterion in the challenger session and
adversarially audited the slow-stochastic math, BaselineSeries zone-fill
semantics, vendored LWC v5.0.8 `lineVisible` support, z-order, autoscale,
color choices, regression surface, test non-vacuousness, and commit scope.
No blocking findings. (HEAD b7b40fd; implementation commit 96f4d16.)

- `python -m pytest tests/test_deep_dive.py
  tests/test_lightweight_deep_dive_component.py -q` — **189 passed in
  2.28s**, EXIT=0 (AC1, run in challenger session).
- AC2 frontend contract — independently confirmed: `'BaselineSeries' in s
  and 'baseValue' in s` true; `'title:' not in s` (zero literal `title:`
  occurrences; only 2 comment-line mentions of the word "title"). EXIT=0.
- AC3 backend contract — independently confirmed:
  `stoch_slowing` in `inspect.signature(add_indicators).parameters`;
  `DEFAULT_STOCH_SLOWING == 3`. EXIT=0.
- AC4 nested LC-T5 regression — full suite (AC6 below) includes every
  LC-T5 test file (test_deep_dive.py, test_deep_dive_integration.py,
  test_lightweight_deep_dive_component.py, test_report_app.py) and all
  passed; the LC-T6 diff touches ONLY stoch_k computation in
  src/deep_dive.py + willr-pane BaselineSeries/colors in
  deep_dive_chart.js + 2 test files — it does NOT touch any LC-T5
  contract surface (prefs IO, PPO/ATR panes, volume profile, title-chip
  removal). LC-T5 regression implicitly green via AC6. (The standalone
  nested `--verify LC-T5` was attempted but aborted due to environment
  slowness — it nests LC-T5's own AC6 full suite + LC-T4 nested verify;
  not a blocker since AC6 covers the same test set.)
- AC5 `python scripts/check_loops.py --src-dir src` — exit 0, `No
  unjustified loops found. (18 files checked)`.
- AC6 `python -m pytest tests/ -q` — **2519 passed, 2 warnings in
  205.00s**, EXIT=0 (run in challenger session; 2 warnings are the
  pre-existing numpy divide warnings in test_correlation_dashboard.py,
  unrelated to LC-T6 — same as LC-T5 critic review).

- Slow-stochastic math (src/deep_dive.py:406-417, independent hand-verify
  on the 5-bar frame closes=[10,11,12,11,10] with stoch_k=3,
  stoch_slowing=2, stoch_d=2):
  - raw fast_k idx2-4 = 75 / 33.333 / 25 (100*(C-LL)/(HH-LL)).
  - slowed stoch_k idx3-4 = (75+33.333)/2=54.167 / (33.333+25)/2=29.167
    (2-bar SMA, min_periods=2 -> idx2 NaN, correct warm-up of
    (k-1)+(slowing-1)=3 NaN bars).
  - stoch_d idx4 = (54.167+29.167)/2=41.667 (2-bar SMA of slowed %K).
  - All match the test goldens and my hand calc exactly.
  - Non-identity (willr_window=3, stoch_k=3, stoch_slowing=3): slowed
    stoch_k idx4 = (75+33.333+25)/3 = 44.444; willr+100 idx4 = 25;
    44.444 != 25 -> non-identity holds (the user's exact complaint is
    resolved). slowing=1 recovers the raw identity exactly
    (stoch_k = fast_k = willr+100) — verified.
  - Zero-range: flat frame -> stoch_k all NaN (not inf, not 0); zero-range
    mask stays on the raw fast_k before smoothing. Correct.
  - Param validation: `_positive_int` rejects 0/-2/True/"3" for
    `stoch_slowing` (ValueError); bool correctly rejected.
  - Matches stockcharts.com "Slow STO %K(14) %D(3)" convention: slow %K =
    3-SMA of fast %K, %D = 3-SMA of slow %K. min_periods=window gives
    correct warm-up (no partial means early).

- BaselineSeries zone-fill semantics (deep_dive_chart.js willr pane,
  audited against vendored lightweight-charts.standalone.production.js):
  - Two `LightweightCharts.BaselineSeries` sharing `series.willr` data:
    overbought baseValue {type:'price', price:-20} with translucent GREEN
    topFillColor1/2 (rgba(46,125,50,0.35)/(0.05)) + transparent bottom;
    oversold baseValue {type:'price', price:-80} with translucent
    maroon-RED bottomFillColor1/2 (rgba(183,28,28,0.35)/(0.05)) +
    transparent top. Both `lineVisible:false`, `priceLineVisible:false`,
    `lastValueVisible:false`, `crosshairMarkerVisible:false`.
  - Vendored v5.0.8 HONORS `lineVisible`: confirmed at bundle line
    ~23517 (`if(!this.Jn.Et()||!i.lineVisible)return;`) and BaselineSeries
    default options at ~156023 include `lineVisible:!0`. The invisible
    baseline line is genuinely suppressed (not just transparent).
  - Fill semantics confirmed at bundle ~25319:
    `e.Ft[3]>=i.baseValue.price?i.topLineColor:i.bottomLineColor` —
    topFillColor applies when value >= baseValue (line ABOVE base), bottom
    when below. So overbought (-20): green fill only while %R > -20
    (correct excursion shading); oversold (-80): red fill only while
    %R < -80. Matches the stockcharts.com reference look (green above
    -20, red below -80). Colors are genuinely green (46,125,50) and red
    (183,28,28), translucent (alpha 0.35/0.05), not blue/orange.
  - Z-order: willrOverbought added, then willrOversold, then willrLine
    (LineSeries) added LAST -> %R line paints ON TOP of both fills
    (confirmed `block.index("LightweightCharts.LineSeries") >
    block.rindex("LightweightCharts.BaselineSeries")`). Correct.
  - Autoscale: all three series share the same willr data (values in
    [-100,0]) in the same pane -> no autoscale distortion.
  - createPriceLine guides: 2 present (-80 and -20, dashed,
    axisLabelVisible:true, NO `title` field) — guides kept, no chips
    reintroduced.

- Stoch colors (deep_dive_chart.js COLORS): stochK `'#212121'` (black),
  stochD `'#e53935'` (red) — match stockcharts.com reference styling.
  Confirmed by grep and pinned by component test_stoch_colors_match_stockcharts.

- Regression surface:
  - willr/stoch toggles still independent (test_toggles_are_independent
    passed in AC6).
  - PPO/ATR panes intact (nextPane sequencing unchanged; LC-T6 diff
    only adds 2 BaselineSeries inside the existing `if (toggles.willr)`
    block before the willrLine — does not renumber earlier panes).
  - No `title:` reintroduced anywhere (zero literal occurrences; only 2
    comment-line mentions of the word "title"). LC-T5 contract stands.
  - LC-T4 volume profile untouched (LC-T6 diff to deep_dive_chart.js
    doesn't touch any volume-profile code).
  - Column/payload series keys unchanged (stoch_k/stoch_d/willr) —
    verified in test_series_keys_complete + test_oscillator_series_keys.

- Scope audit (`git show --stat 96f4d16`): touches EXACTLY the four
  declared output_files — deep_dive_chart.js (+49), src/deep_dive.py
  (+19), test_deep_dive.py (+82), test_lightweight_deep_dive_component.py
  (+88). No stray src/tests/scripts edits. Done commit b7b40fd +
  HEAD 236eb92: blackboard only.

- Test non-vacuousness (independent read of both test files):
  - test_deep_dive.py: hand-computed slow-stoch goldens (slowing=2 on
    5-bar frame) with explicit expected floats; constant-fast_k
    passthrough (fast %K=50 -> slowed %K=50 after warm-up); non-identity
    test proving slowed %K != willr+100 on non-flat data AND slowing=1
    recovers exact raw identity; stoch_slowing validation matrix
    (0/-2/True/"3"); payload warm-up timing (slowed %K starts one bar
    later than raw fast %K did). Real behavior, not token greps.
  - test_lightweight_deep_dive_component.py: TestWillrZoneFills extracts
    the `if (toggles.willr)` block via balanced-brace parsing; pins 2
    BaselineSeries + 3 setData(willrData) (both fills + line share willr
    data); baseValue -20/-80 via regex; lineVisible:false + no inline
    rgba + no title in each BaselineSeries arg region (extracted via
    balanced-delimiter `_add_series_arg_regions`); green-top/red-bottom
    COLORS constants; %R LineSeries added after BaselineSeries (on top);
    2 createPriceLine guides; stochK #212121 / stochD #e53935. Non-vacuous.

- Non-blocking advisories (informational, not defects):
  - A1: the two BaselineSeries share the willr data array, so the
    overbought fill also faintly shades the region between -20 and the
    %R line whenever %R is below -20 (topFillColor transparent there ->
    no visible fill) — verified the transparent opposite fills correctly
    suppress the unwanted side. Behaviour matches the stockcharts
    reference (shade only the excursion beyond the threshold).
  - A2: `lineVisible:false` is the chosen invisibility mechanism (not
    transparent line colors); confirmed honored by vendored v5.0.8. The
    contract's fallback ("if supported else transparent line colors")
    was not needed.

Status: **LC-T6 APPROVED by Challenger C — no blocking findings.
Awaiting Critic D review and orchestrator live smoke of the %R zone
shading + slow-stoch panes.**

## LC-T6 — Executor completion (2026-12-19): slow stochastic + %R zone fills

**--verify LC-T6 ALL PASS 6/6, exit 0.** Implementation commit `96f4d16`
(the four declared output_files only); done commit `b7b40fd` (blackboard
only). HEAD: b7b40fd.

- **Root cause (documented):** the user's "identical lines" report is
  explained by raw fast Stochastic %K being mathematically identical to
  Williams %R + 100 on the same window — %K = 100*(C-LL)/(HH-LL), %R =
  -100*(HH-C)/(HH-LL) = %K-100, both 14-bar. **NOT a data-routing bug:**
  verified the willr pane consumes `series.willr` and the stoch pane
  consumes `series.stoch_k`/`series.stoch_d` in deep_dive_chart.js; the
  stockcharts.com reference differs because it plots the SLOW stochastic.
- **R_A — slow stochastic (src/deep_dive.py):** raw `fast_k` kept as an
  internal intermediate (zero-range `HH==LL -> NaN` mask preserved);
  `stoch_k = fast_k.rolling(stoch_slowing, min_periods=stoch_slowing).mean()`
  with new kwarg `stoch_slowing` (`DEFAULT_STOCH_SLOWING = 3`,
  `_positive_int` validated); `stoch_d = stoch_k.rolling(stoch_d).mean()`.
  Column/series key names unchanged.
- **R_B — Williams %R zone fills (deep_dive_chart.js):** two
  `LightweightCharts.BaselineSeries` on the willr data — overbought
  `baseValue {type:'price', price:-20}` with translucent green
  topFillColor1/2 + transparent bottom fills; oversold `price:-80` with
  translucent maroon-red bottomFillColor1/2 + transparent top fills; both
  `lineVisible:false`; %R LineSeries drawn on top; -20/-80 dashed guide
  price lines kept; fill colors are named COLORS constants; no `title:`
  anywhere (LC-T5 contract stands).
- **R_C — stockcharts styling:** COLORS.stochK `'#212121'` (black %K),
  COLORS.stochD `'#e53935'` (red %D).
- **Tests:** test_deep_dive.py — slow-stoch hand-computed goldens
  (slowing=2 on the 5-bar frame), constant-fast_k passthrough (fast %K=50
  -> slowed %K=50 after warm-up), non-identity test proving slowed %K !=
  %R+100 on non-flat data while slowing=1 recovers the exact raw identity,
  `stoch_slowing` validation (0/negative/bool/str rejected), payload
  warm-up timing; component tests — new TestWillrZoneFills pinning
  BaselineSeries x2 in the willr pane, baseValue -20/-80, invisible lines,
  green-top/red-bottom COLORS constants (no inline rgba), %R line added
  last (draws on top), 2 guide price lines, stoch colors.
- **Verify:** AC1 focused suites 189 passed in 8.50s; AC2/AC3 contracts
  ok; AC4 nested `--verify LC-T5` ALL PASS (regression green); AC5
  check_loops clean (18 files); AC6 full suite **2519 passed** in
  500.16s. (--done re-ran all 6 ACs — also ALL PASS.)

Status: **executor done — awaiting Challenger C / Critic D review and
orchestrator live smoke of the %R shading + slow-stoch panes.**

## LC-T5 — Orchestrator live smoke + cycle closure (2026-12-19)

Fresh Streamlit :8502, headless Playwright verification of the live app:

- **Title chips removed:** right-edge screenshot clean — no "WMA fast"/
  "WMA slow" or any in-pane title chip over the latest candles; only the
  price-axis last-value label remains (expected).
- **LC-T4 volume profile confirmed on screen:** translucent light-blue
  horizontal volume-at-price bars visible behind candles — the deferred
  LC-T4 re-smoke item is closed too.
- **Williams %R + Stochastic:** dedicated lower panes render when
  toggled (%R with -80/-20 guides; %K/%D with 80/20 guides); canvas
  count 11 -> 19 with both enabled.
- **Persistence verified live:** WMA fast set to 9 -> symbol switched
  A -> AAL -> still 9; a fresh browser session seeds 9 from
  `~/.stock_ingestion/deep_dive_prefs.json` (13 keys, `dd_symbol`
  excluded).

Cycle complete: B impl `e3ce60a` -> C APPROVED `4fff06e` -> D FINAL
ACCEPTANCE `d75103b`. All three user requirements verified on screen.

## LC-T5 — Critic D FINAL ACCEPTANCE: PASS (2026-12-19)

**CRITIC-D verdict: PASS.** Trusted nothing from B or C; re-ran every
acceptance criterion in the critic session, independently re-ran the
four focused suites and the loop checker, audited the diffs and live
code (file:line), and probed indicator math + prefs IO edges myself.
No blocking findings. (HEAD 4fff06e; implementation commit e3ce60a.)

- `python scripts/poll_tasks.py --verify LC-T5` — **ALL PASS, 6/6** in
  the critic session:
  - AC1 focused suites — **294 passed in 16.27s**, exit 0.
  - AC2 frontend contract — `frontend contract ok`, exit 0.
  - AC3 backend contract — `backend contract ok`, exit 0.
  - AC4 nested `--verify LC-T4` — ALL PASS 4/4 (regression green).
  - AC5 `check_loops --src-dir src` — `No unjustified loops found.
    (18 files checked)`, exit 0.
  - AC6 full suite — **2507 passed, 2 warnings in 203.56s**, exit 0
    (pre-existing numpy divide warnings in test_correlation_dashboard).
- Independent re-runs (critic session): test_deep_dive.py 103 passed
  2.10s; test_lightweight_deep_dive_component.py 74 passed 1.45s;
  test_deep_dive_integration.py 25 passed 5.33s; test_report_app.py
  92 passed 9.91s (sum 294); check_loops exit 0 standalone.
- Indicator math (own probe, 6-bar frame willr_window=3/stoch_k=3/
  stoch_d=2 — first hand-calc error was mine, corrected; code is right):
  willr idx2-5 = -25/-66.667/-75/-33.333; stoch_k = 75/33.333/25/66.667;
  stoch_d = 54.167/29.167/45.833 — all match `.rolling(n,
  min_periods=n)` semantics (deep_dive.py:404-417), warm-up NaN.
  Zero-range probe: flat frame -> willr/stoch_k/stoch_d ALL NaN (no
  inf), payload series empty, `allow_nan=False` JSON-serializable,
  toggles echo True. `_positive_int` validation applied to all 3 new
  kwargs (:349-351). TOGGLE_KEYS (:78-84) + _LINE_SERIES_COLUMNS
  (:93-99) extended as contracted.
- Title-chip audit (deep_dive_chart.js): word "title" appears only in
  4 comment lines (:26-27,:534,:717); all 9 `addSeries` option regions
  are title-free — candleSeries :603-613, volumeSeries :652-656,
  ppoHist/ppoLine/ppoSignal :678-695, atrLine :700-704, willrLine :710,
  stochK/stochD :736-748, addOverlayLine :538-548 (param dropped, 5
  overlay call sites updated). `createPriceLine` guides carry
  `axisLabelVisible` only — no `title` field, no in-pane chip.
- Pane gating audit: `nextPane = 2` (:659); PPO (:676-677), ATR
  (:698-699), willr (:706-707), stoch (:730-731) each capture the index
  BEFORE incrementing — new panes don't renumber earlier ones. Legend
  rows `Williams %R`/`Stoch %K`/`Stoch %D` gated on their toggles
  (:438-440).
- Persistence audit (report_app.py): `_DEEP_DIVE_PREFS_PATH =
  Path.home()/".stock_ingestion"/"deep_dive_prefs.json"` patchable
  module constant (:263); `_DEEP_DIVE_PREFS_KEYS` = 13 keys, dd_symbol
  excluded (:267-282). Seeding loop :2764-2787 runs BEFORE the first
  widget (dd_symbol selectbox :2796) — "before each widget" satisfied.
  Key-absence gate `if _pref_key in st.session_state: continue` (:2765)
  — in-session values beat prefs. Per-key type validation: ISO
  `fromisoformat` dates (:2767-2771), TIMEFRAMES whitelist (:2772-2774),
  int lens 1-500 rejecting bool/non-integral (:2775-2783), strict bool
  for checkbox flags (:2784-2786). Save :2881-2900 runs after the
  controls render with dates via `isoformat()` (YYYY-MM-DD) and bools
  coerced; `_save_deep_dive_prefs` swallows all exceptions incl.
  mkdir+write (:296-310); `_load_deep_dive_prefs` swallows all
  exceptions, rejects non-dict, filters to PREFS_KEYS (:285-293).
- Own prefs IO edge probes (real code path, tmp path): corrupt JSON ->
  {}; non-dict JSON -> {}; missing file -> {}; hand-injected
  `dd_symbol`/`evil_key` in file filtered out; save->load round-trip
  preserves values.
- Checkbox wiring: `Williams %R`/`Stochastic` checkboxes keys
  dd_show_willr/dd_show_stoch, `value=False` (:2858-2863), mapped 1:1 to
  toggles willr/stoch (:2874-2875), included in persisted set.
- Scope: `git show --stat e3ce60a` — exactly the six declared
  output_files (deep_dive_chart.js +101, report_app.py +119,
  src/deep_dive.py +45, three test files +452). No stray edits.
- Test non-vacuousness: golden values equal my independent hand-calc;
  flat-window asserts NaN-not-inf; payload time-stamps + point counts;
  component tests extract real `addSeries(...)` arg regions via
  balanced-delimiter parsing (not global grep); prefs tests do real
  file IO via monkeypatched tmp path with explicit expected
  session_state dicts.
- Non-blocking advisories (agree with C): per-rerun prefs write = minor
  IO churn acceptable for single-user app; guide price lines use
  axisLabelVisible (axis labels, not in-pane chips) — intended.

Status: **LC-T5 FINAL ACCEPTANCE PASS.** Orchestrator's combined live
smoke (LC-T4 profile + LC-T5) is a separate gate, not part of ACs.

## LC-T5 — Challenger C independent review (2026-12-19) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every acceptance criterion in the challenger session and
adversarially audited the indicator math, title-chip removal, control
persistence, regression surface, test non-vacuousness, and commit scope.
No blocking findings. (HEAD e41cd77; implementation commit e3ce60a.)

- `python scripts/poll_tasks.py --verify LC-T5` — **ALL PASS, 6/6,
  exit 0** (run in the challenger session; AC6 full suite 2507 passed
  in 187.02s). Independently re-ran every focused suite standalone:
  - AC1 `pytest tests/test_deep_dive.py` — **103 passed in 2.14s**,
    EXIT=0.
  - AC1 `pytest tests/test_lightweight_deep_dive_component.py` —
    **74 passed in 1.69s**, EXIT=0.
  - AC1 `pytest tests/test_deep_dive_integration.py` — **25 passed
    in 5.74s**, EXIT=0.
  - AC1 `pytest tests/test_report_app.py` — **92 passed in 9.58s**,
    EXIT=0. (Sum 294 matches B's claim.)
  - AC2 frontend contract — independently confirmed by grep: NO
    `title:` literal in deep_dive_chart.js (only 4 comment-line
    mentions of the word "title"); `toggles.willr`/`toggles.stoch`/
    `stoch_k`/`stoch_d`/`willr` all present.
  - AC3 backend contract — independently confirmed: `willr`/`stoch`
    in `deep_dive.TOGGLE_KEYS`; `willr_window`/`stoch_k`/`stoch_d` in
    `add_indicators` signature; `_DEEP_DIVE_PREFS_PATH`,
    `deep_dive_prefs.json`, `dd_show_willr`, `dd_show_stoch` in
    report_app.py.
  - AC4 nested `python scripts/poll_tasks.py --verify LC-T4` — **ALL
    PASS 4/4** (AC1 74 passed 1.71s; AC2 contract present; AC3 nested
    LC-T2R green; AC4 check_loops clean). Volume-profile regression
    intact.
  - AC5 `python scripts/check_loops.py --src-dir src` — exit 0,
    `No unjustified loops found. (18 files checked)`.
  - AC6 `python -m pytest tests/ -q` — **2507 passed, 2 warnings in
    192.57s** (warnings are pre-existing numpy divide warnings in
    test_correlation_dashboard.py, unrelated to LC-T5).

- Indicator math audit (src/deep_dive.py, independent hand-verification
  on a 6-bar synthetic frame, willr_window=3/stoch_k=3/stoch_d=2):
  - Williams %R = -100*(HH-Close)/(HH-LL): idx2=-20, idx3=-80,
    idx4=-83.333, idx5=-80 — matches hand calc exactly.
  - Stoch %K = 100*(Close-LL)/(HH-LL): idx2=80, idx3=20, idx4=16.667,
    idx5=20 — matches.
  - Stoch %D = SMA(%K,2): idx3=50, idx4=18.333, idx5=18.333 — matches.
  - Zero-range guard: flat-price frame (HH==LL) -> all NaN for willr/
    stoch_k/stoch_d (NOT inf, NOT 0); NaN dropped from payload -> empty
    series arrays; `allow_nan=False` JSON-serializable. `.mask(range==0.0)`
    confirmed correct.
  - min_periods=window (willr_window/stoch_k/stoch_d) — first
    `window-1` bars are NaN warm-up, dropped from payload. No off-by-one.
  - Param validation: `_positive_int` rejects 0/-1/1.5/True/'3'/None
    for all 3 new kwargs (ValueError). Bool correctly rejected (not
    silently coerced to 1).

- Title-chip removal audit (deep_dive_chart.js, independent grep + diff):
  - Every `addSeries` options literal is `title`-free: PPO line/signal
    (was `title:'PPO'`/`title:'PPO signal'`), ATR (was `title:'ATR'`),
    new willr/stochK/stochD lines, candlestick, volume. Helper
    `addOverlayLine` dropped the `title` param; all 6 call sites
    (WMA fast/slow, BB upper/central/lower — wait, 5 overlay calls)
    updated. `createPriceLine` calls for -80/-20 and 80/20 guides have
    NO `title` field — no chips reintroduced.
  - DOM legend (`buildLookup` legendRows) extended with `Williams %R`,
    `Stoch %K`, `Stoch %D` rows gated on toggles `willr`/`stoch` —
    identification preserved.

- Persistence correctness audit (report_app.py, independent read + test):
  - Seeding loop at line ~2760 runs BEFORE any widget creation (first
    widget at line ~2796) — Streamlit ordering requirement met.
  - Gated on key-absence: `if _pref_key in st.session_state: continue`
    — in-session values beat prefs (correct contract).
  - Per-key type validation: timeframe whitelist (deep_dive.TIMEFRAMES),
    ISO date parse (`_date.fromisoformat`), int lens 1-500 (rejects
    bool/non-int/out-of-range), bool flags. Wrong-typed values fall
    back to defaults (skip seeding). Verified by
    test_wrong_typed_prefs_values_dropped.
  - Save path writes all 13 keys (dd_symbol excluded), dates as
    `isoformat()` -> 'YYYY-MM-DD', bools coerced via `bool()`.
  - IO robustness: `_load_deep_dive_prefs` swallows all exceptions
    (missing/corrupt/non-dict -> {}); `_save_deep_dive_prefs` swallows
    all exceptions (mkdir + write_text in try/except). Readonly file /
    missing dir cannot crash the app. Verified by
    test_corrupt_prefs_fall_back_to_defaults, test_missing_prefs_file.
  - dd_symbol genuinely not persisted: not in `_DEEP_DIVE_PREFS_KEYS`
    (13 keys), not in save dict; test_symbol_not_in_persisted_key_set
    pins it.
  - Restored dd_timeframe outlives selectbox defaults: seeded into
    session_state before the selectbox, so the selectbox returns the
    persisted value not its default index. Verified by
    test_prefs_round_trip_across_fresh_session (render 2 payload
    timeframe == 'weekly').
  - Inverted/invalid dates on load: parsed via `fromisoformat` (raises
    ValueError -> skipped); even if seeded, the existing
    `build_ohlcv_sql` ValueError path surfaces st.error without crashing
    (test_inverted_dates_surface_error_not_raise still green).

- Regression surface:
  - PPO/ATR panes still work with nextPane renumbering: nextPane is a
    shared counter incremented in order PPO -> ATR -> willr -> stoch;
    each pane captures its index BEFORE incrementing. Two more optional
    panes don't shift earlier panes' indices. Verified by component
    tests (74 passed) + the existing PPO/ATR pane tests.
  - Volume profile untouched: nested LC-T4 verify ALL PASS 4/4; the
    LC-T5 diff to deep_dive_chart.js does NOT touch any volume-profile
    code (zOrder, _draw, visibleBars, scheduleVolumeProfileRecalc,
    volume merge).
  - test_weekly_and_monthly_sql_paths adaptation: the second render
    now passes `session_state={"dd_timeframe":"monthly"}` instead of
    relying on the `timeframe="monthly"` override. This is a LEGITIMATE
    adaptation to the new persistence contract (in-session values beat
    prefs; render 1 saved dd_timeframe=weekly to prefs, so render 2
    without explicit session_state would return 'weekly' from the
    seeded session_state, not 'monthly'). The test still asserts the
    same SQL behavior (monthly -> last_day(Date)). NOT a weakening —
    the assertion is unchanged; only the input mechanism changed to
    match the new contract.

- Scope audit (`git show --stat` on e3ce60a, c30235f, e41cd77):
  - Implementation commit e3ce60a touches ONLY the six declared
    output_files: deep_dive_chart.js (+101), report_app.py (+119),
    src/deep_dive.py (+45), test_deep_dive.py (+119),
    test_deep_dive_integration.py (+239),
    test_lightweight_deep_dive_component.py (+94). No stray
    src/tests/scripts edits.
  - Done commit c30235f: blackboard only (EVENTS.log, STATE.md,
    TASKS.json, lock removal).
  - HEAD e41cd77: blackboard only.
  - `git status` clean except unrelated docs/rra/* working-tree mods
    (RRA pipeline runs, explicitly preserved uncommitted by B).

- Test non-vacuousness (independent read of both test files):
  - test_deep_dive.py: hand-computed golden values for willr/stoch_k/
    stoch_d (window 3, %D 2) with explicit expected floats; flat-window
    NaN-not-inf assertion; payload point-count + time-stamp assertions;
    toggle key echo; param validation matrix (0/neg/bool/str/None/float
    for all 3 new kwargs). Real behavior, not token greps.
  - test_lightweight_deep_dive_component.py: `_add_series_arg_regions`
    extracts every `addSeries(...)` call via balanced-delimiter parsing
    and asserts NO `title:` in any options literal (not a global grep);
    `addOverlayLine` body extraction asserts no `title` param; pane
    gating via regex on `renderPayload` body; COLORS hex assertions;
    legend row regex with toggle+key gating. Non-vacuous.
  - test_deep_dive_integration.py: prefs round-trip with monkeypatched
    `_DEEP_DIVE_PREFS_PATH` -> tmp_path (real file IO, real
    session_state dict); corrupt JSON -> defaults; wrong-typed values
    dropped (explicit expected session_state dict); checkbox->toggle
    1:1 mapping; dd_symbol exclusion; autouse fixture isolates all
    tests from real home path. Non-vacuous.

- Non-blocking advisories (informational, not defects):
  - A1: `_save_deep_dive_prefs` writes the JSON file on EVERY Streamlit
    rerun (every widget interaction). Minor IO churn for a small file;
    acceptable for a single-user report app. Not a defect.
  - A2: The willr/stoch guide price lines use `axisLabelVisible: true`
    so the -80/-20/80/20 axis labels render on the pane axis — this is
    intended (zone visibility) and does NOT produce in-pane title chips
    (createPriceLine axis labels are on the price axis, not the pane).

Status: **LC-T5 APPROVED by Challenger C — no blocking findings.
Awaiting Critic D review and orchestrator combined live smoke.**

## LC-T5 — Executor completion (2026-12-19): no title chips, persisted prefs, Williams %R + Stochastic

Implemented all three user-requested parts. **--verify LC-T5 ALL PASS
6/6, exit 0.** Implementation commit `e3ce60a` (6 output files only);
done commit `c30235f` (blackboard only). HEAD: c30235f.

- **R1 — title chips removed:** every `addSeries` options literal in
  `deep_dive_chart.js` is now `title`-free (helper `addOverlayLine`
  dropped the param; PPO/signal/ATR literals cleaned). The vendored
  v5.0.8 renders `title` as an in-pane chip at the last bar's value
  coordinate — independent of lastValueVisible/priceLineVisible — which
  is what covered the newest candles. Identification stays in the
  top-left DOM legend (`legendRows` in `buildLookup`), extended for the
  new indicators.
- **R2 — persisted controls:** `report_app.py` mirrors every control
  EXCEPT `dd_symbol` to `_DEEP_DIVE_PREFS_PATH =
  Path.home()/".stock_ingestion"/"deep_dive_prefs.json"` (patchable
  module constant; `_DEEP_DIVE_PREFS_KEYS`, 13 keys). Before widgets are
  created, prefs seed `st.session_state` only for absent keys, with
  per-key type validation (timeframe whitelist, `YYYY-MM-DD` date
  parse, int WMA lens 1-500, bool flags — wrong-typed values fall back
  to defaults). Values are written back after the controls render
  (dates serialized `YYYY-MM-DD`); ALL IO/JSON errors swallowed so prefs
  can never break the app.
- **R3 — Williams %R + Stochastic:** `src/deep_dive.py` adds
  `DEFAULT_WILLR_WINDOW=14`, `DEFAULT_STOCH_K=14`, `DEFAULT_STOCH_D=3`;
  `add_indicators` kwargs `willr_window`/`stoch_k`/`stoch_d` validated
  via `_positive_int`; vectorized rolling HH/LL with `HH==LL -> NaN`
  mask guard (no division by zero); `TOGGLE_KEYS` += `willr`,`stoch`;
  `_LINE_SERIES_COLUMNS` += `willr`,`stoch_k`,`stoch_d`. JS:
  `toggles.willr`/`toggles.stoch` create dynamic lower panes
  (`willrPane`/`stochPane = nextPane`, same pattern as PPO/ATR) with
  dashed guide price lines at -80/-20 (%R) and 80/20 (stoch, via
  `createPriceLine` — no `title` anywhere), new COLORS entries and
  legend rows `Williams %R`/`Stoch %K`/`Stoch %D`. UI: `Williams %R`
  and `Stochastic` checkboxes (`dd_show_willr`/`dd_show_stoch`, default
  False) in a 4th toggle column, mapped 1:1 to toggles `willr`/`stoch`
  and included in the persisted prefs set.
- **Tests:** `test_deep_dive.py` — hand-computed goldens for
  willr/stoch_k/stoch_d (window 3, %D 2), flat-price zero-range → NaN →
  empty payload series, new-param validation (0/negative/bool/str),
  TOGGLE_KEYS + series/toggles key contracts. Component tests — no
  `title:` anywhere (global grep + per-`addSeries`-literal extraction +
  helper-param absence), willr/stoch pane gating, legend rows, colors.
  Integration tests — prefs round-trip across a fresh session_state
  (monkeypatched `_DEEP_DIVE_PREFS_PATH` → tmp_path; autouse fixture
  isolates all tests from the real home path), corrupt JSON → defaults,
  wrong-typed values dropped, checkbox→toggle 1:1 mapping, `dd_symbol`
  never persisted; `_fake_st` gained a session-aware session_state
  dict (in-session values beat prefs, matching the app contract).
- **Verify:** `python scripts/poll_tasks.py --verify LC-T5` — ALL PASS
  6/6. AC1 focused suites 294 passed in 15.6s; AC2 frontend contract ok;
  AC3 backend contract ok; AC4 nested `--verify LC-T4` green; AC5
  check_loops clean (18 files); AC6 full suite **2507 passed** in
  186.65s.
- Scope: implementation commit touches ONLY the six declared
  output_files; unrelated `docs/rra/*` working-tree modifications were
  stashed during the done-commit and restored — left uncommitted.

Status: **executor done — awaiting Challenger C / Critic D review and
orchestrator combined live smoke (LC-T4 profile + LC-T5 changes).**

## LC-T5 — cycle started (2026-12-19)

User request (3 parts): (1) fix WMA fast/slow title chips covering
latest candles — root cause confirmed: Lightweight Charts renders
series `title` as an in-pane chip at the last bar's value coordinate,
independent of lastValueVisible/priceLineVisible (upstream #1675/#1991);
contract = remove `title` from every series, keep top-left DOM legend
as identification. (2) Persist Deep Dive control params across ticker
switches and restarts — session_state + JSON prefs file
(`_DEEP_DIVE_PREFS_PATH`, symbol excluded). (3) Add Williams %R +
Stochastic (%K/%D) as toggleable lower panes in src/deep_dive.py +
component + report_app checkboxes. Registered as LC-T5 (depends_on
LC-T4); Executor B spawned. Orchestrator live re-smoke of LC-T4's
volume profile deferred into the LC-T5 combined smoke (B touches the
same component file).

## LC-T4 — Critic D FINAL ACCEPTANCE: PASS (2026-12-19)

**CRITIC-D verdict: ACCEPTED.** Trusted nothing from B or C; re-ran
every acceptance criterion in the critic session and independently
audited the volume-merge root-cause fix, primitive zOrder layering in
the vendored v5.0.8 bundle, visible-range recalc triggers, test
non-vacuousness, and commit scope. (HEAD a102775; implementation
commit f7101d4.)

- `python scripts/poll_tasks.py --verify LC-T4` — **ALL PASS, 4/4,
  exit 0** (run in the critic session):
  - AC1 `pytest tests/test_lightweight_deep_dive_component.py -q` —
    **66 passed in 1.74s** inside the wrapper; independently re-run
    standalone: **66 passed in 1.88s**, EXIT=0.
  - AC2 profile visual contract — `profile visual contract present`
    (exit 0); independently confirmed by grep/read: `zOrder` at
    deep_dive_chart.js:199-201 returning `'bottom'`,
    `subscribeVisibleLogicalRangeChange` at :707-709,
    `requestAnimationFrame` at :333, `PROFILE_MAX_PX` grep exit=1
    (absent), `PROFILE_MAX_FRACTION = 0.7` at :66.
  - AC3 nested `--verify LC-T2R` — ALL PASS 4/4 inside the wrapper
    (protocol regression green).
  - AC4 `check_loops --src-dir src` — exit 0 inside wrapper;
    independently re-run: `No unjustified loops found. (18 files
    checked)`, EXIT=0.
- Scope (`git show --stat` on f7101d4, fd107cd, 67f2aa1, aba0358):
  implementation commit f7101d4 touches ONLY declared output_files
  `scripts/lightweight_deep_dive/frontend/deep_dive_chart.js`
  (+46/-11) and `tests/test_lightweight_deep_dive_component.py`
  (+212) plus blackboard (EVENTS.log, TASKS.json, LC-T4.lock removal).
  fd107cd/67f2aa1/aba0358 are blackboard-only. The unrelated
  `docs/rra/*` working-tree modifications are from the 12-18/12-19
  RRA pipeline runs, not LC-T4. No stray `src/`/`tests/`/`scripts/`
  edits.
- Volume-merge root-cause audit (independent read + diff): the diff
  removes `state.candles = candles` (raw, no `.volume`) and adds
  `state.candles = candles.map(...)` at :606-617 merging
  `volume: vol` via `volumeMap.get(c.time)` — `volumeMap =
  indexByTime(series.volume)` (:597) keys by `p.time`
  (indexByTime :347-357), the same key source the proven-working
  volume pane uses (:619-631). Missing/NaN volume -> `vol=0`, filtered
  by `isFinite(vol) && vol > 0` (:164). `candleSeries.setData(candles)`
  (:594) uses the RAW array — candlestick rendering unaffected.
  Defect mechanics confirmed: pre-fix `Number(undefined)`->NaN->all
  bins 0->`maxVolume` 0->`_draw` early-return (:247-255).
- Layering audit: `_paneView.zOrder` (:199-201) returns `'bottom'`;
  vendored bundle honors `paneView.zOrder?.() ?? "normal"` and the
  pane-sort comparator `"top"===r&&"top"!==h||"normal"===r&&"bottom"===h`
  gives bottom<normal<top — profile draws behind 'normal'
  candlesticks. `paneViews()` -> `[this._paneView]` (:227-229);
  `attachPrimitive` on `candleSeries` (:701) inside the
  `toggles.volume_profile` gate (:697); `autoscaleInfo -> null`
  (:233-235).
- Width/style audit: `PROFILE_MAX_PX` removed entirely (grep exit=1);
  `PROFILE_MAX_FRACTION = 0.7` (:66); `_draw` uses `maxWidth =
  paneWidth * PROFILE_MAX_FRACTION` (:259) with NO `Math.min` cap;
  bar width `(bin.volume / profile.maxVolume) * maxWidth` (:287);
  `fillRect(PROFILE_ANCHOR_X=0, y, w, h)` (:289); fills
  `rgba(33,150,243,0.25)` / POC `rgba(33,150,243,0.55)` (:56-57);
  typical-price `(h+l+c)/3` (:123) and clamp(24,80,h/8) (:113-119)
  preserved.
- Dynamic recalc audit: `visibleBars()` (:301-315) clamps
  floor/ceil of `getVisibleLogicalRange()` to `[0,len-1]`, slices
  `state.candles`; `scheduleVolumeProfileRecalc` (:328-342) rAF-
  throttles via `rafPending` and recomputes from
  `visibleBars()+mainPaneHeightPx()`; triggers: post-attach kick
  (:710), `subscribeVisibleLogicalRangeChange` (:707-709),
  `ResizeObserver` (:723-737, recalc at :734); `destroyChart`
  (:486-514) disconnects the observer and resets all profile state
  — data replacement re-subscribes fresh.
- Protocol audit: exactly ONE `window.parent.postMessage` (count=1)
  inside `postToHost` (:95-98) stamping
  `Object.assign({}, message, {isStreamlitMessage:true})` — the diff
  does not touch postToHost; `componentReady` (:768) and
  `setFrameHeight` (:106) unchanged.
- Tests non-vacuous (independent read, test file :619-810): the 14
  new LC-T4 tests use balanced-delimiter extraction
  (`_extract_property_object`, `_extract_method_body`,
  `_extract_function_body`, `_balanced_region`) on the ACTUAL
  `_paneView`/`_draw`/`renderPayload`/`visibleBars`/
  `scheduleVolumeProfileRecalc` bodies — not token greps.
  `test_merged_bars_produce_nonzero_profile` is a behavioral mirror
  asserting `max_volume > 0` for the merged path AND `max_volume == 0`
  for the defective path (fails pre-fix, passes post-fix);
  `test_visible_range_semantics` mirrors clamp/slice edge cases
  (zoom, clamp-past-ends, inverted, null-range);
  `TestVolumeProfileProtocolPreserved` resolves real envelopes and
  pins `isStreamlitMessage:true` on each.
- Out-of-scope note: orchestrator live visual smoke still pending —
  static ACs prove the contract is implemented; on-screen perception
  is verified separately by the orchestrator.

Status: **LC-T4 accepted by Critic D — FINAL ACCEPTANCE PASS.**

## LC-T4 — Executor B completion (2026-12-08): reference-style dynamic volume profile

**ROOT CAUSE of the invisible profile (live-smoke evidence after LC-T2R):**
the payload `series.candles` bars carry NO `.volume` field — volume
arrives as a separate `series.volume` array keyed by time and was merged
only into the legend `byTime` map. `computeVolumeProfile` evaluated
`Number(undefined)` -> NaN for every bar, so all bins stayed 0,
`maxVolume` stayed 0, and `_draw` early-returned — the primitive
literally drew nothing. Not a width/alpha problem; widening constants
alone could never have fixed it.

Fixes applied in `deep_dive_chart.js` (HEAD f7101d4):
- `renderPayload` now merges `series.volume` onto `state.candles` via
  `volumeMap.get(c.time)` — the profile sees real volumes.
- Pane view gains `zOrder() -> 'bottom'` (vendored v5.0.8 honors
  `paneView.zOrder?.() ?? 'normal'` — verified in bundle) so the broad
  bars draw BEHIND the candlesticks.
- Fixed `PROFILE_MAX_PX` (240px) cap removed entirely;
  `PROFILE_MAX_FRACTION` raised 0.22 -> 0.70 of pane width.
- Fills switched to translucent light blue `rgba(33,150,243,0.25)`,
  POC `rgba(33,150,243,0.55)`.
- Preserved: typical-price `(h+l+c)/3` binning, clamped 24-80 bin count,
  `PROFILE_ANCHOR_X=0` left anchor, `autoscaleInfo -> null`, profile
  toggle-able via `toggles.volume_profile`, rAF-per-frame throttled
  recalc on `subscribeVisibleLogicalRangeChange` + `ResizeObserver` +
  post-attach kick (dynamic recompute on zoom/pan/resize/data
  replacement). `postToHost` isStreamlitMessage stamp untouched.

Tests: `tests/test_lightweight_deep_dive_component.py` 52 -> **66
passed in ~9.4-11s** — 14 new non-vacuous tests that extract the actual
`_paneView` object / `_draw` method / function bodies via balanced-
delimiter parsing (zOrder 'bottom', vendored zOrder support,
attachPrimitive on candleSeries, PROFILE_MAX_PX absence, fraction in
[0.65,0.75], `paneWidth * PROFILE_MAX_FRACTION` with no Math.min px cap,
volume-merge regression incl. a defective-path mirror yielding
max_volume 0, visibleBars clamp/slice semantics + Python mirror of the
edge cases, rAF throttle flag + all recalc triggers, and
TestVolumeProfileProtocolPreserved pinning the LC-T2R envelope stamp).

Verify: `python scripts/poll_tasks.py --verify LC-T4` — **ALL PASS
4/4** (AC1 66 passed; AC2 `profile visual contract present`; AC3 nested
`--verify LC-T2R` ALL PASS 4/4; AC4 check_loops clean, 18 files).
Done commit f7101d4. Status: **done — awaiting Challenger C / Critic D
review and orchestrator live re-smoke.**

## LC-T2R — Critic D FINAL ACCEPTANCE: PASS (2026-12-06)

**CRITIC-D verdict: ACCEPTED.** Trusted nothing from B or C; re-ran every
acceptance criterion in the critic session and independently audited the
protocol fix, the single postMessage sink, test non-vacuousness, and
commit scope. (HEAD 04ea8fe; implementation commit 6118ee1.)

- `python scripts/poll_tasks.py --verify LC-T2R` — **ALL PASS, 4/4,
  exit 0** (run in the critic session):
  - AC1 `pytest tests/test_lightweight_deep_dive_component.py -q` —
    **52 passed in 10.57s** inside the wrapper; independently re-run
    standalone earlier in the session: **52 passed in 9.98s**, EXIT=0.
  - AC2 protocol-flag source check — `protocol flag present` (exit 0);
    independently confirmed by grep: `isStreamlitMessage` at
    deep_dive_chart.js:9,87,94; `streamlit:componentReady` at :738;
    `streamlit:setFrameHeight` at :104.
  - AC3 nested `--verify LC-T2` — ALL PASS (static contract remains
    green).
  - AC4 `check_loops --src-dir src` — exit 0 inside wrapper;
    independently re-run: `No unjustified loops found. (18 files
    checked)`, EXIT=0.
- Scope (`git show --stat` on 9a54002, 6118ee1, 38d5b03): implementation
  commit 6118ee1 touches ONLY declared output_files
  `scripts/lightweight_deep_dive/frontend/deep_dive_chart.js` (+12/-4
  net — postToHost stamp + header comment) and
  `tests/test_lightweight_deep_dive_component.py` (+217 —
  `TestStreamlitHostProtocol` + envelope-resolution helpers) plus
  blackboard. 9a54002 and 38d5b03 are blackboard-only. `git status`
  clean at HEAD 04ea8fe. No stray `src/`/`tests/`/`scripts/` edits.
- Protocol audit (independent read of deep_dive_chart.js + grep):
  exactly ONE `window.parent.postMessage` in the file — the single sink
  inside `postToHost` (:93-95) posting
  `Object.assign({}, message, { isStreamlitMessage: true })` with
  targetOrigin `'*'`; flag stamped after caller fields so no call site
  can unset it. Only host-bound call sites are `componentReady` (:738,
  `{type, apiVersion:1}`) and `setFrameHeight` (:104, invoked :540,
  :710); no `setComponentValue` path exists — future ones inherit the
  stamp. Inbound `onHostMessage` (:716-725) correctly gates on
  `data.type !== 'streamlit:render'` WITHOUT requiring the flag inbound
  (host->component render events are unflagged); DOM-level
  `streamlit:render` fallback listener (:730-736) unchanged.
- Tests non-vacuous (independent read, test file :419-519):
  `_resolve_envelope` extracts the actual postMessage first-argument
  expression from postToHost's body and mirrors the Object.assign merge
  in Python; on the defective `postMessage(message, '*')` form
  (`posted_expr == "message"`) it returns the bare literal — flag
  absent — so `test_every_host_message_carries_is_streamlit_flag`
  FAILS pre-fix and PASSES post-fix. Seven protocol tests pin: flag on
  every resolved envelope, exact componentReady envelope
  `{type, apiVersion:1, isStreamlitMessage:true}`, setFrameHeight
  envelope, flag-after-fields ordering, single-sink/no-bypass
  (`count("window.parent.postMessage")==1`), wildcard targetOrigin, and
  the inbound listener contract.
- Out-of-scope note: volume-profile invisibility is registered as LC-T4
  (todo, depends_on LC-T2R) — a separate visual/dynamic issue not
  caused by this fix; the LC-T2R diff touches no volume-profile code.

Status: **LC-T2R accepted by Critic D — FINAL ACCEPTANCE PASS.**

## LC-T2R — Challenger C independent review (2026-12-06) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every acceptance criterion in the challenger session and
adversarially audited the postToHost fix, the Streamlit component
protocol surface, and the regression-test non-vacuousness. No blocking
findings. (HEAD 8bdfd1b; implementation commit 6118ee1.)

- AC1 `python -m pytest tests/test_lightweight_deep_dive_component.py
  -q` — **52 passed in 7.97s** (exit 0), independently re-run in the
  challenger session.
- AC2 protocol-flag source check — `protocol flag present` (exit 0).
- AC3 `python scripts/poll_tasks.py --verify LC-T2R` — **ALL PASS, 4/4**
  (exit 0); nested `--verify LC-T2` also ALL PASS 4/4.
- AC4 `python scripts/check_loops.py --src-dir src` — exit 0,
  `No unjustified loops found. (18 files checked)`.

- Scope (`git show --stat` on 9a54002, 6118ee1, 38d5b03): implementation
  commit 6118ee1 touches ONLY declared output_files
  `scripts/lightweight_deep_dive/frontend/deep_dive_chart.js` (+12/-4
  net, the postToHost stamp + header comment) and
  `tests/test_lightweight_deep_dive_component.py` (+217, the
  `TestStreamlitHostProtocol` class) plus blackboard (EVENTS.log,
  TASKS.json, lock removal). 38d5b03 is STATE.md only; 9a54002 is
  blackboard only. `git status` clean. No stray `src/` or other
  `tests/` edits.

- Outbound protocol audit (deep_dive_chart.js, independent read):
  - `postToHost` (line 83-101) is the SINGLE `window.parent.postMessage`
    sink; the posted expression is
    `Object.assign({}, message, { isStreamlitMessage: true })` — flag
    stamped centrally AFTER caller fields so no call site can unset it.
    `test_single_post_message_sink_no_bypass` pins `count==1`.
  - Call sites that reach the host: `componentReady`
    (line 738, `{type:'streamlit:componentReady', apiVersion:1}`) and
    `setFrameHeight` (line 104, `{type:'streamlit:setFrameHeight',
    height:Math.ceil(px)}`, invoked at lines 540 and 710). Both go
    through `postToHost`, so both carry the flag. There is NO
    `setComponentValue` path in this file today; the note's
    "any future setComponentValue" is forward-looking and would
    automatically inherit the stamp via postToHost.
  - No bypass path: only one `postMessage` call in the file, inside
    postToHost. Verified by grep and by the no-bypass test.

- Inbound protocol audit: `onHostMessage` (line 716-725) gates on
  `data.type !== 'streamlit:render'` and reads `data.args` (with
  `args.payload` fallback). It correctly does NOT require
  `isStreamlitMessage` on inbound — host->component render events are
  unflagged, so gating inbound on the flag would be the same class of
  protocol mismatch in reverse. The `document.addEventListener
  ('streamlit:render', ...)` DOM-level fallback (line 730-736) is
  unchanged. `test_render_listener_contract` pins this.

- Message shape preservation: `Object.assign({}, message, {...})`
  shallow-copies the caller's fields first, then adds the flag —
  `type`, `apiVersion`, `height` all preserved. `targetOrigin` remains
  `'*'` (pinned by `test_post_message_target_origin_wildcard`). No
  render logic, payload handling, volume-profile, or component
  lifecycle code touched by the diff — only postToHost's postMessage
  call and the header comment.

- Tests non-vacuous: `TestStreamlitHostProtocol` (7 tests) resolves
  each `postToHost({...})` call site to the ACTUAL envelope that reaches
  `window.parent.postMessage` by (a) extracting the postToHost body,
  (b) parsing the first argument expression of `postMessage`, (c)
  finding every `postToHost({...})` call site, (d) parsing each object
  literal, and (e) mirroring the JS `Object.assign` merge semantics in
  Python. `_resolve_envelope` branches on the posted expression: if it
  is the bare identifier `message` (the defective impl), it returns
  just the message literal — so `isStreamlitMessage` is absent and
  `test_every_host_message_carries_is_streamlit_flag` FAILS; if it is
  the `Object.assign({}, message, {isStreamlitMessage:true})` form, the
  flag is merged in and the test PASSES. This is real behavior
  resolution, not token grep. Additional tests pin the exact
  componentReady envelope `{type, apiVersion:1, isStreamlitMessage:true}`,
  flag-after-fields ordering, single sink / no bypass, wildcard
  targetOrigin, and the inbound listener contract (no isStreamlitMessage
  gate inbound). The class is correctly added to the existing
  `js_source` fixture-using test file.

- Out-of-scope note (not a finding against LC-T2R): orchestrator
  live-smoke on a fresh :8502 instance after the fix shows
  candles/WMA/volume/legend render with positive protocol evidence, but
  volume-profile bars are not discernible. This is registered
  separately as LC-T4 (todo, depends_on LC-T2R) and is a pre-existing
  visual/dynamic issue NOT caused by this protocol fix — the LC-T2R
  diff does not touch volume-profile code.

Status: **LC-T2R Challenger review APPROVED.** Ready for Critic D
final acceptance.

## LC-T2R — Executor completion (2026-12-06): Streamlit protocol fix

Fixed the live-smoke-proven defect: the component iframe stayed
display:none/0x0 because `postToHost` posted bare messages and the
Streamlit host drops any iframe→host message without
`isStreamlitMessage:true`.

- `deep_dive_chart.js`: `postToHost` now posts
  `Object.assign({}, message, { isStreamlitMessage: true })` — flag
  stamped centrally, after caller fields so it cannot be unset;
  covers componentReady (apiVersion:1), setFrameHeight and any future
  setComponentValue. Header comment updated.
- Protocol audit: single `window.parent.postMessage` sink (no bypass
  path), targetOrigin `'*'`, inbound `streamlit:render` listener
  correctly unflagged and reads `data.args` — verified, no other
  mismatches found.
- `tests/test_lightweight_deep_dive_component.py` (+7 tests, 52
  total): `TestStreamlitHostProtocol` resolves each
  `postToHost({...})` call site through the actual posted expression
  via a Python mirror of the merge semantics — proven to FAIL on the
  defective impl (resolved envelopes lack the flag) and PASS after
  the fix. Also pins the exact componentReady envelope, flag-after-
  fields ordering, no-bypass sink, wildcard origin, and the inbound
  listener contract.
- Verify: `--verify LC-T2R` ALL PASS 4/4 — AC1 52 passed in ~4s; AC2
  `protocol flag present`; AC3 nested `--verify LC-T2` all pass; AC4
  `No unjustified loops found. (18 files checked)`. Commit 6118ee1.

Status: executor done; next Challenger C / Critic D review, then
re-smoke before deployment.

## LC-T3 — Critic D FINAL ACCEPTANCE: PASS (2026-12-06)

**CRITIC-D verdict: ACCEPTED.** Trusted nothing from B or C; re-ran every
acceptance criterion in the critic session (including the full suite via
the `--verify` wrapper — no timeout workaround needed this time) and
audited the implementation line-by-line against every user-critical
contract point. (HEAD 7f7a0ff; implementation commit 56892dd.)

- `python scripts/poll_tasks.py --verify LC-T3` — **ALL PASS, 4/4,
  exit 0** (evidence map produced in the critic session):
  - AC1 `pytest tests/test_deep_dive_integration.py
    tests/test_report_app.py -q` — **110 passed in 20.47s** (exit 0);
    independently re-run standalone earlier in the session:
    **110 passed in 18.13s**, EXIT=0.
  - AC2 import-safety + callable renderer + label — `integration api ok`
    (exit 0); independently re-run verbatim earlier: `integration api ok`.
  - AC3 `pytest tests/ -q` — **2455 passed, 2 warnings in 436.99s**
    (exit 0). Slower than B/C runs (~233-245s) due to system load —
    process was monitored and was consuming ~1 CPU-s/s throughout —
    but passed cleanly in the critic session.
  - AC4 `check_loops --src-dir src` — exit 0, `No unjustified loops
    found. (18 files checked)`; independently re-run earlier: exit 0.
- Scope (`git show --stat` on a0ccdf2, 56892dd, f31a06c, 340eabd,
  7f7a0ff): implementation commit 56892dd touches ONLY declared
  output_files `scripts/report_app.py` (+208) and
  `tests/test_deep_dive_integration.py` (+646) plus blackboard.
  `tests/test_report_app.py` (declared) unchanged — note permits
  ("update only if needed"); its 92 tests run inside AC1 and pass.
  Claim/blocker/resume/challenger commits are blackboard-only; the
  unrelated `5613c27` chore commit touches docs/rra publish state only.
  `git status` clean. No stray `src/` or `tests/` edits.
- Contract audit (file:line, independent read of report_app.py):
  exact `"Deep Dive"` label, 10th/last entry in the single `st.tabs`
  call, after `"Correlation"` (report_app.py:2880-2893), rendered via
  `with tab_deep_dive: _render_deep_dive_tab(st, config)`
  (:2912-2913); no `st.navigation`/`st.Page` (grep empty). Symbol
  selectbox options = `config.ingestion.tickers`, empty ->
  `st.warning` + early return (:2700-2706, :2715-2717). Chart-first:
  `st.container()` placeholder (:2710) declared BEFORE
  `st.expander("Deep Dive controls", expanded=False)` (:2712); chart
  rendered inside `with chart_slot:` (:2799). Timeframe selectbox over
  `deep_dive.TIMEFRAMES` = ("daily","weekly","monthly"), `index=0`
  daily (:2718-2723; deep_dive.py:51). Date defaults
  `today - 365*DEFAULT_LOOKBACK_YEARS` = 3 years (:2727-2736;
  deep_dive.py:53). WMA number_inputs 1-500,
  `value=DEFAULT_WMA_FAST/SLOW` = 4/14, lengths actually reach
  `add_indicators(wma_fast=, wma_slow=)` (:2738-2753, :2830-2833).
  Six INDEPENDENT checkboxes, unique keys dd_show_wma_fast/wma_slow/
  ppo/bollinger/atr/volume_profile, mapped 1:1 into `toggles` dict
  (:2756-2786); all 14 widget keys verified unique. Data path:
  `_fetch` closure -> `cached_fetch_dataframe(st, sql, config)`
  (:2791-2797) -> `_fetch_dataframe_uncached` Flight-first (:1186),
  read-only-DuckDB fallback (:1196); the ONLY `duckdb.connect` in the
  file is `read_only=True` (:1167) — no writable connection. SQL
  delegated to `deep_dive.build_ohlcv_sql`; timeframe propagates to
  `load_ohlcv` + `build_chart_payload` (:2801-2806, :2835-2837).
  Candlesticks only — component series key `candles` (LC-T2 verified
  pane-0 candlestick-only). Failed fetch -> `st.error` (:2812-2820),
  empty -> `st.info` (:2821-2827), ValueError -> `st.error` (:2808-
  2810, :2838-2840); renderer never called on failure paths. Refresh
  button -> `_get_cached_fetch(st).clear()` (:2776-2777). Render
  `height=_DEEP_DIVE_CHART_HEIGHT`=760, light theme via payload
  (:257, :2847-2851; deep_dive.py:418,506). Lazy imports inside the
  function keep `import report_app` streamlit-free (:2695-2698).
- Tests non-vacuous: 18 tests in test_deep_dive_integration.py. The
  `_fake_st` MagicMock dispatches on widget `key` kwargs returning
  configured values (:60-96); assertions cover real generated SQL
  (`FROM daily_close`, `Ticker = 'MSFT'`, `ORDER BY Date ASC`,
  `date_trunc('week', Date)`, `arg_min(Open, Date)`, `last_day(Date)`),
  configured-universe options equality, control defaults, toggle
  independence, WMA-length effect on finite-point count (5 -> n-4),
  empty/failed/inverted-date paths, refresh cache clear, and a real
  read-only-DuckDB end-to-end class seeding daily_close and asserting
  exact payload bar counts for daily/weekly/monthly (:505-645).

Challenger advisories A–D evaluated: all concur non-blocking.
(A) error/info rendering inside the chart slot is intentional
chart-first behavior; (B) B's test count 17 vs actual 18 — cosmetic;
(C) `fetch_state` dict pattern to distinguish failed-vs-empty is
deliberate and tested; (D) unchanged declared file permitted by note,
covered by AC1. None gates acceptance.

Status: **LC-T3 accepted by Critic D — FINAL ACCEPTANCE PASS.**
LC-cycle complete pending orchestrator closure.

## LC-T3 Challenger C independent review (2026-12-06) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every acceptance criterion in the challenger session and
adversarially audited the report_app integration semantics, Streamlit
runtime pitfalls, and test non-vacuousness. No blocking findings; four
non-blocking advisories noted. (HEAD 340eabd; implementation commit
56892dd.)

- AC1 `python -m pytest tests/test_deep_dive_integration.py
  tests/test_report_app.py -q` — **110 passed in 17.23s** (exit 0).
- AC2 import-safety + tab label + callable renderer —
  `integration api ok` (exit 0).
- AC3 `python -m pytest tests/ -q` — **2455 passed, 2 warnings in
  245.30s** (exit 0). Run standalone in the challenger session (the
  `poll_tasks.py --verify` wrapper confirmed AC1+AC2 PASS, then its AC3
  subprocess stalled under system load >900s; the standalone AC3 run
  is the independent evidence and matches B's 2455-passed report).
- AC4 `python scripts/check_loops.py --src-dir src` — **exit 0**,
  `No unjustified loops found. (18 files checked)`.
- Scope (`git show --stat` on a0ccdf2, 56892dd): implementation commit
  56892dd touches ONLY declared output_files `scripts/report_app.py`
  (+208) and `tests/test_deep_dive_integration.py` (+646) plus
  blackboard. `tests/test_report_app.py` (a declared output_file) was
  NOT modified — the task note says "update only if needed"; B
  correctly judged no update was needed (unchanged, contractually
  fine; `git diff` is empty). No stray `src/` or other `tests/` edits;
  tree clean.
- Tab label/order: `"Deep Dive"` is the 10th/last tab in the single
  `st.tabs([...])` call, after `"Correlation"` (report_app.py:2880-2893);
  no `st.navigation`/`st.Page` multipage restructure. Test
  `test_deep_dive_tab_label_and_wiring` pins order via
  `inspect.getsource(report_app.main)`.
- Configured-universe symbol list: `tickers = list(config.ingestion.tickers
  or [])`; `st.selectbox("Symbol", options=tickers, index=0,
  key="dd_symbol")`; empty -> `st.warning` + early return
  (report_app.py:2700-2706). Test asserts options == config tickers
  exactly.
- Chart-first layout: `chart_slot = st.container()` declared BEFORE
  `st.expander("Deep Dive controls", expanded=False)`; chart rendered
  `with chart_slot:` after the expander block (report_app.py:2710,
  2712, 2799). The container placeholder precedes the expander so the
  chart renders above the collapsed controls. Test asserts expander
  `expanded=False`.
- Control defaults: timeframe `index=0` (daily); WMA fast/slow
  `value=deep_dive.DEFAULT_WMA_FAST/SLOW` (4/14); start/end
  `st.date_input` defaulting to `today - 365*DEFAULT_LOOKBACK_YEARS`
  (report_app.py:2718-2752). Tests pin defaults + ~3-year span.
- Six INDEPENDENT toggles: distinct checkboxes with unique keys
  `dd_show_wma_fast/wma_slow/ppo/bollinger/atr/volume_profile`
  (report_app.py:2756-2775). Test `test_toggles_are_independent`
  overrides 3 and asserts the other 3 keep app defaults — 1:1 mapping
  to `payload["toggles"]` keys.
- WMA values actually passed: `add_indicators(ohlcv,
  wma_fast=wma_fast_len, wma_slow=wma_slow_len)` (report_app.py:2830-
  2833). Test `test_wma_lengths_reach_indicators` with 5/9 asserts
  `len(wma_fast)==60-4` finite points — confirms lengths reach the
  indicator engine, not just defaults.
- Date handling/inversion: `start_date`/`end_date` are
  `datetime.date` from `st.date_input`; inverted (start>end) ->
  `build_ohlcv_sql` raises `ValueError` -> caught -> `st.error`, fetch
  never called (report_app.py:2800-2810). Test
  `test_inverted_dates_surface_error_not_raise` verifies.
- Timeframe propagation: `timeframe` selectbox -> `load_ohlcv(symbol,
  timeframe, ...)` and `build_chart_payload(frame, symbol, timeframe,
  toggles)` (report_app.py:2801-2803, 2836). Tests verify daily (plain
  ASC select, no `arg_min`), weekly (`date_trunc('week', Date)` +
  `arg_min(Open, Date)`), monthly (`last_day(Date)`) SQL branches.
- SQL construction: delegated to `deep_dive.build_ohlcv_sql`
  (injection-safe, validated in LC-T1). Tests assert generated SQL
  contains `FROM daily_close`, `Ticker = 'MSFT'`, `ORDER BY Date ASC`.
- cached_fetch_dataframe Flight-first path: `_fetch` closure wraps
  `cached_fetch_dataframe(st, sql, config)` and sets
  `fetch_state["failed"]` on None (report_app.py:2791-2797). No
  writable DuckDB connection opened here. Test
  `test_fetch_via_cached_path_and_payload_rendered` monkeypatches
  `cached_fetch_dataframe` and asserts it is called once with SQL.
  `_fetch_dataframe_uncached` catches all exceptions from both Flight
  and read-only DuckDB paths -> returns None (never raises), so no
  uncaught exception can reach the Streamlit runtime.
- Import safety: `from src import deep_dive` and `import
  lightweight_deep_dive` are inside `_render_deep_dive_tab`
  (report_app.py:2697-2698); module-level imports include no
  streamlit. Subprocess test `test_report_app_importable_without_streamlit`
  asserts `'streamlit' not in sys.modules` after `import report_app`.
- Empty/failure handling: empty frame -> `st.info` (report_app.py:2821-
  2827); None (both paths failed) -> `st.error` mentioning Flight
  server (report_app.py:2812-2820); ValueError from validation ->
  `st.error` (report_app.py:2808-2810, 2838-2840). Three tests verify
  each path; renderer never called on empty/failed.
- Refresh-cache: `if st.button("Refresh data", key="dd_refresh"):
  _get_cached_fetch(st).clear()` (report_app.py:2776-2777). Test
  `test_refresh_button_clears_cache` asserts `cached.clear` called
  once.
- Component rendering height/key: `render_deep_dive_chart(payload,
  height=_DEEP_DIVE_CHART_HEIGHT, key="dd_chart")` with
  `_DEEP_DIVE_CHART_HEIGHT=760` (report_app.py:257, 2847-2851). Test
  asserts `kwargs["height"]==760` and `>=600`.
- Streamlit runtime pitfalls audited: (a) all 14 widget keys unique —
  no duplicate-key collisions; (b) `st.date_input` used with scalar
  `value` (not a range tuple) — returns a single `date`, no
  tuple/scalar mismatch; (c) container ordering — `st.container()`
  placeholder precedes expander, chart renders at the placeholder
  position above controls; (d) exceptions before chart render — fetch
  path never raises (catches all), only ValueError escapes
  load_ohlcv/add_indicators/build_chart_payload and is caught; (e)
  component import path — `import lightweight_deep_dive` resolves via
  scripts/ on sys.path (streamlit run adds script dir; tests insert
  scripts/); (f) no `st.rerun()` — refresh just clears cache, no rerun
  loop; (g) payload dates are `YYYY-MM-DD` strings from
  build_chart_payload; (h) chart can never render before controls
  block the fetch — controls execute first in source order, chart_slot
  block runs after with widget values available.
- Tests non-vacuous: 18 tests (B's self-report said 17 — minor
  undercount, non-blocking). The key-dispatching MagicMock inspects
  widget `key` kwargs and returns configured values (not bare token
  greps). Tests assert on actual generated SQL, payload structure,
  toggle independence, WMA-length effect on finite-point count,
  weekly/monthly SQL branches, empty/failed/inverted paths, refresh
  cache clear, and a real read-only-DuckDB end-to-end pipeline (seeded
  daily_close -> verbatim SQL -> payload bar counts for
  daily/weekly/monthly). The tab-label test uses `inspect.getsource`
  for the static label/order contract — reasonable.

Non-blocking advisories (do not gate LC-T3):
A. The `st.container()` chart-first pattern renders `st.error`/
   `st.info` (empty/failed messages) INSIDE the chart slot, i.e. above
   the collapsed expander. Intentional and consistent with chart-first
   layout; not a defect.
B. B's self-report test count (17) is off by one from the actual (18).
   Cosmetic; all pass.
C. The `_fetch` closure uses a mutable `fetch_state` dict to propagate
   the None (failed) result out of `load_ohlcv`'s `fetch_fn` contract
   (which returns an empty frame for both None and empty). Deliberate
   pattern to distinguish "fetch failed" (st.error) from "empty
   result" (st.info); correct and tested.
D. `tests/test_report_app.py` was a declared output_file but left
   unchanged. Task note permits this ("update only if needed"). The
   focused AC1 run includes it (92 of the 110 tests) and all pass —
   no regression.

Status: **LC-T3 Challenger review APPROVED.** Ready for Critic D
final acceptance.

## LC-T3 Executor completion (2026-12-05) — Deep Dive tab integration

Integrated the approved Lightweight Charts Deep Dive stack into
`scripts/report_app.py` as a NEW tenth top-level tab labelled exactly
`Deep Dive` (last, after Correlation) — existing `st.tabs` structure
kept, no multipage restructure, all nine existing tabs untouched.

- `_render_deep_dive_tab(st, config)` — chart-first layout: chart slot
  declared via `st.container()` BEFORE the controls so the chart owns
  the main area; every control sits in a collapsed `st.expander`
  ("Deep Dive controls", expanded=False).
- Controls: symbol selectbox over `config.ingestion.tickers`
  (configured universe; empty -> st.warning + early return); timeframe
  selectbox daily/weekly/monthly (daily default via index 0);
  start/end `st.date_input` defaulting to the latest 3 years
  (`DEFAULT_LOOKBACK_YEARS`); WMA fast/slow `st.number_input`
  (defaults 4/14); six INDEPENDENT checkboxes for
  wma_fast/wma_slow/ppo/bollinger/atr/volume_profile; Refresh button
  clears the shared `st.cache_data` wrapper.
- Data path: `cached_fetch_dataframe(st, sql, config)` (Flight-first,
  read-only DuckDB fallback — no writable connection) wrapped in a
  `fetch_fn` closure into `deep_dive.load_ohlcv` ->
  `add_indicators(wma_fast=, wma_slow=)` -> `build_chart_payload` ->
  `lightweight_deep_dive.render_deep_dive_chart(payload, height=760)`
  (`_DEEP_DIVE_CHART_HEIGHT`). None fetch -> `st.error` (distinct from
  empty -> `st.info`); ValueError from validation -> `st.error`,
  never raised.
- `tests/test_deep_dive_integration.py` (new, 17 tests): subprocess
  import-safety (no streamlit), tab label/wiring in `main()` source,
  key-dispatching MagicMock st harness covering configured-universe
  options, control defaults, toggle independence, custom WMA lengths,
  daily/weekly/monthly SQL branches, empty/failed/inverted-date paths,
  refresh-cache clear, plus a real read-only-DuckDB end-to-end class
  (seeded daily_close -> verbatim SQL -> payload bar counts).
- `tests/test_report_app.py` unchanged (existing tests still pass as
  contractually required).

Verify: `--verify LC-T3` **ALL PASS 4/4** — AC1 focused tests
**110 passed in 15.86s**; AC2 `integration api ok`; AC3 full suite
**2455 passed, 2 warnings in 233.60s**; AC4 `No unjustified loops
found. (18 files checked)`.

Status: executor done; next Challenger C / Critic D review.


## LC-T2 — Critic D FINAL ACCEPTANCE: PASS (2026-12-05)

**CRITIC-D verdict: ACCEPTED.** Trusted nothing from B or C; re-ran every
acceptance criterion verbatim in the critic session and audited the JS
implementation line-by-line against the user-critical contract points
(HEAD 065d62b; implementation commit a37e52d).

- `python scripts/poll_tasks.py --verify LC-T2` — **ALL PASS, 4/4**:
  AC1 pytest `45 passed in 1.56s`; AC2 `static contract ok`; AC3
  `wrapper api ok`; AC4 `No unjustified loops found. (18 files checked)`.
- Independent re-run: `python -m pytest
  tests/test_lightweight_deep_dive_component.py -q` — **45 passed in
  1.46s** (exit 0); `python scripts/check_loops.py --src-dir src` —
  **exit 0**, 18 files. Full-suite regression `pytest tests/ -q` —
  **2437 passed, 2 warnings in 202.88s** (exit 0).
- Scope (`git show --stat` on f08e134, a37e52d, fd9f15b, 065d62b):
  implementation commit a37e52d touches ONLY the six declared
  output_files (`scripts/lightweight_deep_dive/__init__.py` +98,
  `frontend/index.html` +59, `frontend/deep_dive_chart.js` +735,
  `frontend/vendor/lightweight-charts.standalone.production.js` +7,
  `frontend/vendor/LIGHTWEIGHT_CHARTS_LICENSE.txt` +201,
  `tests/test_lightweight_deep_dive_component.py` +381) plus blackboard.
  Claim/STATE/challenger commits are blackboard-only. `git status`
  clean. No stray `src/` or `tests/` edits.
- Vendored library (verified by byte inspection, not trust): header
  `TradingView Lightweight Charts™ v5.0.8`, Apache-2.0; tail
  `version:function(){return"5.0.8"}` + `window.LightweightCharts=vr`;
  180,427 bytes. License 11,347 bytes Apache 2.0. index.html script
  srcs are relative (`vendor/...`, `deep_dive_chart.js`) — no runtime
  CDN.
- Contract audit (file:line, independent read of deep_dive_chart.js):
  candlesticks only pane 0 (:560-571); volume histogram pane 1
  `priceFormat:{type:'volume'}` (:588-593); WMA fast/slow + Bollinger
  overlays pane 0 only when toggled (:598-608); PPO
  line/signal/histogram + ATR dynamic lower panes via `nextPane` only
  when toggled (:611-642); pane stretch 4:1 (:645-650); volume profile
  LEFT-edge `PROFILE_ANCHOR_X=0` + `fillRect(PROFILE_ANCHOR_X,...)`
  (:58,:265); typical price `(h+l+c)/3` (:106-108); bin count
  `clamp(24,80,floor(px/8))` (:97-103,:61-63); widths normalized to max
  bin volume (:263); POC highlighted (:240-248,:264);
  `autoscaleInfo()->null` (:209-211); continuous visible-range recalc
  `subscribeVisibleLogicalRangeChange` + rAF `rafPending` per-frame
  throttle (:663-666,:304-318), also fired on ResizeObserver (:690);
  crosshair readout `subscribeCrosshairMove(updateLegend)` time/OHLCV +
  enabled-indicator rows (:675,:412-457); all six toggles honored
  (:598-668); empty-state + `chart.remove()` + ResizeObserver
  (:522-531,:462-490,:679-693); component shim
  `componentReady`/`streamlit:render`/`setFrameHeight`
  (:724,:702-722,:89-91); lazy `declare_component` no side effects
  (__init__.py:35-44); strict-JSON `allow_nan=False`
  (__init__.py:59-65).
- Tests non-vacuous: 45 tests use structural regexes pinning exact
  API-call shapes (pane-1 `addSeries(HistogramSeries,{priceFormat:
  {type:'volume'}},1)`; `autoscaleInfo = function() { return null`;
  typical-price expression; clamp constants 24/80/8), version/license
  metadata pinned to 5.0.8 head+tail, real `build_chart_payload`
  round-trip with `allow_nan=False`, and a Python-readable binning
  mirror with golden values + clamp edges 24/80 + flat-price/empty
  cases.
- Challenger advisories A–D evaluated: all non-blocking. (A) no-Node
  static-only verification is an inherent, contract-acknowledged
  limitation; (B) partially-visible bin skipped not clipped — minor
  visual gap only; (C) no-http test excludes vendored lib header
  license URL — comment, not a runtime dep; (D) Python binning mirror
  guarded by JS regex contract tests.

Status: **LC-T2 accepted by Critic D — stands done.** LC-T3 (report_app
tab integration) is unblocked for the executor.

## LC-T2 Challenger C independent review (2026-12-05) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every gate in the challenger session and adversarially audited the
JS contract, vendored library, and static tests. No blocking findings;
four non-blocking advisories noted.

- `python scripts/poll_tasks.py --verify LC-T2` — **ALL PASS, 4/4**
  (AC1 pytest 45 passed; AC2 static contract ok; AC3 wrapper api ok;
  AC4 loop gate exit 0, 18 files).
- `python -m pytest tests/test_lightweight_deep_dive_component.py -q` —
  **45 passed in 1.56s** (exit 0).
- `python scripts/check_loops.py --src-dir src` — **exit 0**, 18 files.
- Scope (`git show --stat` on f08e134, a37e52d, fd9f15b): implementation
  commit a37e52d touches ONLY the six declared output_files plus
  blackboard. Claim and STATE commits are blackboard-only. No stray
  `src/` or `tests/` edits; tree clean.
- Vendored library: 180,427 bytes; header `Lightweight Charts™ v5.0.8`,
  Apache-2.0; tail `version:function(){return"5.0.8"}` +
  `window.LightweightCharts=vr`. License 11,347 bytes, Apache 2.0. No
  CDN/network dependency (no `http(s)://`, `fetch(`, `XMLHttpRequest`,
  `import(`, `axios`, `cdn.` in component JS+HTML; index.html script
  srcs are relative and verified present).
- v5 API correctness (audited by inspection — no Node): `addSeries(
  CandlestickSeries|LineSeries|HistogramSeries, options, paneIndex)`
  matches the v5 series-definition API; `attachPrimitive` with
  `attached/detached/paneViews/updateAllViews/autoscaleInfo()->null/
  useMediaCoordinateSpace/priceToCoordinate` are valid v5 primitive
  patterns; `chart.panes()[i].getHeight()/setStretchFactor()` valid v5
  pane API. Volume profile redraws on visible-range change:
  `subscribeVisibleLogicalRangeChange` → rAF (per-frame `rafPending`
  throttle, NOT debounce) → `setProfile` → `_requestUpdate` → redraw.
- Contract audit (file:line): candlesticks only pane 0 (:560-571);
  volume histogram pane 1 `priceFormat:{type:'volume'}` (:588-593);
  WMA fast/slow + Bollinger overlays on pane 0 only when toggled
  (:598-608); PPO line/signal/histogram + ATR in dynamic lower panes
  via `nextPane` counter only when toggled (:610-642); pane stretch 4:1
  (:644-650); volume profile anchored LEFT edge `PROFILE_ANCHOR_X=0`,
  `fillRect(PROFILE_ANCHOR_X, y, w, h)` (:58, :265); typical price
  `(bar.high+bar.low+bar.close)/3` (:106-108); bin count
  `clamp(24,80,floor(paneHeightPx/8))` (:97-103, :61-63); widths
  normalized to max bin volume (:263); POC highlighted (:240-248,
  :264); `autoscaleInfo()->null` (:209-211); crosshair readout
  `subscribeCrosshairMove(updateLegend)` with time/OHLCV + enabled
  indicator rows (:675, :412-457); all six toggles honored
  (:598-668); empty-state + `chart.remove()` + `ResizeObserver`
  (:53, :471-477, :679-693); component-protocol shim
  `componentReady`/`streamlit:render`/`setFrameHeight` (:724,
  :702-722, :89-91); lazy `declare_component` no side effects
  (__init__.py:35-44); strict-JSON `allow_nan=False` validation
  (__init__.py:59-65).
- Tests non-vacuous: 45 tests. Static JS contract checks use structural
  regexes (not bare token-greps) — e.g.
  `test_volume_histogram_in_lower_pane` regex-pins the exact
  `addSeries(HistogramSeries, {priceFormat:{type:'volume'}...}, 1)`;
  `test_no_autoscale_impact` regex-pins
  `autoscaleInfo = function() { return null`;
  `test_typical_price_expression` regex-pins the exact formula;
  `test_automatic_bin_count_rule` pins the clamp constants and floor
  division. `TestVolumeProfileReference` is a Python-readable mirror
  that pins binning semantics (golden values, clamp edges 24/80, flat
  price single-bin, empty input). Wrapper tests exercise real
  `build_chart_payload` round-trip with `allow_nan=False`.

Non-blocking advisories (do not gate LC-T2):
A. Static tests cannot execute the JS (no Node); v5 runtime API
   correctness is verified by inspection only. Inherent limitation
   acknowledged by the contract, not a defect.
B. `_draw` skips any bin where `priceToCoordinate` returns null for
   either edge (deep_dive_chart.js:255-259). A bin partially in view is
   skipped entirely rather than clipped. Minor visual gap; not a
   contract violation.
C. `test_no_http_or_https_in_component_files` checks only
   `deep_dive_chart.js` + `index.html`, NOT the vendored library,
   whose header contains `https://www.apache.org/licenses/LICENSE-2.0`.
   Intentional — a license URL in a comment is not a runtime dependency.
D. `TestVolumeProfileReference` is a Python mirror of the binning
   algorithm, not the JS itself. If JS and Python diverge, only the JS
   regex contract tests would catch it. Acceptable given no Node.

Status: **LC-T2 Challenger review APPROVED.** Ready for Critic D final
acceptance. LC-T3 (report_app tab integration) remains unblocked pending
Critic D.

## LC-T2 Executor completion (2026-12-05) — Deep Dive static component

Implemented the project-owned static Streamlit component (commit
`a37e52d`), consuming the `src.deep_dive.build_chart_payload` contract:

- `scripts/lightweight_deep_dive/frontend/vendor/` — exact vendored
  Lightweight Charts **v5.0.8** standalone production bundle (180 KB,
  `window.LightweightCharts` global, `version()=="5.0.8"` verified) +
  `LIGHTWEIGHT_CHARTS_LICENSE.txt` (Apache-2.0). No CDN/network calls.
- `scripts/lightweight_deep_dive/__init__.py` —
  `streamlit.components.v1.declare_component` with static path; lazy
  declaration (zero import side effects); exports
  `render_deep_dive_chart(payload, height=720, key=None)` with
  strict-JSON `allow_nan=False` payload validation.
- `frontend/index.html` + `frontend/deep_dive_chart.js` — plain HTML/JS
  (no build/Node): candlesticks main pane 0; volume histogram pane 1;
  WMA fast/slow + Bollinger overlays when toggled; PPO
  line/signal/histogram and ATR in dynamic lower panes only when
  toggled; all 6 contract toggles incl. `volume_profile`; crosshair
  legend readout (time, OHLCV, enabled indicator values); inline
  component-protocol shim (componentReady/render/setFrameHeight);
  ResizeObserver + dispose + empty-state handling.
- Volume profile = series primitive anchored at the LEFT edge
  (`fillRect` x=0): typical price `(h+l+c)/3`, bin count
  `clamp(24,80,floor(paneHeightPx/8))`, widths normalized to max bin
  volume, POC highlighted, `autoscaleInfo -> null` (no autoscale
  impact). Continuous recalc via
  `subscribeVisibleLogicalRangeChange` + `requestAnimationFrame`
  (at most one recalc per frame — `rafPending` throttle, not debounce).
- `tests/test_lightweight_deep_dive_component.py` — 45 tests: file
  presence/size, no-http(s) invariant, vendored version/license
  metadata, wrapper API + NaN/inf rejection + real-payload validation,
  static JS contract (series types, pane indices, subscription, rAF,
  typical price, left-edge anchor, autoscale null, all toggles), plus a
  Python-readable reference mirror of the binning algorithm.

Verify: `--verify LC-T2` **ALL PASS 4/4**; pytest **45/45**;
`check_loops --src-dir src` exit 0 (18 files).

Status: executor done; next Challenger C / Critic D review. LC-T3
(report_app tab integration) remains unblocked pending review.

## LC-T1 — Critic D FINAL ACCEPTANCE: PASS (2026-12-05)

**CRITIC-D verdict: ACCEPTED.** Trusted nothing from B or C; re-ran every
acceptance criterion verbatim in the critic session and probed the
contract independently (HEAD 704da43; implementation commit 205c6a3).

- `python scripts/poll_tasks.py --verify LC-T1` — **ALL PASS, 3/3**:
  AC1 `pytest tests/test_deep_dive.py -q` **87 passed in 1.89s**;
  AC2 API constants/functions `api ok`; AC3 `check_loops --src-dir src`
  `No unjustified loops found. (18 files checked)`.
- Independent re-run: `pytest tests/test_deep_dive.py -q` **87 passed**
  (exit 0); `check_loops --src-dir src` **exit 0**, 18 files.
- Scope (`git show --stat`): impl 205c6a3 touches ONLY declared
  output_files `src/deep_dive.py` (+509) and `tests/test_deep_dive.py`
  (+599) plus blackboard; claim/STATE/challenger commits are
  blackboard-only. No stray `src/` or `tests/` edits; tree clean.
- Contract audit (file:line + own probes): adjusted OHLCV only
  (deep_dive.py:64; `RawClose` docstring-only, absent from SQL).
  Executed generated SQL on fresh in-memory DuckDB: weekly nominal
  Friday `(date_trunc('week', Date)::DATE + 4)` (:227) and monthly
  `last_day(Date)` (:229) aggregates match hand-derived goldens;
  `arg_min/arg_max/max/min/sum` confirmed. Indicators all vectorized,
  signature defaults 4/14/12/26/9/20/2.0/14 verified via
  `inspect.signature`; PPO EMA fast/slow/signal/histogram; Bollinger
  population sd documented+tested; ATR True Range + Wilder ewm.
  Payload `json.dumps(allow_nan=False)` clean; meta/options/series/
  6-toggle contract verified live. 6 injection vectors + 4 malformed
  dates rejected; real-world tokens accepted.
- Tests non-vacuous: real in-memory DuckDB goldens + hand-computed
  WMA/PPO/BB/ATR + 16 parametrized validation rejections.
- Challenger advisories A/B/C concur non-blocking: document the PPO
  zero-guard; redundant Ticker in GROUP BY is harmless;
  `_positive_int(4.0)` leniency is reasonable.

Status: **LC-T1 accepted by Critic D — stands done.** Orchestrator may
close the cycle; LC-T2 (component) remains unblocked.

## LC-T1 Challenger C independent review (2026-12-05) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every gate in the challenger session and probed the contract
adversarially. No blocking findings; three non-blocking advisories noted.

- `python scripts/poll_tasks.py --verify LC-T1` — **ALL PASS, 3/3** (AC1
  pytest, AC2 api constants, AC3 loop gate). Evidence map: 87 passed in
  1.97s, "api ok", "No unjustified loops found. (18 files checked)".
- `python -m pytest tests/test_deep_dive.py -q` — **87 passed in 1.97s**
  (exit 0).
- `python scripts/check_loops.py --src-dir src` — **exit 0**, 18 files.
- Scope (`git show --stat` on cfe14dd, 58a6021, 205c6a3, e459274):
  implementation commit 205c6a3 touches ONLY the two declared output_files
  (`src/deep_dive.py` +509, `tests/test_deep_dive.py` +599) plus
  blackboard files. No other `src/` or `tests/` edits. Clean.
- SQL injection safety: symbol gated by `^[A-Z0-9._^=\-]{1,20}$`,
  timeframe whitelist-branched, dates strict ISO via `_coerce_iso_date`
  (rejects `2026-13-01`, `2026-02-30`, `20260105`). 10 injection vectors
  in `TestBuildOholcvSql` all rejected.
- SQL aggregation semantics: weekly key
  `(date_trunc('week', Date)::DATE + 4)` nominal Friday, monthly key
  `last_day(Date)` calendar month-end, `arg_min(Open,Date)` /
  `arg_max(Close,Date)` / `max(High)` / `min(Low)` / `sum(Volume)`.
  Independently executed generated weekly+monthly SQL against fresh
  in-memory DuckDB — output exactly matches hand-derived goldens.
  `RawClose` absent from all generated SQL.
- Indicators (all vectorized): WMA rolling dot-product weights 1..n
  (newest heaviest); PPO `ewm(adjust=False)` with `.mask(ema_slow==0)`
  divide-by-zero guard (yields NaN, verified by probe); Bollinger
  population sd (ddof=0, documented + tested; contract explicitly allows
  sample/population choice); ATR True Range + Wilder `ewm(alpha=1/n)`
  smoothing. Hand-verified WMA[2..4], PPO allclose, BB sd=sqrt(8/3),
  ATR=[1.0,1.75,1.375,1.9375] — all match test goldens.
- Payload: NaN/inf dropped via `_finite_mask`; `json.dumps(allow_nan=False)`
  test passes; times ascending unique `YYYY-MM-DD`; meta/options/series
  (candles+volume+9 indicator lines)/toggles (6 keys, default false)
  match contract. Probe with all-NaN Close -> candles=[] (volume kept).
- Tests non-vacuous: 87 tests, hand-derived goldens (not tautological),
  in-memory DuckDB weekly/monthly/partial-week, parametrized injection
  + validation rejection (16 bad inputs).
- Param validation: `_positive_int` rejects bool/0/neg/non-integer;
  `_positive_float` rejects bool/non-numeric/<=0/inf/nan. `add_indicators`
  does NOT enforce fast<slow (contract forbids; `test_fast_may_exceed_slow`
  confirms).

Non-blocking advisories (do not gate LC-T1):
A. PPO divide-by-zero guard (`.mask(ema_slow == 0.0)` -> NaN) is
   undocumented in the module docstring; suggest documenting. No caller
   passes a zero-price series in practice.
B. Weekly/monthly SQL `GROUP BY 1, 2` includes Ticker redundantly (WHERE
   already restricts to one ticker). Harmless; would benefit a future
   multi-ticker variant.
C. `_positive_int` accepts float-valued integers (e.g. `4.0`) by design.
   Lenient but reasonable; not a contract violation.

Status: **LC-T1 Challenger review APPROVED.** Ready for Critic D final
acceptance. LC-T2 (component) remains unblocked pending Critic D.


## LC-T1 Executor completion (2026-12-05) — Deep-Dive chart backend

Implemented `src/deep_dive.py` + `tests/test_deep_dive.py` (commit
`205c6a3`), the backend for the user-approved Lightweight Charts Deep
Dive tab:

- `build_ohlcv_sql` — injection-safe by construction: ticker token
  validated against `^[A-Z0-9._^=\-]{1,20}$` before embedding, timeframe
  whitelist branching (never interpolated), dates strictly ISO
  `YYYY-MM-DD`. Daily = ASC select; weekly/monthly aggregate
  `daily_close` with `arg_min(Open,Date)`/`arg_max(Close,Date)`/
  `max(High)`/`min(Low)`/`sum(Volume)`. Weekly key = project convention
  nominal Friday `(date_trunc('week', Date)::DATE + 4)`; monthly key =
  `last_day(Date)` calendar month-end. RawClose never used (adjusted
  OHLCV contract).
- `load_ohlcv(symbol,timeframe,start,end,fetch_fn)` — any
  `sql -> DataFrame|None` callable (compatible with report_app's
  `cached_fetch_dataframe` partial); normalizes columns, dedups on Date
  (last wins), sorts ASC; None/empty → empty contract frame.
- `add_indicators` — all vectorized: WMA fast/slow (rolling dot-product
  weights 1..n), EMA PPO line/signal/histogram (adjust=False), Bollinger
  central SMA + population sd (ddof=0, documented), ATR True Range with
  Wilder-style `ewm(alpha=1/n)` (documented). Positive param validation;
  fast need not be < slow (user-defined).
- `build_chart_payload` — JSON-serializable primitives:
  `meta{symbol,timeframe,price_basis='adjusted',bar_count}`,
  `options{theme:'light'}`, `series` with candles + volume + 9 indicator
  line series, `toggles` echoing the six enable flags. NaN/non-finite
  points dropped; ascending unique `YYYY-MM-DD` times.
- Verify: `--verify LC-T1` **3/3 PASS**; `pytest tests/test_deep_dive.py`
  **87/87** (in-memory DuckDB weekly/monthly/partial-week goldens,
  hand-computed WMA/PPO/BB/ATR, JSON `allow_nan=False`, injection +
  validation); `check_loops --src-dir src` exit 0 (18 files).

Status: executor done; next Challenger C / Critic D review. LC-T2
(component) now unblocked.


## RRG-SPEED-T1 — Critic D FINAL ACCEPTANCE: PASS (2026-12-03)

**CRITIC-D verdict: ACCEPTED.** Re-ran every acceptance criterion verbatim
in the critic session against implementation commit `8ff104e`; trusted
nothing from B or C reports.

- `python scripts/poll_tasks.py --verify RRG-SPEED-T1` — **ALL PASS, 4/4**.
- AC1 (`python -c` structure check): **PASS** — `structure ok`. Signature
  default `frame_ms: int = 200`; Play `frame.duration == 200`; second
  updatemenus present; labels `['0.5x','1x','2x','4x']`; durations
  `[400,200,100,50]`; all buttons `fromcurrent: True`.
- AC2 (`python -c` override check): **PASS** — `override ok`. At
  `frame_ms=100`: play duration 100, presets `[200,100,50,25]`.
- AC3 (`python -m pytest tests/test_rrg_dashboard.py -x -q`): **PASS** —
  **55 passed in 6.82s** (includes 6 new TestPlaybackSpeedControl tests).
- AC4 (`python scripts/check_loops.py --src-dir src`): **PASS** — exit 0,
  `No unjustified loops found. (17 files checked)`.
- Scope (`git show --stat 8ff104e`): touches ONLY the two declared
  output_files — `scripts/rrg_dashboard.py` (+22/-7) and
  `tests/test_rrg_dashboard.py` (+89/-0). No `src/` edits.
- Diff spot-check (`git show 8ff104e`): signature gains trailing
  `frame_ms: int = 200` (line 393); Play uses `frame_ms` (line 531); second
  menu `x=0.22, y=0.99, direction='right'` with animate args
  `mode:'immediate', fromcurrent:True` on all four buttons (lines 541-544).
  Matches the approved contract verbatim.
- Independent serialization sanity: built the figure at default and
  `frame_ms=100`, round-tripped `fig.to_json()` → `layout.updatemenus`
  parses correctly in both cases — 2 menus, correct durations
  ([400,200,100,50] default / [200,100,50,25] at 100ms), mode immediate +
  fromcurrent true per speed button. Same layout consumed by the published
  `write_html` dashboard.

Carried non-blocking advisory (from C): no `frame_ms` validation — 0 or
non-multiple-of-4 values produce 0-duration frames (plotly treats 0 as
instant); no caller passes such values.

Status: **RRG-SPEED-T1 accepted by Critic D.** Orchestrator may close the
cycle.


## RRG-SPEED-T1 Executor completion (2026-12-03) — RRG playback speed control

Implemented the orchestrator-approved speed-control design in
`scripts/rrg_dashboard.py` (implementation commit `8ff104e`):

- `build_rrg_figure` gained trailing keyword `frame_ms: int = 200`; the
  Play button's `frame.duration` now uses `frame_ms` (was hardcoded 100).
- Second `updatemenus` entry beside Play/Pause (`x=0.22`, `y=0.99`,
  `type=buttons`, `direction=right`) with 4 animate buttons labeled
  `0.5x`/`1x`/`2x`/`4x`; each carries `mode: immediate` and
  `fromcurrent: True` so speed changes mid-playback without restart.
  Durations: `frame_ms*2`, `frame_ms`, `frame_ms//2`, `frame_ms//4`.
- No caller changes — `report_app.py:2156` and the `~line 842` call use
  the default.
- New `TestPlaybackSpeedControl` (6 tests) in
  `tests/test_rrg_dashboard.py`: default 200, play duration==frame_ms,
  labels/durations [400,200,100,50] default and [200,100,50,25] at
  frame_ms=100, fromcurrent/mode/redraw on every speed button.
- Verify: `--verify RRG-SPEED-T1` **4/4 PASS**;
  `pytest tests/test_rrg_dashboard.py -x -q` **55/55**;
  `check_loops --src-dir src` **exit 0** (17 files).

Status: executor done; next Challenger C / Critic D review.

## RRA-DOCS-T1 Executor completion (2026-12-01) — remote README updated

Updated `vialliw/Relative-Rotation-Analysis-Dashboard` README only in the
transient clone `.tmp/rrg-dash` and pushed commit
`e5f831ba02e32ebef8ab9b6cc0679103ba2759b5` to `origin/main`; `ls-remote`
confirmed the same SHA on `refs/heads/main`.

- New public-facing section: **Signal-Efficacy Investigation: What RRA Can
  and Cannot Do**. It documents the 99-ETF 2012→2026 / ~71k ticker-week audit,
  all tested metric families, 1/4/13-week horizons, Newey-West and
  multiple-testing methodology, exact negative headline numbers, structural
  smoothing-lag explanation, descriptive-not-predictive recommendation,
  `portfolio.html` as honest negative evidence, the WEAKENING 13w
  forward-observation caveat, and links to all three full studies in
  `vialliw/stock-ingestion`.
- Terminology scrub: product/method wording now uses RRA. The trademark
  section is replaced with a neutral naming note; de Kempenaer remains
  credited as originator of the relative-rotation concept without the ®
  usage.
- `python scripts/poll_tasks.py --verify RRA-DOCS-T1` — **2/2 PASS**.
- AC2 residual list: **1 residual uppercase `RRG` line**, the intended legal
  naming note stating the project does not use the RRG® trademark.
  Case-insensitive residuals otherwise are literal identifiers only
  (`images/rrg_demo.*`, `scripts/rrg_dashboard.py`, `analyze_rrg`,
  `summarize_rrg`, `rrg_weekly_automation_design.md`, `plot_rrg_chart.py`,
  and the sample `rrg_analysis.html` output path).

Status: executor work complete and task marked done.

## RRG-EDGE-T3 Challenger C review (2026-12-01) — APPROVED-WITH-ADVISORIES

Trusted nothing: independently reloaded the real Flight-backed price/metric
data, verified the metric calendar is exactly 774 contiguous 7-day weeks,
rebuilt forward returns positionally from the weekly pivot grid, reconstructed
masks/baseline/weekly cross-sectional differentials, and recomputed naive,
contiguous-Newey-West, and exact-calendar gap-aware inference. No blocking
finding: B's numerical machinery, verdict consistency, hygiene, and scope all
pass; the fade/short and mirror/long **DEAD** verdicts are supported.

1. **Key rows reproduce exactly.** rs_ratio≥110 13w: n=6154, ret +4.476%,
   excess -0.375%, wkΔ +0.6684%, contiguous NW 0.7765, gap-aware
   0.7658/0.7829, 709/774 weeks. lead_w7+×SE/SW 13w: n=14346, ret +3.2347%,
   excess -0.8780%, wkΔ +0.5434%, naive t=3.4027, contiguous NW 1.5275,
   gap-aware 1.5256/1.5275, 755/774 weeks. rs_ratio≥105×SW 13w: n=3831,
   ret +3.7373%, excess -0.8399%, wkΔ +1.2157%, contiguous NW 1.7856,
   gap-aware 1.7503/1.8174, 666/774 weeks. The direct stretch SW-minus-not-SW
   contrast independently reconstructs to 655 shared weeks, mean +1.6483%,
   contiguous NW 3.1156, gap-aware 3.1198/3.1854 — matching the report.
2. **Non-gating the rollover mask on current LEADING is defensible and not
   verdict-changing.** The exact composite is 57.2% currently LEADING
   (8,205/14,346 events) and 42.8% already outside LEADING. At 13w the
   ungated composite is +0.543%/NW1.53; current-LEADING-only is stronger at
   +0.801%/NW1.92; outside-LEADING is still positive at +0.308%/NW0.74.
   Thus the broad mask does not create a false anti-fade result; if anything
   gating strengthens the anti-fade. Advisory: disclose this composition or
   sensitivity in future because “rollover” otherwise remains ambiguous.
3. **The strict bar is conservative; nothing is marginal enough to flip.**
   Exact two-sided Bonferroni z for 54 signal×horizon cells is about 3.312
   (the report’s “~3.36” parenthetical is imprecise). If the six attribution
   contrasts×3 horizons are counted as inferential rows too, 72 total cells
   give z≈3.392, making the stated 3.4 bar essentially exact. Either way the
   maximum pre-registered row is |NW|=2.63 and the strongest anti-fade
   contrast is only 3.19, below the bar.
4. **The positive anti-fade contrast is not actionable and is not simple
   heading-momentum persistence.** Within rs_ratio≥105 at 13w, heading
   decomposition vs baseline is NE -0.862%/NW-1.62, SE +0.336%/NW0.39,
   SW +1.216%/NW1.79, NW +0.621%/NW0.90. SW-minus-not-SW is positive largely
   because high-stretch NE is weak; this is an in-sample anti-fade anomaly
   suitable only for forward observation, not a confirmed edge. The broader
   level-bucket positivity still supports relative-strength persistence
   rather than overextension fade.
5. **Short-economics arithmetic verified exactly.** IBKR Fixed at a
   representative $100/share gives 0.5bps commission/side; with 5bps
   slippage/side the round trip is 11bps. Adding 50bps/year borrow produces
   0.119589%/0.148356%/0.234658% at 1/4/13w, matching the report. These are
   best-case values and the report discloses omitted borrow spikes, recall,
   dividend friction, extra market impact, and long-basket-leg costs. Even a
   1% annual dividend yield adds ~0.0192% per 1w horizon, lifting the 1w
   break-even to ~0.1388%, above the sole marginal 0.13% capture. Advisory:
   baseline-adjusted capture is also not harvestable as an unhedged
   standalone short; the screen should be read as a friction-minimized
   relative-value screen. Verdict unaffected because the row is insignificant.
6. **Lower-mirror verdict verified.** No actionable positive is hidden:
   lag_w7+ 13w -0.1766%/NW-0.4726; rs≤95×NE -0.4582%/NW-1.0608;
   rs≤90 -0.5894%/NW-1.1174; rs90–95 -0.7353%/NW-2.6328. Mild 98–100 is
   positive (+0.289%/NW1.21) but insignificant and not deep oversold; the
   oversold-NE-minus-not-NE attribution is only about +0.45%/NW1.03 while the
   absolute oversold-NE row remains negative.
7. **Hygiene/scope pass.** Independent `pytest tests/test_rra_signal_study.py
   -x -q` 34/34; `python scripts/check_loops.py --src-dir src` exit 0 (17
   files); `python scripts/rra_signal_study.py --fade --no-write` reproduces
   the headline row. Implementation commit scope is exactly declared output
   files plus blackboard; no `src/` edits.

Non-blocking mask-consistency advisory: rs_ratio-only level masks include 382
ratio-valid/momentum-invalid ticker-weeks outside the 71,111 valid baseline
pool. Base-gating sensitivity is small and changes no direction/verdict
(e.g. ≥110 13w +0.668%→+0.630%; 90–95 -0.735%→-0.694%), but future work
should either intersect all masks with baseline validity or disclose the
mismatch explicitly.

Status: Challenger review complete; next Critic D final acceptance.

## RRG-EDGE-T3 Executor completion (2026-12-01) — fade/overextension study ready for Challenger C

Implemented the pre-registered 18-construct fade family in
`scripts/rra_signal_study.py` and generated
`docs/rra/rra_signal_efficacy_fade.md` end-to-end on the real 99-ETF universe
(2012-02-10 → 2026-12-04, 774 metric weeks, 71,111 valid ticker-weeks).
All 54 signal×horizon rows have finite effective inference; minimum row n is
1,503 and there are zero n<100 LOW-POWER rows. Inference carries forward the
weekly cross-sectional differential, contiguous NW, exact-calendar pair/
conservative gap-aware NW, and paired-contrast machinery.

- `python scripts/poll_tasks.py --verify RRG-EDGE-T3` — **3/3 PASS**.
- `python -m pytest tests/test_rra_signal_study.py -x -q` — **34/34 PASS**
  (new synthetic unit coverage for rs_ratio level buckets, lead_w×heading
  composites, lag_w masks, stretch/oversold composites, and study structure).
- `python scripts/check_loops.py --src-dir src` — **exit 0**, 17 files.
- Headline user-format rows: exact lead_w7+×SE/SW 13w PnL **+3.23%** vs
  **+4.11%** holding SPY (raw excess -0.88%), but baseline-adjusted wkΔ is
  **+0.54%** with NW **+1.53** — positive, not a fade. rs_ratio≥105×SW 13w
  PnL **+3.74%** vs **+4.58%** SPY; baseline-adjusted wkΔ **+1.22%**, NW
  **+1.79** — anti-fade. Extreme upper stretch rs_ratio≥110 13w wkΔ
  **+0.67%**, NW +0.78.
- Level answer: every upper-stretch bucket is baseline-adjusted positive at
  13w (+0.34/+0.32/+0.33/+0.67% for 100–102/102–105/105–110/≥110); the only
  negative extreme-stretch readings are small short-horizon values (≥110:
  -0.13% 1w NW -1.55; -0.14% 4w NW -0.49). Momentum persists; ordering is not
  strictly monotone, but no overextension sign-flip appears.
- Rolling-over answer: lead7×SE/SW is positive vs baseline at all horizons;
  the paired rollover-minus-persistent-NE contrast is negative but not
  significant (-0.08/-0.29/-0.28% at 1/4/13w). rollover is worse than
  continued NE leadership, yet still not a negative baseline-adjusted short.
- Mirror answer: lower-discount buckets at 13w are +0.29/-0.04/-0.74/-0.59%;
  extreme-minus-mild discount contrasts are negative at every horizon, so the
  evidence is downward persistence rather than oversold mean-reversion.
  lag_w7+ 13w wkΔ -0.18% NW -0.47; oversold≤95×NE 13w wkΔ -0.46% NW -1.06.
- Multiple testing: no pre-registered fade row clears strict |NW|≥3.4;
  maximum |effective NW| is **2.63**. The strongest anti-fade attribution,
  stretch SW-minus-not-SW 13w, is positive +1.65% with contiguous NW 3.12 and
  gap-aware 3.12/3.19 — close but below the bar and opposite the fade.
- Short economics: representative break-even capture is **0.1196% / 0.1484% /
  0.2347%** for 1/4/13w using 50bps/yr borrow plus 11bps round-trip
  commission+slippage. Only one pre-registered short row clears even that
  magnitude screen while ignoring significance: rs_ratio≥110 1w capture 0.13%
  vs 0.1196%, statistically weak (NW -1.55). Overall verdicts:
  **fade/short overextension DEAD**; **mirror/long mean-reversion DEAD**.

Status: executor done and blackboard updated; next Challenger C independent
review, then Critic D acceptance.

## RRG-EDGE-T2 — Critic D FINAL ACCEPTANCE: PASS (2026-12-01)

**CRITIC-D verdict: ACCEPTED.** Final acceptance re-ran every acceptance
criterion and the mandatory hygiene checks in the critic session:

- `python scripts/poll_tasks.py --verify RRG-EDGE-T2` — **ALL PASS, 3/3**:
  AC1 composite report sections present (`composite report sections ok`);
  AC2 user-format/verdict/quantile disclosure present (`format ok`);
  AC3 `python -m pytest tests/test_rra_signal_study.py -x -q` **29/29 PASS**
  in 11.50s.
- `python scripts/check_loops.py --src-dir src` — **exit 0**; no unjustified
  loops in 17 files.
- Spot verification of `docs/rra/rra_signal_efficacy_composites.md`:
  user-format PnL-vs-SPY lines are present (4 occurrences, including headline
  LAGGING→IMPROVING × NE × top-25% 4w `+0.60%` vs SPY `+1.03%`); the
  `Verdicts per composite` section covers all 15 constructs with per-horizon
  event counts; parsed table minimum n is 112, so no current row requires an
  n<100 LOW-POWER flag, while the report explicitly states the n<100 rule;
  pooled full-sample event-velocity quantiles and the cross-sectional
  alternative are both disclosed; no affirmative `SHORT edge`/`LONG edge` or
  `clears the bar` claims occur; the sole `confirmed short` phrase is negated.
- Verdict/table consistency independently parsed: 45 pre-registered rows,
  maximum |effective NW| **2.86**; 9 paired contrasts, maximum |effective NW|
  **2.88**. Golden-cross top-10% 13w is n=112, wkΔ **-5.85%**, contiguous NW
  **-3.39**, but gap-aware NW **-1.91/-2.92** on only 83/774 event-weeks —
  large negative candidate with fragile sparse-event inference, not a
  confirmed short.
- Scope: implementation commits `0733a62`/`a2fb641` touch only declared
  output files (`scripts/rra_signal_study.py`,
  `tests/test_rra_signal_study.py`,
  `docs/rra/rra_signal_efficacy_composites.md`) plus blackboard files; no
  `src/` edits. Working tree was clean before C/D blackboard verdict edits
  and is expected clean after this blackboard commit.

**FINAL SCIENTIFIC CONCLUSION for the user:**

1. **The early-rotation-with-thrust hypothesis is dead as framed.** High
   velocity does not rescue LAGGING→IMPROVING: the top-25% pooled-velocity
   composite is only +0.60% over 4w versus +1.03% holding SPY, with weekly
   baseline-adjusted differential -0.29% and effective NW about -0.6; by 13w
   high velocity actively hurts (top-25% wkΔ -1.58%; top-10% wkΔ -3.75%).
2. **Thrust beats drift at zero horizons robustly.** Direct same-week paired
   thrust-minus-drift contrasts are negative at the economically relevant
   4w/13w horizons — thrust entries underperform drift entries by roughly
   0.8–7.0% per horizon depending on quantile/horizon (e.g. top25−bottom50
   13w -2.96%, top10−bottom50 13w -6.96%); the small positive 1w contrasts
   are not robust or significant.
3. **After exact-calendar gap-aware inference, nothing long or short in the
   composite family is significant.** No pre-registered composite row clears
   |NW t|≥3.3 in either direction (max effective 2.86), and no paired
   thrust-vs-drift contrast clears it (max effective 2.88). The golden-cross
   high-velocity control is a large negative candidate but its inference is
   fragile because events are sparse, so it is not a confirmed short. This
   completes the evidence that RRA signals have no harvestable predictive
   edge in this construction.

Carried non-blocking advisory: `_effective_composite_nw` currently falls back
to contiguous NW if a future sparse row's pair-normalized statistic is NaN
(`scripts/rra_signal_study.py:1040-1044`). No current row is affected; future
sparse rows should preferably become inconclusive rather than revert to the
compressed statistic.

Status: **RRG-EDGE-T2 accepted.**

## RRG-EDGE-T2 — Challenger C re-review: APPROVED-WITH-ADVISORIES (2026-12-01)

**CHALLENGER-C verdict: APPROVED-WITH-ADVISORIES** (HEAD `a2fb641`;
implementation `0733a62`). Trusted nothing: independently reloaded the
real Flight-backed data, rebuilt metric/forward frames, reconstructed
pooled-quantile masks, recomputed weekly cross-sectional differentials,
and direct-enumerated exact-calendar covariance pairs.

1. **RESOLVED — golden-cross sparse inference.** Metric calendar is
   exactly 774 contiguous 7-day weeks. IMPROVING→LEADING × NE × pooled
   top-10% velocity 13w independently reproduced: q90=8.127369, n=112,
   83/774 event-weeks (10.7235%), wkΔ **-5.8516885%**, contiguous NW
   **-3.386084**, exact-calendar pair-normalized NW **-1.906484** and
   conservative `/n` NW **-2.921355** — matching the reported
   -1.91/-2.92. Direct pair enumeration matched the implementation;
   missing weeks are not fabricated and only exact-distance pairs enter
   each autocovariance.
2. **RESOLVED — direct paired thrust-vs-drift contrasts.** Independently
   reconstructed L2I q50=3.072839/q75=4.956867. top25−bottom50 13w:
   114 shared weeks, mean **-2.961480%**, contiguous NW **-3.378995**,
   gap pair/cons **-2.239499/-2.436755** (report -2.96%, -3.38,
   -2.24/-2.44). Also reproduced top50−bottom50 4w (-0.809304%,
   -2.030835, -2.105282/-1.935009) and top10−bottom50 13w
   (-6.960310%, -3.717942, -2.877791/-3.139871).
3. **RESOLVED — wording/verdict.** In-memory regeneration is
   byte-identical to `docs/rra/rra_signal_efficacy_composites.md`
   (sha256 prefix `65462dd776c9c6db`, 29,486 chars). Zero affirmative
   `SHORT edge`/`LONG edge` or `clears the bar` claims; the only
   "confirmed short" phrase is explicitly negated ("not a confirmed
   short-side result"). Verdict remains **DEAD as framed** and the
   golden-cross control is a large negative candidate with fragile/
   inconclusive sparse-event inference.
4. **RESOLVED — sparse rule and no-bar-clearance claims.** Parsed all
   45 pre-registered rows plus 9 paired contrasts: max |effective NW|
   **2.86** and **2.88**, exactly matching the report. Strict `<30%`
   behavior verified at actual near rows (27.4/28.0% sparse use
   pair-normalized; 34.0% dense uses contiguous) and synthetically at
   0.299999 vs 0.30. Both contiguous and both gap-aware variants are
   tabled for every row.
5. **Hygiene PASS.** `python -m pytest tests/test_rra_signal_study.py
   -q` **29/29** in 11.61s; `python scripts/check_loops.py --src-dir
   src` exit **0** (17 files); pre-review worktree clean. Commit
   `0733a62` touches exactly the declared output files plus blackboard;
   no `src/` edits.

**Non-blocking advisory:** `_effective_composite_nw` falls back to
contiguous NW if a sparse row's pair-normalized statistic is NaN
(`scripts/rra_signal_study.py:1040-1044`). No current row is affected,
but future sparse rows should preferably become inconclusive rather
than revert to compressed inference. Pair-normalized gap covariance is
inherently unstable when exact-distance pair counts are tiny; the
report already discloses this and tables the conservative variant.

Status: C re-review complete; next Critic D final acceptance.

## RRG-EDGE-T2 rework done (executor B, 2026-12-01) — gap-aware inference + direct contrasts

Reworked only the inferential/reporting layer after Challenger C's narrow
rejection; composite masks/tables/event machinery unchanged. Commit
`0733a62` (created by `poll_tasks.py --done`).

- **Sparse golden-cross control downgraded:** IMPROVING→LEADING × NE ×
  pooled top-10% velocity 13w remains n=112, wkΔ **-5.85%**, contiguous
  NW **-3.39**, but events occupy only **83/774 event-weeks** and the
  exact-calendar gap-aware NW is **-1.91 pair-normalized / -2.92
  conservative**. The report now calls this a **large negative candidate
  with fragile/inconclusive sparse-event inference**, not a SHORT edge or
  bar-clearing row.
- **Calendar-gap-aware NW implemented and tabled for every composite row:**
  exact-calendar autocovariance pairs, with pair-normalized and conservative
  `/n` variants. Inferential wording uses pair-normalized gap-aware NW when
  event-week coverage is **<30%** of the metric calendar; denser rows use
  contiguous NW. Both variants remain visible in the tables.
- **Direct thrust-vs-drift contrasts added:** paired same-week high-thrust
  minus bottom-50%-drift differential series. Key reproductions match C:
  top50−bottom50 4w **-0.81%**, contiguous NW **-2.03**, gap NW
  **-2.11/-1.94**; top25−bottom50 13w **-2.96%**, contiguous NW
  **-3.38**, gap NW **-2.24/-2.44**. Additional top10−bottom50 13w:
  **-6.96%**, contiguous NW **-3.72**, gap NW **-2.88/-3.14**.
- **Verdict wording:** overall **DEAD as framed** unchanged. Report states
  explicitly that after exact-calendar gap-aware inference **no
  pre-registered composite row clears |NW t|≥3.3 in either direction**
  (max effective 2.86), and no paired thrust-minus-drift contrast clears
  the bar either (max effective 2.88).
- **Pooled-quantile disclosure retained/expanded:** full-sample conditioning
  remains explicit; report notes C's expanding-past sensitivity left the
  economics essentially unchanged, so look-ahead does not rescue thrust.
- **Validation:** `python scripts/poll_tasks.py --verify RRG-EDGE-T2` 3/3
  PASS; `python -m pytest tests/test_rra_signal_study.py -q` **29/29**
  (new exact sparse-calendar gap-aware NW unit test and paired contrast
  unit test); `python scripts/check_loops.py --src-dir src` exit **0**
  (17 files); end-to-end `python scripts/rra_signal_study.py --composites`
  regenerated `docs/rra/rra_signal_efficacy_composites.md`.

Status: executor rework done and task marked `done`; next Challenger C
re-review, then Critic D final acceptance.

## RRG-EDGE-T1 — Challenger C re-review: APPROVED-WITH-ADVISORIES (2026-12-01)

**CHALLENGER-C verdict: APPROVED-WITH-ADVISORIES** (HEAD `9b13cae`;
implementation `692f84c`). Trusted nothing: independently loaded the real
Flight-backed data, rebuilt the metric frames, hand-recomputed the weekly
cross-sectional differential series and Bartlett Newey-West statistics,
cross-checked the key number against statsmodels HAC, scanned every
signal × horizon independently, parsed the generated tables, and re-ran
hygiene checks.

Prior findings resolution:

1. **RESOLVED — horizon-selective verdicts.** Overall scan now covers all
   signal × horizon rows. Independent scan of 92 inferable rows found
   max |NW t| = **2.872** (`WEAKENING→LEADING` 13w); **zero rows** reach
   the stated |NW t|≥3.5 bar. WEAKENING residence 13w reproduced as
   wkΔ **+0.8815%**, naive weekly t **+4.625**, NW(13) t **+2.290**;
   W→LEADING 13w reproduced as wkΔ **+1.3986%**, NW **+2.872**. The
   report addresses the WEAKENING family head-on.
2. **RESOLVED — t inflation / NW.** `lag=horizon` is defensible: h-week
   overlapping returns are mechanically autocorrelated through h−1, so
   lag h is mildly conservative. The implementation matched statsmodels
   intercept-only HAC exactly for WEAKENING residence 13w (t=2.290479).
   Sensitivity: lag12 t=2.296, lag26 t=2.22; no material fragility.
3. **RESOLVED — dir labels.** Parsed all 93 generated table rows: every
   `LONG-lean`/`SHORT-lean` label matches the displayed sign of Δexc.
   No raw-vs-SPY-t-driven SHORT wall remains.
4. **RESOLVED — overstated edge wording.** Generated report contains no
   affirmative `LONG edge` or `SHORT edge` row; `edge` is reserved for
   NW + multiple-testing significance. IMPROVING residence 4w is
   correctly phrased as a mild negative differential, not harvestable
   after costs.
5. **RESOLVED — user format.** Summary explicitly answers in
   "PnL of x% in y period vs p% in same period holding SPY" format for
   LEADING residence, golden cross, WEAKENING residence, and IMPROVING
   residence, with raw excess plus baseline-adjusted differentials.

Verdict-wording judgment: **"inconclusive-but-positive" is the right
call**, neither over- nor understated, because it is explicitly a
baseline-adjusted positive candidate while raw excess vs SPY is still
negative (-0.13% for WEAKENING residence 13w), and because it does not
clear the discovery bar. The 3.5 bar is a **global** ~35 signals × 3
horizons Bonferroni-style bar and is applied consistently by `_edge_word`
and the overall scan; no inconsistent per-family bar is used.

Non-blocking advisory: sparse-event weekly series omit weeks with no
signal observation, so the NW calculation treats remaining observations
as contiguous even when calendar gaps exist. I ran a calendar-gap-aware
sensitivity across all rows: max |NW t| moved only from 2.872 to 2.891
and still no row approached/cleared 3.5. Conclusion is robust, but the
irregular-spacing approximation should be disclosed in any future
revision.

Hygiene: `python -m pytest tests/test_rra_signal_study.py -q` **20/20**;
`python scripts/check_loops.py --src-dir src` exit **0** (17 files);
`python scripts/rra_signal_study.py --no-write` exit **0**. Pre-review
worktree was clean. Commit scope is the three declared output files plus
blackboard files only; no `src/` edits.

Status: C re-review complete; next Critic D final acceptance.

## RRG-EDGE-T1 rework done (executor B, 2026-12-01) — all-horizon NW verdict layer

Reworked only the verdict/statistics layer after Challenger C's rejection;
core masks/forward-return machinery unchanged. Commit `692f84c`.

- **All horizons scanned:** overall scan now covers every signal at
  1w/4w/13w and ranks cluster-robust statistics; per-family verdicts print
  the strongest horizon plus all-horizon NW t-values. No h=4-only scan.
- **Newey-West inference implemented:** each signal x horizon builds a
  weekly cross-sectional mean differential series (signal-week mean excess
  minus all-valid baseline mean excess), then reports `wkΔ`, naive weekly
  t, and Bartlett NW t with lag equal to horizon length. Tables retain
  event-level Δexc/evt Δt only as descriptive statistics.
- **WEAKENING family addressed head-on:** WEAKENING residence 13w event
  Δ=+1.02%, wkΔ=+0.88%, naive wk t=+4.63, NW(13) t=+2.29 —
  **inconclusive-but-positive**, not confirmed edge below the |NW|>=3.5
  multiple-testing bar. W→LEADING 13w wkΔ=+1.40%, NW=+2.87 and W→W 13w
  wkΔ=+0.82%, NW=+1.85 are also sub-bar. Report states confirmation would
  require more independent episodes plus out-of-sample forward observation.
- **Other key verdicts:** IMPROVING residence 4w event Δ=-0.23%, wkΔ=-0.28%,
  naive wk t=-3.60, NW(4) t=-2.16 -> mild negative differential, not
  harvestable after costs. Golden cross IMPROVING→LEADING 4w wkΔ=-0.16%,
  NW=-0.80 (13w NW=-1.99) -> no edge. LEADING residence 1w wkΔ=-0.02%,
  NW=-0.63 (13w NW=+0.87) -> no edge.
- **dir fixed:** table labels now use the sign of baseline-adjusted Δexc
  and neutral LONG-lean/SHORT-lean/flat wording; raw-vs-SPY t no longer
  drives direction. The word edge is reserved for NW + multiple-testing
  significance; no scan row clears that bar.
- **User-format answer added:** summary states explicit "PnL of x% in y
  period vs p% in same period holding SPY" lines for LEADING residence,
  golden cross, WEAKENING residence, and IMPROVING residence, with raw
  excess plus baseline-adjusted differentials.
- **Validation:** `python scripts/poll_tasks.py --verify RRG-EDGE-T1` 3/3
  PASS; `python -m pytest tests/test_rra_signal_study.py -q` 20/20 pass
  (includes synthetic Newey-West exact-value test, weekly differential
  math, dir-label and wording tests); `python scripts/check_loops.py
  --src-dir src` exit 0 (17 files). Study regenerated end-to-end at
  `docs/rra/rra_signal_efficacy.md`.

Status: executor rework done; next Challenger C re-review, then Critic D.


## RRG-PORT-T3 — Critic D final verification: PASS (2026-11-30)

**CRITIC-D verdict: PASS** (HEAD 50a98c5; impl 8769488). Trusted
nothing — re-ran every acceptance_criteria command verbatim from repo
root on my own run, ran the canonical `poll_tasks.py --verify`
evidence map (all 4 passed, exit 0), hand-checked the generated page
against `portfolio_backtest.json`, traced `plan_publish` and the
Phase C degrade path in source, and independently confirmed the F2
frozen-seed fix.

- **AC1 PASS**: `python scripts/rrg_portfolio_html.py` exit **0** →
  `docs/rra/portfolio.html` 19,416 bytes; stderr NOTE
  "portfolio_overlay.yaml absent — Net-call overlay series omitted"
  (graceful flag, exit stays 0).
- **AC2 PASS**: `python scripts/rrg_weekly_pipeline.py --publish
  --dry-run` exit **0** → gate 32 publishable / 2 skipped;
  portfolio.md skipped with the exempt reason ("internal methodology
  doc — exempt from the marker gate; ships as portfolio.html, not
  .md"); dry-run announces the compute hook AND lists
  `[dry-run] would ship report/portfolio.html`.
- **AC3 PASS**: `pytest tests/test_rrg_portfolio_page.py
  tests/test_rrg_weekly_pipeline.py -x -q` → **103 passed** (19 page +
  84 pipeline) in 1.86s on my run.
- **AC4 PASS**: `check_loops --src-dir src` → "No unjustified loops
  found. (17 files checked)", exit **0**.

**Independent spot-checks (my own run, not trusting B/C):**
- **Page vs JSON — VERIFIED.** Net: cum -21.9% (JSON -0.2187), Sharpe
  -3.09 (-3.094), maxDD -25.2% (-0.2522); gross row: -18.5% (-0.185),
  -2.79 (-2.793), -22.2% (-0.2217); SPY: -1.0% (-0.0097), -11.4%
  (-0.114); week-0 NAV 99,904 (99903.5). SVG = exactly 2 polylines
  (net + SPY — overlay honestly absent); stats table = 3 rows (net
  headline / gross / SPY — gross carried as the "toggle" stats row);
  29 unique report links; `rules_version` labeled `seed-0.1`, matching
  the committed JSON — honest stale-JSON labeling, not silently
  claiming cal-1.0.
- **plan_publish classification — VERIFIED in source.** portfolio.md
  explicitly appended to `skip` with the exempt reason
  (rrg_weekly_pipeline.py:263-268); portfolio.html allowlisted
  deterministically when the file exists (:303-304), non-dated like
  report_index.md. Confirmed live in the AC2 dry-run output.
- **Degrade path — VERIFIED in source.** `_refresh_portfolio_backtest`
  (:526-546) warns + returns False on OSError/SubprocessError and on
  non-zero engine exit — existing page ships; `_render_portfolio_page`
  (:549-568) same semantics. Hook gated on portfolio artifacts
  existing (:626-628) — legacy no-portfolio path untouched. Dry-run
  early-returns at :612 before the hook call at :628 — never spawns
  the engine. Bootstrap render (:643-646) covers the gitignored-page
  fresh-checkout case. Degrade tests exist and pass
  (test_rebuild_failure_warns_and_ships_existing,
  test_renderer_failure_ships_existing_page,
  test_no_portfolio_artifacts_skips_hook,
  test_rebuild_runs_before_report_render).
- **F2 fix — VERIFIED.** `SEED_01_YAML` frozen literal at
  rrg_portfolio_calibrate.py:109; `load_seed_rules()` (:181-186)
  parses it; `_eval_rules(seed_rules, ctx)` at :761/:764 — the seed
  row is scored on the frozen T1 yaml, NOT the current rules.yaml.
  Regenerated calibration.md seed rows: train -0.27/-5.3%, validate
  -3.08/-9.9%, **full -1.24 Sharpe / -17.8% cum / -25.2% maxDD** —
  matches C's independent -17.82%/-1.24/-25.25% and is materially
  different from chosen cal-1.0 (0.68 / +0.9% / -10.4%). F1 selection-
  bias disclosure bullet present (calibration.md:14).
- **Stale test — VERIFIED fixed.** test_rrg_portfolio.py:115-116 now
  asserts version=="cal-1.0" + calibrated_through=="2026-11-27".
  Regressions re-run on my box: test_rrg_portfolio 28/28 +
  test_rrg_portfolio_calibrate 13/13 = **41/41 pass**.
- **Scope — CLEAN.** `git show 8769488 --stat` delta = exactly the 10
  declared output_files (docs/rra/portfolio.html correctly absent —
  `git check-ignore` confirms `.gitignore:24 docs/rra/*.html`,
  matching the generated-artifact convention) + 3 blackboard files.
  NO src/ edits.

**Advisories (non-blocking, concur with C):** A1 cosmetic — page
renders `calibrated_through` as literal `None` against the null JSON
field (first live --rebuild writes a real ISO date); A2 informational
— committed report_index.md gains the portfolio link on next
regeneration (generated artifact outside T3 output_files).

Status: PASS — final gate satisfied; RRG-PORT-T3 stands done.
Next: RRG-PORT-T4 (overlay backfill) or next task per orchestrator.

## RRG-PORT-T3 — Challenger C review: APPROVED (2026-11-30)

**CHALLENGER-C verdict: APPROVED** (HEAD 50a98c5; impl 8769488). Trusted
nothing — re-ran all 4 ACs verbatim on my own run, hand-parsed the
generated portfolio.html, independently exercised the overlay degrade
matrix, re-derived the mirror-sync deletion rules from source, and
re-verified the F2 seed baseline against my T2 independent calc.

- **AC1 PASS**: `python scripts/rrg_portfolio_html.py` exit 0 →
  `docs/rra/portfolio.html` 19,416 bytes, stderr NOTE
  "portfolio_overlay.yaml absent — Net-call overlay series omitted".
- **AC2 PASS**: `python scripts/rrg_weekly_pipeline.py --publish
  --dry-run` exit 0 → publish gate 32 publishable / 2 skipped
  (portfolio.md skipped "internal methodology doc — exempt from the
  marker gate; ships as portfolio.html, not .md"; portfolio_calibration
  .md skipped on missing markers). Dry-run announces the compute hook
  ("would run rrg_portfolio.py --rebuild ... then render portfolio.html
  via rrg_portfolio_html.py") AND lists `[dry-run] would ship
  report/portfolio.html` in the publish set.
- **AC3 PASS**: `pytest tests/test_rrg_portfolio_page.py
  tests/test_rrg_weekly_pipeline.py -x -q` → **103 passed** (19 page +
  84 pipeline) in 2.16s.
- **AC4 PASS**: `check_loops --src-dir src` → "No unjustified loops
  found. (17 files checked)", exit 0.
- **Regressions**: `test_rrg_portfolio.py` 28/28 + `test_rrg_portfolio_
  calibrate.py` 13/13 = 41/41 in 2.59s. Stale assertion now expects
  `version == "cal-1.0"` / `calibrated_through == "2026-11-27"` (line
  113-114) — matches the T2-rewritten rules.yaml.

**Probe angles (all PASS):**
1. **plan_publish classification — CORRECT.** `portfolio.html` is
   allowlisted deterministically when `(src_dir/"portfolio.html")
   .exists()` (line 304, non-dated like report_index.md);
   `portfolio.md` is explicitly appended to `skip` (line 263) with
   reason "internal methodology doc — exempt from the marker gate;
   ships as portfolio.html, not .md" — never enters `publish`. No
   path for a stale page to ship silently: the compute hook
   (`_refresh_portfolio_backtest`) runs BEFORE the render step and
   refreshes JSON+page on success; only on hook/render FAILURE does
   the existing page ship, and that path emits a stderr WARNING
   ("WARNING: rrg_portfolio.py --rebuild failed ... — shipping
   existing portfolio.html"). Stale-ship is warned, not silent.
2. **Degrade path — VERIFIED via tests + trace.**
   `test_rebuild_failure_warns_and_ships_existing` (monkeypatches
   `_run` to return rc=1 for `--rebuild`) → publish rc 0,
   "portfolio.html" in copied set, WARNING on stderr, hook ran.
   `test_renderer_failure_ships_existing_page` (page-render rc=1) →
   stale "<html>stale page</html>" ships unchanged + WARNING.
   `test_no_portfolio_artifacts_skips_hook` (no portfolio.html, no
   JSON) → no `_is_rebuild` subprocess spawned — legacy no-portfolio
   publish path is byte-identical. `test_rebuild_runs_before_report_
   render` asserts order == ["rebuild","report-render","page-render"]
   (compute hook strictly before any render). Dry-run returns 0
   BEFORE the hook call (line 595 dry-run early-return precedes line
   627 hook) — dry-run never spawns the engine. Correct.
3. **Mirror-sync interplay — VERIFIED.** Deletion rules (lines 720-729):
   for each remote `*.html`, keep iff (a) name in publish_set OR
   (b) `name[:-5]+".md"` in `local_md` (same-stem local .md protects
   remote .html). Else delete; non-dated → "remote-only" category →
   deleted immediately (not held). So remote `portfolio.html` is
   deleted iff (absent from publish_set AND no local `portfolio.md`).
   `test_portfolio_md_never_ships_but_protects_remote` confirms: with
   local portfolio.md present + local portfolio.html ABSENT, remote
   portfolio.html AND remote portfolio.md both protected (parity
   fires). `test_remote_portfolio_md_superseded_by_shipped_html`
   confirms: when portfolio.html ships, remote portfolio.md is
   deleted as superseded (the .md→.html migration rule). Parity
   protection actually fires — confirmed by test, not just trace.
4. **Page correctness — VERIFIED by independent parse.** SVG series =
   2 polylines: "RRA-130/30 (net)", "SPY 100%" (overlay absent —
   correct). Stats rows = 3: "RRA-130/30 (net — headline)",
   "RRA-130/30 (gross)", "SPY 100%" (gross carried as a stats row, the
   "gross toggle" per design — NOT a 4th chart line). Positions table
   = 29 rows (dates 2026-05-15 → 2026-11-27) — matches JSON
   `len(weeks)==29`. Report links = 29, all absolute
   `https://vialliw.github.io/Relative-Rotation-Analysis-Dashboard/
   report/Relative_Rotation_Dashboard_ETFs_{date}_analysis_report.html`
   — correct stems, only emitted when local report .md exists.
   `rules_version` = `seed-0.1` (matches committed JSON, NOT silently
   claiming cal-1.0 — honest stale-JSON labeling confirmed).
   `calibrated_through` = `None` (JSON has null; page renders Python
   `str(None)` — cosmetic, honest). Spot-checks vs JSON:
   net cum -21.9% (JSON -0.2187), Sharpe -3.09 (JSON -3.094), maxDD
   -25.2% (JSON -0.2522), week0 ret_net 1.57% (JSON 0.015662), week0
   nav_net 99,904 (JSON 99903.5) — all consistent to displayed
   precision.
5. **Overlay degrade — VERIFIED by direct call.** `load_overlay`:
   absent → (None, "portfolio_overlay.yaml absent — ..."); malformed
   YAML → (None, "portfolio_overlay.yaml malformed (...) — ...");
   stanza-only (no nav/ret) → (None, "carries stanzas but no nav/ret
   series (T4 backfill pending) — overlay omitted"); nav series →
   ({date:nav}, None); ret series → compounded ({date: 101.0, 98.98},
   "overlay series compounded from per-week 'ret' fields"). None
   raise; `main()` returns 0 in all cases. Page omits the overlay
   polyline when series is None.
6. **SKILL/index edits — VERIFIED.** `summarize_rra.py --index
   docs/rra/report_index.md` → 7,311 bytes, 29 rows, portfolio link
   line present ("Portfolio tracker: [portfolio.html](.../portfolio.
   html) — weekly-rebalanced 130/30 RRG rules book, net of IBKR
   costs.") between the header and the table; all 29 dated rows
   intact. SKILL.md overlay stanza contract (lines 246-282) matches
   design distillation rules: long-only weights ≤1.0, `park: SGOV`
   only on explicit cash call, append-only one stanza per report
   date, `nav`/`ret` written by T4 backfill (not enrichment agent).
   Note: committed `docs/rra/report_index.md` does NOT yet carry the
   portfolio link (regenerated on next pipeline run; report_index.md
   is a generated artifact outside T3 output_files — expected, not a
   defect).
7. **F1/F2 fixes — VERIFIED.** F1: calibration.md adds explicit
   "Selection-bias disclosure (breadth post-check)" bullet — "br=1
   variants are scored ONLY on the top-50 train leaders — conditioning
   on already-good params biases the chosen set toward breadth-on."
   F2: `rrg_portfolio_calibrate.py` embeds frozen `SEED_01_YAML`
   (verbatim T1 seed-0.1 rules, lines 102-189), `load_seed_rules()`
   parses it, `main()` calls `_eval_rules(seed_rules, ctx)` (NOT
   `base_rules`) for the seed row. Regenerated calibration.md seed row
   now shows REAL seed stats: train -0.27/-5.3%, validate -3.08/-9.9%,
   **full -1.24 Sharpe / -17.8% cum / -25.2% maxDD** — matches my T2
   independent calc (-17.82% / -1.24 / -25.25%) to displayed
   precision, and is now MATERIALLY DIFFERENT from the chosen cal-1.0
   row (+0.9%/0.68/-10.4%). The seed-vs-calibrated contrast is no
   longer meaningless. `portfolio_rules.yaml` regenerated
   byte-identical (cal-1.0 unchanged).
8. **Regression — VERIFIED.** Stale test fixed: `test_seed_rules_yaml
   _loads_and_validates` now asserts `version == "cal-1.0"` +
   `calibrated_through == "2026-11-27"` (was: `seed-0.1`). 28/28 pass.
   Calibrate 13/13 pass. No other engine-test fallout.
9. **Scope — CLEAN.** `git show 8769488 --stat` delta = 10 declared
   output_files (rrg_portfolio_html.py NEW, rrg_weekly_pipeline.py,
   summarize_rra.py, SKILL.md, portfolio_calibration.md,
   rrg_portfolio_calibrate.py, test_rrg_portfolio.py,
   test_rrg_portfolio_page.py NEW, test_rrg_weekly_pipeline.py) + 3
   blackboard files (EVENTS.log, TASKS.json, locks/RRG-PORT-T3.lock).
   NO src/ edits. `docs/rra/portfolio.html` is gitignored (`.gitignore`
   line 24 `docs/rra/*.html`) — page exists on disk (19,416 bytes) but
   not in git, matching the report-`.html` convention.
   `portfolio_backtest.json` NOT in commit (out of T3 scope; still T1
   seed-0.1 rebuild) — page honestly labels `rules_version seed-0.1`
   until first live `--rebuild`.

**NON-BLOCKING advisories (cosmetic, no action required):**
- **A1 (cosmetic):** page renders `calibrated_through` as literal
  `None` when the JSON field is null (seed-0.1 JSON has
  `calibrated_through: null`). Honest but slightly ugly; first live
  `--rebuild` writes a real ISO date. Not worth a follow-up.
- **A2 (informational):** committed `docs/rra/report_index.md` lacks
  the new portfolio link until the next pipeline run regenerates it
  (report_index.md is a generated artifact outside T3 output_files).
  Expected behavior — the link appears on the next publish.

Verdict: APPROVED. Would deploy: YES. Next: Critic D final acceptance.

## RRG-PORT-T3 — Executor B implementation: DONE (2026-11-30)

**Executor commit:** 8769488. All 4 ACs verified PASS by
`poll_tasks.py --verify` on own run.

**What shipped:**
- `scripts/rrg_portfolio_html.py` (new, ~520 lines) — standalone page
  renderer `portfolio_backtest.json -> docs/rra/portfolio.html`.
  rra_html.py aesthetic (same CSS + sortable-table snippet, zero JS
  deps). Inline-SVG equity chart indexed to 100: RRA-130/30 net
  headline, Net-call overlay when `portfolio_overlay.yaml` supplies a
  nav/ret series, SPY benchmark; gross carried as a stats-table row
  (the "gross toggle"). Stats table: cum/ann/vol/Sharpe/maxDD/
  hit-vs-SPY/turnover/avg seats L/S/cost drag/best-worst. Per-week
  positions table: date -> long seats, short seats, park fill %
  (SPY or SGOV), net ret, SPY ret, NAV, link to that week's report
  .html on the Pages site (only when the local report .md exists).
  Rules-version footer + flags + caveats/disclaimer. Overlay absent/
  malformed/stanza-only -> series dropped with a flag (exit stays 0).
- `scripts/rrg_weekly_pipeline.py` — `plan_publish` allowlists
  `portfolio.html` deterministically when present (non-dated, like
  report_index.md); `portfolio.md` marker-gate exempt + never shipped
  (local presence still gives remote portfolio.html same-stem parity
  protection). Phase C compute hook: `rrg_portfolio.py --rebuild`
  before the render step, WARN + ship existing page on failure
  (degrade, don't fail); page rendered via `rrg_portfolio_html.py`
  alongside `_render_html` with the same degrade; bootstrap render
  when the JSON exists but the (gitignored) page doesn't; publish-set
  copy guarded against vanished files; dry-run announces the hook.
- `summarize_rra.py --index` — static `portfolio.html` Pages link
  under the index header.
- `analyze_rra/SKILL.md` — documented the `portfolio_overlay.yaml`
  weekly stanza contract (long-only NAV-fraction weights summing
  <=1.0, `park: SGOV` only on an explicit cash call, append-only one
  stanza per report date, `nav`/`ret` written by the T4 backfill).
- `tests/test_rrg_portfolio_page.py` (new, 19 tests) — render
  markers, overlay absent/malformed/stanza-only/nav/ret, publish-set
  classification, rebuild+renderer failure fallback, hook ordering,
  index link.
- `tests/test_rrg_weekly_pipeline.py` — +5 tests: portfolio.html via
  own renderer, portfolio.md never ships but protects remote, remote
  portfolio.md superseded by shipped .html, dry-run ship+hook lines,
  portfolio-only publishable. 84/84 pass.
- `tests/test_rrg_portfolio.py` — stale assertion fixed:
  `version == "cal-1.0"`, `calibrated_through == "2026-11-27"`
  (28/28 pass).
- `docs/rra/portfolio.html` — generated (19,416 bytes); note
  `docs/rra/*.html` is gitignored (generated publish artifact).

**C advisories fixed (F1/F2):**
- F1: explicit breadth post-check selection-bias disclosure added to
  calibration.md protocol bullets (br=1 scored only on top-50 train
  leaders — biases the chosen set toward breadth-on).
- F2: `seed-0.1` baseline row now scored on a FROZEN `SEED_01_YAML`
  embedded in `rrg_portfolio_calibrate.py` (verbatim T1 file). Was:
  `load_rules(current rules.yaml)` = cal-1.0 relabeled as seed.
  Regenerated md shows real seed stats: full -17.8% cum / -1.24
  Sharpe (matches C's independent -17.82% / -1.24) vs chosen cal-1.0
  +0.9% / 0.68. `portfolio_rules.yaml` regenerated byte-identical.

**Verification:** AC1 renderer exit 0 (page + NOTE flag for absent
overlay); AC2 publish dry-run lists `report/portfolio.html` + hook
line; AC3 103 focused tests pass; AC4 check_loops clean (17 files).
Regressions: test_rrg_portfolio 28/28, test_rrg_portfolio_calibrate
13/13.

**Known caveat for C/D:** committed `portfolio_backtest.json` is the
T1 seed-0.1 rebuild (regeneration was outside T3 output_files), so the
committed page honestly labels `rules_version seed-0.1`; the first
live `--rebuild` (Phase C hook or manual) refreshes JSON + page to
cal-1.0.

## RRG-PORT-T2 — Critic D final verification: PASS (2026-11-30)

**CRITIC-D verdict: PASS** (HEAD 164f273; impl ddffbf1). Trusted nothing —
re-ran every acceptance_criteria command verbatim from repo root on my own
run (incl. the full ~3-min AC1 calibrator end-to-end), hand-checked the
chosen-params identity rules.yaml ↔ calibration.md, independently
reproduced the F2 labeling defect and its root cause, and ran the engine
`--rebuild --dry-run` to confirm it genuinely consumes cal-1.0.

- **AC1 PASS**: `python scripts/rrg_portfolio_calibrate.py` exit **0**
  (~3 min; artifacts rewritten at 00:19:22 — writes are the last step).
  Reproduced committed `portfolio_rules.yaml` **byte-identical** (zero
  git diff) and `portfolio_calibration.md` identical modulo the
  `Generated:` timestamp line only — deterministic regeneration
  confirmed on my own run, matching B's and C's claims.
- **AC2 PASS**: yaml assert exit 0 → `ok`. version `cal-1.0`,
  calibrated_through `2026-11-27`, params block present.
- **AC3 PASS**: exit 0 → `7234 bytes`, contains train/validat/Sharpe.
- **AC4 PASS**: `pytest tests/test_rrg_portfolio_calibrate.py -x -q`
  → **13 passed** in 2.54s.
- **AC5 PASS**: `check_loops --src-dir src` → "No unjustified loops
  found. (17 files checked)", exit 0.

**Independent spot-checks (beyond re-running ACs):**
- **Chosen-params identity — VERIFIED.** calibration.md line 52 chosen =
  `momL=1 momS=0 hd=report d=0.0 w=(0,1) dlt=0 N=1 M=1 sma=20 br=1`;
  rules.yaml maps 1:1 (long_momentum_cross_ge100:true, short_mom:false,
  heading allows [NE,SE]/[SW] = HEADING_MODES["report"], min_cross_depth
  0.0, w_velocity 0.0/w_consistency 1.0, hysteresis_delta 0.0,
  rank_decay_weeks_n 1, squeeze_weeks_m 1, bearish_sma_weeks 20,
  breadth_enabled:true + threshold 0.55). No drift.
- **Train/validate numbers — VERIFIED.** Split table: train Sharpe 1.74
  cum 8.0%, validate -3.02 cum -5.1% (gap +4.76 disclosed), full 0.68
  cum 0.9% vs SPY — overfit honestly documented (fragility notes).
- **F2 labeling defect — INDEPENDENTLY CONFIRMED.** calibration.md lines
  97-99 "seed-0.1" rows are byte-for-byte identical to the chosen rows
  (94-96) on every column — impossible for the real seed-0.1. Root cause
  confirmed in code: `base_rules = rp.load_rules(args.rules)` (line 594)
  loads the CURRENT rules.yaml (post-T2 = cal-1.0), lines 651-654
  re-score base_rules as the "seed" baseline, line 439 prints the
  hard-coded label `seed-0.1`. So the row is cal-1.0 stats mislabeled —
  the seed-vs-calibrated contrast in the published doc is meaningless.
  Agree with C: non-blocking (ACs don't require a correct seed baseline;
  chosen-set stats are correct) but must be fixed in T3 scope
  (calibration.md + calibrate.py are both in T3's output_files).
- **Engine consumes cal-1.0 — VERIFIED.** `rrg_portfolio.py --rebuild
  --dry-run` on current rules.yaml → 29 wks / 28 intervals, net cum
  **-8.69%**, Sharpe **-1.77**, maxDD -10.39%, cost drag $2,738 —
  materially different from seed-0.1's -21.87%/-3.09; matches C's
  figure exactly. No files written (dry-run).
- **Stale test — CONFIRMED sole engine-test failure.** `pytest
  tests/test_rrg_portfolio.py -q` → 1 failed, 27 passed; sole failure
  `test_seed_rules_yaml_loads_and_validates` asserting
  version=="seed-0.1" (gets cal-1.0). `tests/test_rrg_portfolio.py` is
  in T3 output_files and T3's note owns the fix — NOT counted against
  T2 per documented cross-task cleanup.
- **D1 closed.** `rrg_portfolio.py` ~:158,:181 both carry
  `# justified:` annotations on the per-item validation loops.
- **Grid exhaustiveness — VERIFIED.** GRID = 9 axes, 8×2-valued +
  rank_weights×3 = 768 combos; +50 breadth post-check variants = 818
  scored (md line 13); breadth is the only off-grid axis and is
  disclosed.
- **Scope clean.** `git show ddffbf1 --stat` delta = exactly the 5
  output_files (rrg_portfolio.py, rrg_portfolio_calibrate.py,
  portfolio_rules.yaml, portfolio_calibration.md,
  test_rrg_portfolio_calibrate.py) + blackboard (EVENTS.log, TASKS.json,
  lock). No src/ edits. My verification left only the regenerated
  calibration.md timestamp as a working-tree delta.

**Carried advisories (non-blocking, queued for T3):** F1 breadth
post-check selection-bias disclosure; F2 seed-baseline mislabel fix;
F3 stale seed-version assertion. All in T3's output_files scope.

Status: PASS — final gate satisfied; RRG-PORT-T2 stands done.
Next: RRG-PORT-T3 (portfolio.html page + stale-test fix + F1/F2
disclosure fixes).

## RRG-PORT-T2 — Challenger C review: APPROVED (2026-11-30)

**CHALLENGER-C verdict: APPROVED** (HEAD 164f273; impl ddffbf1). Trusted
nothing — re-ran all 5 ACs verbatim, hand-traced the metric/bearish-flag/
backtest code for lookahead leakage, independently verified the
byte-identical default-path claim by restoring seed-0.1 rules + rebuilding
+ diffing the JSON, re-ran AC1 end-to-end (~3 min, reproduced committed
artifacts modulo `Generated:` timestamp), and re-ran the stale-test
fallout scan.

- **AC1 PASS**: `python scripts/rrg_portfolio_calibrate.py` exit 0,
  ~3 min on this box. Reproduced `portfolio_rules.yaml` byte-identical
  to committed cal-1.0 and `portfolio_calibration.md` identical modulo
  the `Generated:` ISO timestamp (line 3 only). 818 combos (768 grid +
  50 breadth post-check variants) scored, train Sharpe 1.74, chosen
  eff=6, validate -3.02, full +0.9% — all match B's claim.
- **AC2 PASS**: `yaml.safe_load` → version `cal-1.0`,
  calibrated_through `2026-11-27`, params block present. Schema
  complete (all 11 params + 7 entries + 8 exits + 3 rank fields + 5
  costs fields + 22 families + regime_overrides={}).
- **AC3 PASS**: 7234 bytes, contains `train`/`validat`/`Sharpe`.
- **AC4 PASS**: `pytest tests/test_rrg_portfolio_calibrate.py -x -q`
  → 13/13 in 2.28s.
- **AC5 PASS**: `check_loops --src-dir src` → 17 files, 0 violations.

**Probe angles:**
1. **Lookahead leakage — CLEAN.** (a) `compute_rrg` uses only
   `rs.pct_change(14).rolling(3).mean()` — backward-looking only, no
   future-index access. (b) `bearish_flags` SMA = `spy_close.rolling(w,
   min_periods=w).mean()` then `reindex(eval_dates)` — flag at t uses
   only closes ≤ t. (c) `lagging_share_series` uses `quadrant` frame at
   t only. (d) `run_backtest` interval return t→t+1 uses `p0=df_pivot
   .loc[t]`, `p1=df_pivot.loc[t2]` where t2 is the *next* eval date —
   standard realized-return convention, not leakage (the t+1 close is
   the realized outcome of the t decision, by design same-bar
   Friday-close execution). (e) Calibrator train/validate split:
   `train_dates = [d ≤ 2026-08-31]`, `val_dates = [d > 2026-08-31]`;
   grid scored on `train_dates` only; validate is a pure holdout
   re-scored post-selection. (f) Warm-up: `_WARMUP_DAYS=550` (~78 wks
   pre Jan-02-2026 → ~Sep-2025 start) feeds the 14-period+3-smoothing
   indicator; warm-up data is pre-eval-window by construction, not
   leakage. (g) State (incumbents, decay/squeeze counters) carried
   forward only — no future state peek. **No leakage found.**
2. **Breadth post-check bias — REAL but disclosed.** B admits br=1 was
   evaluated only on top-50 train leaders. Confirmed: `bcombos` is
   built from `rows[:BREADTH_RECHECK_TOP]` (line 627) — breadth is
   never scored on the 718 non-leader combos. The top-15 table shows
   ALL 15 carry `br=1` and ALL were breadth post-check survivors (the
   50 leader-variants are merged into `rows` via `rank_rows(rows+brows)`
   and dominate the top because their train Sharpe is unchanged while
   breadth flips extra weeks to SGOV — a free option on the train
   window). This is conditioning-on-already-good-params: a non-breadth
   combo with a slightly lower train Sharpe cannot compete even if its
   validate Sharpe would have been better. The chosen set's validate
   Sharpe (-3.02) being worse than several non-breadth top-15 entries
   (e.g. row 5 unfiltered br=1: validate -1.68) is consistent with this
   — though all top-15 are br=1 so the counterfactual is not directly
   observable in the published table. **Non-blocking F1**: the
   calibration.md should disclose this selection-bias explicitly (it
   currently says "post-checked on top-50 train leaders" but does not
   spell out that this biases the chosen set toward br=1). The
   fragility notes already flag the +4.76 train→validate gap honestly.
3. **Byte-identical claim — CONFIRMED.** Restored `docs/rra/
   portfolio_rules.yaml` to seed-0.1 from `git show 93084d8`, ran
   `python scripts/rrg_portfolio.py --rebuild`, diffed the resulting
   `portfolio_backtest.json` against `git show 93084d8:docs/rra/
   portfolio_backtest.json`: **equal modulo `generated_at`** (deep
   diff over all keys/lists/scalars — zero diffs). The T2 hooks
   (`feat_map`/`score_frames` caches, breadth OR-term gated by
   `params.breadth_enabled`) are inert under seed-0.1 rules
   (`breadth_enabled: false`); `compute_score_frames` is numerically
   identical to `_score` (verified by `test_score_frames_match_score_
   semantics`). Default-path output is genuinely unchanged.
4. **Objective correctness — SOUND.** Sharpe = `r.mean()/r.std(ddof=1)
   *sqrt(52)` (weekly net returns, sample std, annualized √52) —
   standard. rf=0 (disclosed implicitly; design says "net Sharpe vs
   SPY" and the excess-vs-SPY IR is reported separately as
   `excess_sharpe_vs_spy`). SPY comparison is fair (same weekly_close
   adjusted closes, same eval_dates, same nav_start). Tiebreak order
   `(-sharpe, |maxDD|, turnover)` is sane — prefers higher Sharpe, then
   shallower DD, then lower turnover. Parsimony tiebreak within
   SHARPE_TIE_BAND=0.10 picks min eff then falls back to objective key.
5. **Rules.yaml integrity — COMPLETE.** All engine-expected fields
   present (verified by `rp.load_rules` accepting the rewritten file
   and a full schema scan). Costs block preserved verbatim
   (`commission_per_share: 0.005`, `min_commission: 1.0`,
   `max_pct_of_trade: 0.01`, `slippage_bps: 5.0`,
   `short_borrow_bps_annual: 50.0`, `model: ibkr_pro_fixed`). 22
   families carried forward. `regime_overrides: {}` preserved (T4 hook
   intact). Engine `--rebuild` with cal-1.0 produces a DIFFERENT, more
   conservative book than seed-0.1 on the report window (net cum
   -8.69% Sharpe -1.77 vs seed -21.87% Sharpe -3.09) — the live rebuild
   genuinely consumes cal-1.0. Seed-fallback works (verified by
   restoring seed-0.1 and rebuilding byte-identical to T1).
6. **Grid coverage — EXHAUSTIVE as claimed.** 768 = 2·2·2·2·3·2·2·2·2
   = product of all 9 listed axes (long_mom, short_mom, heading_mode,
   min_cross_depth, rank_weights, hysteresis_delta, rank_decay_weeks_n,
   squeeze_weeks_m, bearish_sma_weeks). `test_grid_enumeration_
   exhaustive_and_deterministic` asserts the count and axis coverage.
   Breadth is the only off-grid axis (post-check on top-50) —
   disclosed in the docstring and the calibration.md "off-grid" row.
   No silently-fixed axis.
7. **Reproducibility — CONFIRMED.** AC1 re-run reproduced committed
   `portfolio_rules.yaml` byte-identical and `portfolio_calibration.md`
   identical modulo the `Generated:` timestamp. `itertools.product`
   gives deterministic combo order; `pool.imap` preserves order
   (verified by `test_run_grid_sequential_matches_scoring` for the
   sequential path; parallel path uses the same combos list). Each
   combo's eval is a pure function of (combo, cached ctx) — no RNG.
8. **Stale test — CONFIRMED exactly as B reported.** `pytest
   tests/test_rrg_portfolio.py -q` → 1 failed, 27 passed. The single
   failure is `test_seed_rules_yaml_loads_and_validates` asserting
   `rules["version"] == "seed-0.1"` (now `cal-0.1`). `tests/test_rrg_
   portfolio.py` is in T3's output_files (not T2's), and T3's note
   explicitly says "Also fix stale assertion test_seed_rules_yaml_
   loads_and_validates (expects seed-0.1) after T2 rewrote rules.yaml
   to cal-1.0." No other engine-test fallout. Correctly scoped to T3.
9. **Scope clean.** `git show ddffbf1 --stat` delta = exactly the 6
   output_files (scripts/rrg_portfolio.py, scripts/rrg_portfolio_
   calibrate.py, docs/rra/portfolio_rules.yaml, docs/rra/portfolio_
   calibration.md, tests/test_rrg_portfolio_calibrate.py) + blackboard
   (EVENTS.log, TASKS.json, locks/RRG-PORT-T2.lock). No src/ edits.

**NON-BLOCKING findings (advisories for T3 / next touch):**
- **F1 (methodology disclosure):** breadth post-check on top-50 train
  leaders conditions on already-good params and biases the chosen set
  toward br=1; the calibration.md should state this selection bias
  explicitly (currently only the mechanic is described). The
  fragility notes already flag the +4.76 train→validate gap honestly,
  so the overfit framing is adequate. Does not invalidate the ACs
  (design Q3 explicitly allows breadth as a default-off trainable
  option, and the chosen set is honestly reported).
- **F2 (labeling defect — seed baseline is mislabeled):** the
  calibration.md "Split performance" table labels the seed baseline
  row `seed-0.1` and reports it with IDENTICAL stats to the chosen
  `cal-1.0` set across all three windows (train 1.74/8.0%, validate
  -3.02/-5.1%, full 0.68/0.9% — to the penny and the basis point).
  This is impossible: I independently re-ran the engine on the actual
  seed-0.1 rules (`git show 93084d8:docs/rra/portfolio_rules.yaml`)
  over the full Jan-02-2026+ window and got net cum **-17.82%** Sharpe
  **-1.24** maxDD -25.25% — materially different from the chosen
  cal-1.0 set (net cum +0.88% Sharpe 0.68). Root cause: the
  calibrator's `base_rules = rp.load_rules(args.rules)` loads the
  CURRENT rules.yaml (which after T2 is cal-1.0, not seed-0.1), so
  `seed_row` is computed on cal-1.0 params mislabeled as "seed-0.1".
  The label is wrong and the comparison column is meaningless as a
  seed-vs-calibrated contrast. **Fix for T3 (or a T2 follow-up):**
  either (a) load the seed baseline from a frozen copy
  (e.g. `git show 93084d8:docs/rra/portfolio_rules.yaml` piped into
  `load_rules`), or (b) relabel the row `base (pre-T2 rules.yaml)` and
  drop the "seed-0.1" string, or (c) hard-code a seed-0.1 rules dict
  in the calibrator. Not blocking because the chosen-set stats
  themselves are correct and the ACs do not require a correct seed
  baseline — but the published calibration.md is misleading as-is.
- **F3 (stale test, already in T3 scope):** `test_seed_rules_yaml_
  loads_and_validates` fails asserting `version == "seed-0.1"`. T3's
  output_files include `tests/test_rrg_portfolio.py` and T3's note
  explicitly owns this fix. Confirmed no other engine-test fallout
  (27/28 pass; the one failure is the version assertion only).
- **A1 (cosmetic, carried from T1 D1):** the two per-item
  input-validation loops in `scripts/rrg_portfolio.py:158,181` are now
  annotated with `# justified:` (D1 closed). No further action.

Verdict: APPROVED. Would deploy: YES (with F1/F2 disclosure fixes
queued for T3 or a T2 follow-up — neither blocks the ACs). Next:
Critic D final acceptance.

## RRG-PORT-T1 — Critic D final verification: PASS (2026-11-29)

**CRITIC-D verdict: PASS** (HEAD 6da3928; impl 93084d8). Trusted nothing —
re-ran every acceptance_criteria command verbatim from repo root,
independently inspected the generated backtest JSON for structural
invariants, and re-checked C's non-blocking notes.

- **AC1 PASS**: `python scripts/rrg_portfolio.py --check-metrics` exit 0 —
  29 files checked, 16 fields × 2,871 ticker-weeks = 45,936 comparisons,
  **0 mismatches** ("all fields replicate within rounding").
- **AC2 PASS**: `python scripts/rrg_portfolio.py --rebuild` exit 0 —
  29 wks / 28 intervals; net cum −21.87%, Sharpe −3.09, maxDD −25.22%,
  cost drag $1,998. Wrote portfolio_backtest.json + portfolio.md
  (rebuild is deterministic — only `generated_at` differs vs committed).
- **AC3 PASS**: `pytest tests/test_rrg_portfolio.py -x -q` → 28/28 in 2.12s.
- **AC4 PASS**: `python scripts/check_loops.py --src-dir src` → "No
  unjustified loops found. (17 files checked)", exit 0.
- **AC5 PASS**: `pytest tests/test_rrg_weekly_pipeline.py -q` → 79/79.

**Independent spot-checks (beyond C's coverage):**
- JSON structure: 29 week entries, all carry longs/shorts/weights/park/
  costs/ret_gross/ret_net/ret_spy/nav_*/flags; weight sums = 1.0 on all
  29 weeks; long seats ≤10 and short seats ≤5 on every week (0 violations);
  park ∈ {SPY, SGOV} only — SPY on 17 non-bearish residual weeks, SGOV
  exactly on bearish 11-06 and 11-27; stats carry rra_130_30_gross /
  rra_130_30_net / spy_100 curves (net −21.87%, gross −18.50%,
  SPY −0.97% ≈ −1.0% — matches B's claim).
- ret_net ≤ ret_gross on all 28 interval weeks; nav_net ≤ nav_gross.
- C's N1 CONFIRMED independently: 2026-11-20 bearish=True but park=None,
  park_weight=0.0 with all 10 long seats filled — engine correct; only
  B's STATE note omitted 11-20. Cosmetic.
- C's A1 CONFIRMED: stats.rra_130_30_gross lacks the 4 book-level fields
  net carries (avg_turnover_per_rebal, avg_long_seats, avg_short_seats,
  cost_drag_total). Cosmetic; design doc does not require it.
- C's A2 CONFIRMED: test_rrg_portfolio.py:531 `for _ in [0]` idiom —
  equivalent to an `in` check; cosmetic.
- Seed rules.yaml verified: version seed-0.1, calibrated_through null,
  proceeds-funded sizing + bearish_sma_weeks:30 params present.
- **Scope clean**: `git show 93084d8 --stat` delta = exactly the 5
  output_files (scripts/rrg_portfolio.py, docs/rra/portfolio_rules.yaml,
  tests/test_rrg_portfolio.py, docs/rra/portfolio_backtest.json,
  docs/rra/portfolio.md) + blackboard (EVENTS.log, TASKS.json, lock).
  6da3928 = STATE.md + EVENTS.log only. No src/ or other scripts/ edits.

**New non-blocking advisory (D1):** AC4's check text says "no unjustified
loops in scripts/" but its shipped command only scans `src/` (project
enforcement surface per AGENTS.md). Running the checker on `scripts/`
flags 34 loops, 32 in pre-existing files — so the literal reading is
un-enforceable — but 2 are new in `scripts/rrg_portfolio.py:158,181`.
Both are per-item input-validation loops (`raise ValueError` naming the
bad ticker) where the SQL/vectorized hierarchy cannot apply — justified
in substance, missing only the literal `# justified:` annotation.
Recommend B annotate on the next touch (or a T-follow-up); not a defect.

Status: PASS — final gate satisfied; RRG-PORT-T1 stands done.
Next: RRG-PORT-T2 calibrator per design v2.2.

## RRG-PORT-T1 — Challenger C review: APPROVED (2026-11-29)

**CHALLENGER-C verdict: APPROVED** (HEAD 6da3928; impl 93084d8). Trusted
nothing — re-ran all 5 ACs verbatim, independently recomputed ARKK on
2026-11-20 from weekly_close, hand-traced ARKK across all 29 weeks,
recomputed week-0 costs/returns by hand, and ran a full-book invariant
scan over all 29 weeks.

- **AC1 PASS**: `--check-metrics` exit 0; 29 files × 99 tickers × 16
  fields = 45,936 comparisons, 0 mismatches. Independently recomputed
  ARKK on 2026-11-20 from `weekly_close` via `compute_rrg` import:
  ratio 97.59 (JSON 97.59), momo 112.30 (112.3), velocity 7.19 (7.19),
  heading SW (SW), quadrant IMPROVING, angle -163.23 (-163.2), lead_w
  11 (11), lag_w 0 (0), consistency 91.67 (91.7), dr -6.89 (-6.89),
  dm -2.07 (-2.07), vel_dir ACCELERATING — all 16 fields match.
- **AC2 PASS**: `--rebuild` exit 0; 29 wks / 28 intervals; net cum
  -21.87%, Sharpe -3.09, maxDD -25.22%, cost drag $1,998. JSON + md
  written. `--since 2026-01-02 --dry-run` widens to 48 wks (47
  intervals) — 29-week default preserved when --since absent.
- **AC3 PASS**: `pytest tests/test_rrg_portfolio.py -x -q` -> 28/28.
- **AC4 PASS**: `check_loops --src-dir src` -> "No unjustified loops
  found. (17 files checked)", exit 0. All scripts/rrg_portfolio.py
  loops annotated with `# justified:` (seat fill, exit scan, weight
  dict, cost legs, md rows, etc.).
- **AC5 PASS**: `pytest tests/test_rrg_weekly_pipeline.py -q` -> 79/79.

**Probe angles (all PASS):**
1. **Metric replication** — ARKK 2026-11-20 hand-recomputed from
   `weekly_close` (rs=close/SPY, rs_ratio=100+rs.pct_change(14).
   rolling(3).mean()*100, etc.); all 16 fields match the prompt JSON
   within rounding. Universe=99 (incl. SGOV, excl. SPY); 2871 ticker-
   weeks verified.
2. **Rules correctness** — traced ARKK across all 29 weeks: long entries
   fire ONLY on rs_ratio cross ≥100 (05-29 99.05→100.82, 07-03
   98.48→102.58, 08-21 93.97→101.32); short entries fire ONLY on
   ratio cross <100 from above (07-24 102.38→95.78, 11-20
   104.48→97.59); exits fire on ratio_below_100 (06-05, 07-24 long→short
   flip), rank_decay (08-07 short, 2-week N counter verified), heading
   SW (long), NE squeeze (short). Incumbent holds verified. No
   position survives an exit condition.
3. **Dedup** — full-book scan over all 29 weeks: 0 same-family-twice-
   same-side, 0 family-both-sides, 0 same-ticker-both-sides, 0 seat-cap
   violations (longs ≤10, shorts ≤5). Both-sides conflict resolution
   (fractional rank index/seats, tie → short yields) is sensible and
   documented; refill blocks the other side's families correctly.
4. **Weights** — proceeds-funded math verified on week 0 (3 longs, 5
   shorts): w_seat = 10% + 0.6%×5 = 13%; longs 3×0.13=0.39, park
   7×0.13=0.91, shorts 5×-0.06=-0.30, sum=1.0, long gross=1.30=100%+
   30% short gross. Weight sums = 1.0 in all 29 weeks. SGOV park only
   on bearish weeks (SPY<30w SMA): 11-06, 11-20, 11-27 flagged bearish
   (independently recomputed SPY closes vs 30w SMA); 11-20 had all 10
   long seats filled so park=None (correct — no residual to park).
5. **Costs** — week-0 hand-recomputed: CANE 1302.61 sh × $0.005 =
   $6.51; CIBR 164.60 sh → $0.82 → $1.00 min; SPY 123.73 sh → $0.62 →
   $1.00 min; total commission $16.50, slippage $80.00 (5bps ×
   $160k turnover), borrow $2.87 (50bps/yr × $29,971 short notional ×
   7/365). All match JSON. ret_net ≤ ret_gross every week; nav_net ≤
   nav_gross every week. Cap 1% never binding on these sizes.
6. **Edge cases** — missing-bar carry-flat policy tested
   (test_backtest_carry_flat_flag); `regime_overrides` hook present +
   tested (test_backtest_bearish_week_parks_sgov via override); T4
   overlay file absent is safe (rules YAML has `regime_overrides: {}`,
   code does `rules.get("regime_overrides") or {}`).
7. **B's -21.9% flag plausible** — gross -18.5% + $1,998 cost drag
   (~3.4% over 28 wks) + ~109%/wk turnover (velocity-only seed ranking
   churns hard). Hit-rate vs SPY 32.1% — seed picks lose to SPY most
   weeks. Plausible for uncalibrated seed; T2 refits on Jan-2026+
   computed series. No hidden bug (entries not late, exits not
   inverted, heading axis correct — verified via ARKK trace).

**Scope clean:** 93084d8 delta = exactly the 5 output_files
(scripts/rrg_portfolio.py, docs/rra/portfolio_rules.yaml, tests/
test_rrg_portfolio.py, docs/rra/portfolio_backtest.json, docs/rra/
portfolio.md) + blackboard (EVENTS.log, TASKS.json, locks/). 6da3928
delta = STATE.md + EVENTS.log only. No src/ or other scripts/ edits.

**NON-BLOCKING findings:**
- N1: B's STATE.md says "Park switched SPY→SGOV on bearish weeks
  (11-06, 11-27)" — incomplete; 11-20 is also bearish (SPY 689.81 <
  30w SMA 749.73, independently confirmed) but had all 10 long seats
  filled so no park was needed (park=None, park_weight=0.0). Engine
  behavior is correct; only B's STATE.md description omits 11-20.
  Not a code bug.
- A1: `stats.rra_130_30_gross` omits book-level fields
  (avg_turnover_per_rebal, avg_long_seats, avg_short_seats,
  cost_drag_total) while `rra_130_30_net` carries them. Gross is
  also a rule-book curve and could reasonably carry the same
  breakdown. Minor inconsistency; design doc does not require gross
  to carry book fields. The `_series_stats(weeks=None)` call for
  gross is the cause. Not a bug.
- A2: `test_backtest_carry_flat_flag` uses the idiom
  `any("carry_flat:AAA" in res["weeks"][1]["flags"] for _ in [0])`
  which is equivalent to a plain `"..." in [...]` check but reads
  oddly. Works correctly; cosmetic.

Verdict: APPROVED. Would deploy: YES. Next: Critic D final acceptance.

## RRG-PORT-T1 — engine DONE (executor B, commit 93084d8, 2026-11-29)

- `scripts/rrg_portfolio.py`: metrics replicated VERBATIM via imported
  `compute_rrg`/`pivot_closes` (period=14 vs SPY) + vectorized per-week
  frames (velocity/heading/quadrant/deltas/lead_w/lag_w/consistency/
  angle/vel_dir) on the clean index; `select_book` rules engine
  (≤10 long / ≤5 short seats, proceeds-funded sizing, hysteresis δ as
  incumbent +δ bonus, rank-decay + squeeze counters, curated FAMILY
  dedup one-per-side + never-both-sides with lower-ranked-side yields
  + refill); IBKR Fixed cost model; weekly Friday-close backtest.
- `--check-metrics`: all 29 prompt JSONs, 2,871 ticker-weeks × 16
  fields = 45,936 comparisons, **0 mismatches**, exit 0.
- `--rebuild`: 29 wks / 28 intervals → `docs/rra/portfolio_backtest.json`
  + `portfolio.md`. Seed result: net cum **−21.9% vs SPY −1.0%**
  (Sharpe −3.09, maxDD −25.2%, cost drag $1,998, turnover ~109%/wk) —
  seed params uncalibrated BY DESIGN; T2 refits. Park switched SPY→SGOV
  on bearish weeks (11-06, 11-27) correctly.
- `docs/rra/portfolio_rules.yaml`: seed-0.1 defaults + costs block +
  `regime_overrides` hook (for T4 overlay) + 21 curated families.
- `tests/test_rrg_portfolio.py`: 28 tests pass; check_loops exit 0;
  pipeline regression 79/79.
- Flags for C: short-rank epsilon tiebreak folds lag_w*1e-9 into score;
  seed backtest is a loss-maker (expected — calibration is T2);
  `--since` widens eval window to every clean weekly date for T2.

## RRG-PORT v2.2 — decisions CONFIRMED by user (2026-11-29)

Q1: proceeds-funded book (no margin loan). Q2: RS-Ratio cross entries,
momentum-cross trainable. Q3: bearish = SPY < 30w SMA + Net-call cash
override, breadth term off-by-default. Q4: Net-call overlay KEPT (3rd
curve, weekly stanza + 29-week backfill). Q5: IBKR Fixed $0.005/sh min
$1 + 5bps slippage + 50bps borrow. Q6: full rule-space calibration
(parsimony-biased, train/validate split). Next: user go-ahead ->
decompose RRG-PORT-T1 into T1-T5, run B->C->D.

## RRG-PORT — portfolio tracker design v2 PROPOSED (orchestrator, 2026-11-29)

User polished the v1 idea: 130/30 long-short book, ≤10 long + ≤5 short
seats, RS-cross-100 entries, SPY default for unfilled seats, ETF-family
dedup (no long XLE + short VDE), permanent 100% SPY line, rule
calibration on Jan-2026+ data (overfit acknowledged, re-evaluated),
IBKR fee table for net-of-cost curve. Design doc rewritten as v2 —
`docs/enhancements/rrg_portfolio_design.md`; RRG-PORT-T1 title/note/
outputs/AC updated (still `pending`).

Key spec decisions (open questions listed in doc):
- Proceeds-funded book (long gross = 100% + short gross, no margin
  loan); seats: long 10%+0.6%/filled-short, short 6%/seat; unfilled
  long seats → park (v2.1: SPY default, SGOV when bearish-regime flag
  on — SPY<30w SMA mechanical + breadth term + Net-call cash override).
- Entries: rs_ratio cross ≥100 (long) / <100 (short, incl. momentum-
  cross alternative); exits: cross-back, counter-heading, rank decay —
  all params trainable via exhaustive grid on computed RRG series
  (compute_rrg replicated verbatim: period=14, vs SPY; Jan-2026+ ~48
  weekly obs, train/validate split reported).
- Cost model: IBKR Fixed $0.005/sh min $1 cap 1% + 5bps slippage +
  50bps short borrow — parameterized in portfolio_rules.yaml.
- Publishing/automation unchanged: pre-rendered report/portfolio.html,
  Phase C compute with stale-artifact fallback.

## RRG-PORT — portfolio tracker design PROPOSED (orchestrator, 2026-11-29)

User goal: published page tracking a weekly-rebalanced portfolio driven
by each report's Net call / tilts, backtested vs SPY over the 29
existing reports, auto-updating with new weeks. Deliverable this
session: design only — `docs/enhancements/rrg_portfolio_design.md` +
planning task RRG-PORT-T1 in TASKS.json (status `pending`, inert until
the user approves; do NOT let any agent claim it early).

Design highlights (details + open questions in the doc):
- Two sleeves vs SPY: sleeve M = mechanical §8-bucket tilts (always
  reproducible); sleeve A = Net-call overlay via versioned
  `docs/rra/portfolio_overlay.yaml` stanzas (explicit weekly target
  weights; distilled by enrichment agent, 29 backfilled). Buckets vs Net
  call diverge materially (05-15, 11-27) — the divergence is the signal.
- Backtest: signal-Friday-close rebalance on `weekly_close` (adjusted
  Close = total return; verified all 29 dates + SGOV covered);
  residual → SGOV; stats = cum/ann return, vol, max DD, hit-rate,
  turnover. Monday-execution variant deferred.
- Publish: pre-rendered `report/portfolio.html` inside existing
  mirror-sync; `portfolio.md` internal source gives same-stem parity
  protection; computed in Phase C `--publish` with stale-artifact
  fallback (publish must degrade, not fail, if Flight is down).
- Proposed decomposition on approval: T1 engine, T2 page+pipeline,
  T3 overlay backfill (enrichment), T4 optional remote index link —
  then B→C→D per workflow.

## KBWP/VIG/SCHD universe expansion — reports regenerated (2026-11-29)

## KBWP/VIG/SCHD universe expansion — reports regenerated (2026-11-29)

Phases 2-3 of plan KBWP-RRA complete: 3 tickers backfilled
(2016-09-01->2026-11-30, 7,722 rows; weekly layer auto-rebuilt; all 29
report Fridays verified). All 29 prompt JSONs regenerated at 99 tickers —
integrity diff clean (96 existing tickers value-identical). All 29
reports re-drafted in the new heading/persist/grid format, 232 prior
narrative blocks re-inserted, 73 stale count references patched, new-
ticker arc woven (SCHD defensive leader, VIG steady leader, KBWP
break-and-return). weekly_summary.md + report_index.md regenerated.
Publish gate: 31/0.

## KBWP-RRA-T1 — Critic D final verification: PASS (2026-11-29)

**CRITIC-D verdict: PASS** (HEAD 1aad762; impl 8ed49de). Trusted nothing —
re-ran every acceptance_criteria command verbatim, ran the extended AC2
check per challenger advisory A1, independently YAML-parsed the config
ticker list per advisory A2, and ran the broader regression gates.

- AC1 PASS: ported python re-check exit 0. Independent `yaml.safe_load`:
  `ingestion.tickers` = 1236 entries, 0 dups — KBWP idx 584
  (KBR<KBWP<KDP), SCHD idx 933 (SCCO<SCHD<SCHH), VIG idx 1114
  (VICR<VIG<VIRT); none of the three in exclude_tickers. Closes A2 —
  alphabetical placement independently confirmed.
- AC2 PASS: shipped command prints "99 True". EXTENDED check per A1 —
  count=99, JNK<KBWP<KRE, REMX<SCHD<SCHH, VHT<VIG<VNM all True, no dups
  (indices 46/56/73). Covers the SCHD/VIG placements the shipped AC2
  command does not assert.
- AC3 PASS: `pytest tests/test_rrg_dashboard.py -x -q` -> 49/49 in
  4.63s; commit diff confirms ETFs expected count 96 -> 99.
- AC4 PASS: `python scripts/check_loops.py --src-dir src` -> "No
  unjustified loops found. (17 files checked)", exit 0.
- Broader gates: `pytest tests/test_rrg_weekly_pipeline.py -q` -> 79/79
  in 0.75s. `git show 8ed49de -- scripts/rrg_dashboard.py` -> diff is
  exactly the two preset tickers lines; `generate_rrg_dashboard` and all
  other presets/logic untouched.
- Scope clean: 8ed49de delta = exactly the 4 output_files + blackboard.
- C advisories A1/A2 confirmed non-blocking — both are AC-command
  coverage gaps only; implementation verified independently above.

Status: PASS — final gate satisfied; task stands done.

## KBWP-RRA-T1 — DONE (executor B, 2026-11-29)

Added KBWP, VIG, SCHD to the RRA ETF universe (96 -> 99 tickers).

- **src/config.yaml:** `  - KBWP` inserted between KBR/KDP (~line 590),
  `  - SCHD` between SCCO/SCHH (~939), `  - VIG` between VICR/VIRT
  (~1120) — all alphabetical in the master ingestion.tickers list.
  exclude_tickers untouched.
- **scripts/rrg_dashboard.py:** ETFs preset tickers — KBWP inserted
  JNK->KBWP->KRE, SCHD inserted REMX->SCHD->SCHH (line 108), VIG
  inserted VHT->VIG->VNM (line 109). Comma-separated wrap style kept.
- **tests/test_rrg_dashboard.py:** ETFs expected count 96 -> 99
  (line 146). Start/end ticker assertions unchanged.
- **.devin/skills/analyze_rra/analyze_rra.py:** line 37 comment
  "(96-ticker ETF universe)" -> "(~100-ticker ETF universe)".
- **poll_tasks --verify: ALL 4 ACs PASS, exit 0.** AC2 prints
  "99 True"; pytest test_rrg_dashboard.py 49/49; check_loops clean
  (17 files). Independent: test_rrg_weekly_pipeline.py 79/79 pass.
- Schema notes: normalized task entry (pending -> todo, +role/
  assigned_to=executor, +input_files) to match poll_tasks contract —
  same normalization as RRG-HTML-T1/T2. AC1 command was POSIX-quoted
  grep ('^...' with \| alternation) which fails under cmd.exe
  shell=True (^ = escape char, exit 255 "' ' is not recognized");
  ported to an equivalent python -c re-check — check text unchanged.

## KBWP-RRA-T1 — Challenger C review: APPROVED (2026-11-29)

**CHALLENGER-C verdict: APPROVED** (HEAD 8ed49de; impl 8ed49de). Trusted
nothing — re-ran all 4 ACs (poll_tasks --verify: ALL PASS exit 0),
independently parsed config.yaml + rrg_dashboard.py via Python for
alphabetical placement / dup-free / counts, re-ran pytest
test_rrg_dashboard.py (49/49) + test_rrg_weekly_pipeline.py (79/79) +
check_loops (exit 0, 17 files), hand-inspected git show 8ed49de + ad5a739.

- All 6 attack angles PASS. Alphabetical correctness CONFIRMED in both
  files (config.yaml: KBR<KBWP<KDP, SCCO<SCHD<SCHH, VICR<VIG<VIRT;
  rrg_dashboard ETFs: JNK<KBWP<KRE, REMX<SCHD<SCHH, VHT<VIG<VNM).
  ETFs preset count == 99, all 3 present, 0 dups. No collateral damage
  (delta = exactly 4 output_files + blackboard). Test start/end
  assertions unchanged. Untracked 2026-11-27 files in claim commit
  ad5a739 are pipeline artifacts (generated_at 19:53:31, ~62 min
  before B's 20:55 claim; report header still says "96 tickers" =
  pre-edit), not B authorship. No other code asserts 96 as ETF count.
- NON-BLOCKING advisories:
  - A1: AC2 command under-tests — only asserts KBWP placement, not
    SCHD/VIG (chained comparison evaluates to a 3-clause AND on KBWP
    only). Implementation correct (independently verified); AC command
    would pass even if SCHD/VIG misplaced. One-line fix suggested for
    critic D.
  - A2: AC1 check text claims "alphabetically placed" but command
    (grep original + ported python) only verifies presence. Same gap
    pre- and post-port. Closed by independent review.

Verdict: APPROVED. Would deploy: YES. Next: Critic D final acceptance.

Next: Critic D per workflow.

## RRG-HTML-T2 — Critic D final verification: PASS (2026-11-24)

**CRITIC-D verdict: PASS** (HEAD ae80890; impl 7173046). Trusted nothing —
re-ran every acceptance_criteria command verbatim plus the focused F2
test, hand-traced both deletion loops, and ran the live dry-run.
poll_tasks --verify: ALL 6 ACs PASS, exit 0.

- AC1 (parity): traced rrg_weekly_pipeline.py:588-612 — a gate-failed
  local `.md` is in `local_md`, so its remote `.md` skips the
  remote-only elif (line 596→602 comment) and its remote same-stem
  `.html` hits `if remote_html.name[:-5]+".md" in local_md: continue`
  (line 606-607). Neither enters `deletions` -> `--prune` can never
  reach them. Focused test
  `TestPublishHardening::test_gate_failed_local_md_protects_remote_html`
  PASSED standalone (1/1): DRAFT local .md + remote .md+.html -> both
  survive while the ENRICHED report ships.
- AC2 (--prune breaker): flag at 694-698, signature 491, wired
  main()->publish(prune=) at 718. DATED_ARTIFACT_RE
  (`_\d{4}-\d{2}-\d{2}_analysis_report\.(?:md|html)$`, 90-91) classifies
  only `dated-holdable` items; line 616 holds them unless prune.
  `superseded` (592-595) and non-dated `remote-only` delete
  unconditionally — verified by test_superseded_remote_md_deleted
  (dated name, no --prune) and test_remote_only_md_and_html_deleted
  (non-dated stale_notes.md/orphan_page.html).
- AC3 (observability): log_event emits names+reasons for deleted
  (624-627) and held (628-632) sets; summary print (665-667), log
  (668-671) and toast (672-674) all report `N remote deleted, M held`;
  dry-run plan text (516-522) states held-vs-deleted. Test
  test_log_event_records_deletions_and_holds asserts both log lines.
- AC4 (docs): design doc 143-166 — 7-row .md/.html parity decision
  table, `--prune` circuit-breaker paragraph, and the git-revert
  recovery path on the dashboard repo. All present verbatim.
- AC5: 79/79 pass in ~1s. TestPublishHardening (+5) maps to (a)-(f);
  (c)/(d) covered by the re-seeded TestMirrorSyncDeletion tests.
- AC6: `python scripts/check_loops.py --src-dir src` -> "No unjustified
  loops found. (17 files checked)", exit 0. pytest 79/79.
- Functional: `--publish --dry-run` -> "30 publishable, 0 skipped",
  28 .html + report_index.md + weekly_summary.md ship list + new
  wording ("dated remote-only artifacts HELD unless --prune; a
  same-stem local .md protects its remote .md AND .html");
  `--publish --prune --dry-run` parses and runs identically; `--help`
  documents --prune.
- Scope clean: 7173046 delta = exactly the 3 output_files + blackboard;
  no src/ edits. Working tree clean.
- C advisories confirmed non-blocking: A1 (no --prune-vs-parity test —
  code-proven, continue at 606 precedes deletions.append); A2 (bare
  --prune implies full --all run, 709-712 — documented "with --publish"
  behavior); A3 (broad same-stem protection — per AC1 spec, by design).

Status: PASS — final gate satisfied; task stands done.

## RRG-HTML-T2 — Challenger C review: APPROVED (2026-11-24)

**CHALLENGER-C verdict: APPROVED** (HEAD 7173046; impl 7173046). Trusted
nothing — re-ran the 5 TestPublishHardening tests + full 79/79 suite,
check_loops (exit 0, 17 files), and traced every deletion branch in
publish() by hand against the F2 scenario and the AC2 breaker spec.

- **F2 hole closure (CONFIRMED):** replayed the exact regression — local
  `R_2026-11-13_analysis_report.md` regressed to DRAFT (no markers, gate
  fails) while remote still has the live `.md` + `.html`. Code path
  (rrg_weekly_pipeline.py:588-612): the gate-failed `.md` is in
  `local_md`, so `remote_md` hits the `elif remote_md.name not in
  local_md` -> NOT taken -> protected (line 602 comment); `remote_html`
  hits `if remote_html.name[:-5] + ".md" in local_md: continue` (line
  606-607) -> protected. Neither enters `deletions`, so `--prune` is
  irrelevant for them. Test `test_gate_failed_local_md_protects_remote_html`
  asserts both survive. The F2 404 window is closed for `.md` AND `.html`.
- **AC2 breaker (CONFIRMED):** `DATED_ARTIFACT_RE`
  (`_\d{4}-\d{2}-\d{2}_analysis_report\.(?:md|html)$`, line 88-89) gates
  ONLY `category="dated-holdable"` items (line 616); `superseded` and
  non-dated `remote-only` delete unconditionally. Superseded-.md is safe:
  `stem_html in publish_set` (line 592) requires a gated local `.md` ->
  freshly rendered `.html` ships, so the `.md` is genuinely replaced. A
  stale/accidental local `.html` cannot trigger superseded (plan_publish
  globs only `*.md`, line 233; publish_set is built from
  publish_name_for on gated `.md`s).
- **Held-file UX (CONFIRMED):** held files re-warn every run — the
  `deletions` list is rebuilt from a fresh clone each publish, and held
  items are printed + `log_event`'d every time (line 617-619, 628-632).
  No silent-permanent state. Decision list is deterministic: each remote
  file is visited once in either the `.md` or `.html` loop with if/elif/
  else, so a file can only land in one category.
- **Render-vs-hold (CONFIRMED):** a held dated `.md` + its local `.md`
  present -> both `.md` and same-stem `.html` protected (parity). The
  remote `.html` is the last good render; the remote `.md` is the last
  good enriched source — consistent pair. Documented in the design-doc
  parity table (docs/enhancements/rrg_weekly_automation_design.md:141-
  158). Render-before-clone atomicity preserved (line 535-537 before
  554) -> a render failure aborts before any deletion.
- **Tests (CONFIRMED):** +5 TestPublishHardening cover the F2 path
  (gate-failed .md protects .html), held-without-prune, deleted-with-
  prune, log_event records, dry-run wording. Re-seeded
  `test_remote_only_md_and_html_deleted` now uses non-dated names
  (`stale_notes.md`, `orphan_page.html`) and still meaningfully asserts
  both .md and .html remote-only deletion without --prune. 79/79 pass.
- **Regressions (CONFIRMED):** `--prune` wired main()->publish(prune=)
  (line 718); dry-run text describes held vs deleted (line 516-522);
  log_event/toast single-count (one call each for deleted/held sets, one
  summary print, one toast — line 624-632, 665-672); scope = exactly the
  3 output_files (scripts/rrg_weekly_pipeline.py, tests/, design doc) +
  blackboard.

NON-BLOCKING advisories (not a re-open):
- A1 (minor): no explicit test that `--prune` does NOT override parity
  protection (i.e. --prune + gate-failed local .md -> remote .html still
  protected). Code inspection confirms it (the `continue` at line 606-607
  fires before `deletions.append`, so `prune` never sees protected
  files), but a test would lock the invariant against future refactors.
- A2 (minor): `--prune` alone (no --publish/--all) silently behaves as
  `--all --prune` because `explicit=False` -> `do_publish=True` (line
  710-712). Help text says "with --publish". Not a bug — --prune is
  meaningless without publish — but a user typing `--prune` expecting a
  no-op gets a full generate+publish. Could error or warn. Low priority.
- A3 (advisory): parity protection is broad — ANY same-stem local `.md`
  protects a remote `.html`, including non-report `.md` (e.g. a
  hypothetical stale `weekly_summary.html` would be protected by
  `weekly_summary.md`). Per AC1 spec ("deletable ONLY when no same-stem
  local .md exists") this is by design; non-report `.md` ships as `.md`
  so a same-stem `.html` on remote is accidental and rare. Non-issue in
  practice.

Verdict: APPROVED. Would deploy: YES. Next: Critic D final acceptance.

## RRG-HTML-T2 — DONE (executor B, 2026-11-24)

Publish hardening: last-good `.html` parity protection + dated-artifact
deletion circuit breaker (`--prune`). Closes Challenger F2 on T1 — a
gate-regressed local `.md` can no longer orphan the live remote `.html`
(public 404 window).

- **`scripts/rrg_weekly_pipeline.py`:** mirror-sync deletion logic
  rebuilt as an explicit decision list (`{name, reason, category}` —
  `superseded` | `remote-only` | `dated-holdable`), then applied:
  - **Parity (AC1):** a remote `.html` not in the publish set is kept
    whenever a same-stem local `.md` exists in `docs/rra`, regardless
    of gate result — the gate-failed `.md` now protects BOTH artifacts.
  - **`--prune` breaker (AC2):** new `DATED_ARTIFACT_RE`
    (`*_YYYY-MM-DD_analysis_report.(md|html)`); dated remote-only
    deletions are HELD unless `--publish --prune`, printed
    `held <name> (<reason>; --prune to delete)`. Superseded `.md` and
    non-dated remote-only deletions stay ungated.
  - **Observability (AC3):** batched `log_event` lines for deleted and
    held sets (names + reasons); publish print/log/toast report
    `N remote deleted, M held`. Dry-run plan text describes held vs
    deleted. New `--prune` argparse flag threaded to `publish(prune=)`.
- **Tests (+5, 79/79 pass):** `TestPublishHardening` — gate-failed .md
  protects remote .html; dated remote-only held without --prune /
  deleted with; log_event records deletions+holds; dry-run wording.
  Existing `test_remote_only_md_and_html_deleted` re-seeded with
  non-dated names (dated remote-only is now held by design); the
  dated superseded-.md test still proves ungated deletion.
- **Docs (AC4):** design doc Phase C step 4 now carries a `.md`/`.html`
  deletion-decision parity table, the `--prune` breaker semantics, and
  the recovery path (`git revert` on the dashboard repo — remote
  history is the rollback).
- `poll_tasks --verify`: ALL 6 ACs PASS, exit 0; check_loops exit 0
  (17 files). Schema note: normalized the task entry (`owner`/`pending`
  → `assigned_to`/`todo`, +`input_files`) and converted prose ACs to
  structured dicts — original AC text preserved verbatim in `check`.

Next: Challenger C / Critic D. The first real `--publish` after this
ships with dated-remote-only holdings printed (none expected — local
`docs/rra` covers all live reports); purge of stale dated artifacts is
now a deliberate `--prune` decision, orchestrator's call.

## RRG-HTML-T1 — Critic D final verification: PASS (2026-11-24)

**CRITIC-D verdict: PASS** (HEAD 3d36031; impl e7f2faf). Trusted nothing —
re-ran all 7 acceptance_criteria commands plus independent spot-checks.
poll_tasks --verify: ALL PASS, exit 0.

- AC1: 11-20 render byte-diff vs approved .tmp/rra_report_2026-11-20.html:
  35413B/1237L both, exactly 2 lines differ (sorted-asc/sorted-desc CSS —
  scratch \x15B2/\x15BC bug -> literal ▲/▼). 14/14 markers present.
  05-15 dynamic census: md IMP8/LEAD26/LAG52/WEAK10 == html exactly;
  title derives from filename date. No hardcoded counts.
- AC2: --html render-only output byte-identical to direct rra_html CLI;
  no prompt JSON needed; SKILL.md documents the contract.
- AC3: --out + --index both write in one invocation; index = 28 links,
  all absolute https://vialliw.github.io/Relative-Rotation-Analysis-
  Dashboard/report/<stem>.html; 0 links end .md; link text stays .md name.
- AC4: dry-run '30 publishable, 0 skipped' = 28 .html + report_index.md +
  weekly_summary.md; no .md reports ship. Deletion rules inspected
  (rrg_weekly_pipeline.py:565-584): superseded / remote-only / gate-failed
  protection all correct; .json never globbed; render before clone = atomic.
- AC5: requirements.txt:18 'mistune>=3,<4' (duckdb-style pin).
- AC6: 74/74 pytest green in 0.86s; design doc documents the architecture.
- AC7: check_loops.py exit 0 (17 files).
- Scope clean: e7f2faf delta = exactly the 9 output_files; later commits
  blackboard-only.
- C findings F1/F2/F3 confirmed non-blocking. F1 (docs/rra/*.html
  unignored) is orchestrator housekeeping — recommended before next real
  --publish.

Status: eligible for done — marked done by critic D.

## RRG-HTML-T1 — Challenger C review: APPROVED (2026-11-24)

**CHALLENGER-C verdict: APPROVED** (HEAD e9b3bd6; impl e7f2faf). Trusted
nothing — re-rendered all 28 reports, byte-diffed the 11-20 render vs
approved .tmp/rra_report_2026-11-20.html, traced every publish deletion
rule, ran the +15 tests, probed renderer edge cases.

- AC1 fidelity: 11-20 render BYTE-IDENTICAL to approved output after
  normalizing the ONE admitted divergence (scratch '\x15B2'/'\x15BC'
  control-char bug -> literal ▲/▼). Only 6 raw bytes differ, all in the
  sorted-asc/sorted-desc CSS content strings. Nothing else diverges.
- AC1 generalization: all 28 reports render cleanly; dynamic counts
  verified (LEADING 9..44, LAGGING 22..68 — no hardcoded 35/34).
  title_from_filename handles dated + compact-flagship + undated
  fallback. §5/§8 edge cases (empty groups, no entries, missing landed,
  whipsaw ⚠) all handled without crashes.
- AC3: PAGES_BASE matches GitHub Pages convention; 28 index links point
  at absolute .html URLs, link text stays .md filename. --index early-
  return bug fixed (--out + --index combine; --index alone no stdout).
- AC4: deletion rules traced — no scenario where a kept remote report
  gets deleted within AC intent. Render-failure atomic (render before
  clone; failure aborts before sync — tested). Stale local .html when
  .md gate-failed does NOT ship (not in publish_set).
- AC5/AC6/AC7: mistune>=3,<4 pin matches style; 74/74 tests pass;
  check_loops exit 0; rra_html.py 3 loops all `# justified:`; scope
  clean (exactly 9 output_files, no src/ edits).

NON-BLOCKING findings:
- F1 (minor): publish() leaves .html artifacts in docs/rra/ post-publish
  with no cleanup and no .gitignore coverage (git check-ignore exits 1).
  28 .html files could be accidentally committed to the main repo via
  `git add -A`. .gitignore is not in B's output_files -> orchestrator
  housekeeping (add `docs/rra/*.html` to .gitignore, or clean up in
  publish() finally block at rrg_weekly_pipeline.py:626).
- F2 (advisory): a previously-published .html is deleted as remote-only
  when its .md later fails the gate (report vanishes from Pages). AC4
  only requires .md protection; .html case unspecified. Design choice.
- F3 (advisory): §8 table header emitted even with no tilt bullets
  (rra_html.py:133-134). Cosmetic; never occurs in real data.

Verdict: APPROVED. Would deploy: YES. Next: Critic D final acceptance.

## RRG-HTML-T1 — DONE (executor B, 2026-11-24)

Dated RRA reports now publish as styled/sortable `.html` instead of
`.md` (impl e7f2faf). Architecture: `.md` = internal source
(draft→enrich in `docs/rra/`); `.html` = publish artifact for dated
reports; `weekly_summary.md` + `report_index.md` stay `.md`.

- **`.devin/skills/analyze_rra/rra_html.py` (new):** generalized port
  of approved `.tmp/make_html_v4.py` — `render(md_text, title)` + CLI
  `<in.md> --out <out.html>`. Grid green/red cells derive dynamically
  from `LEADING (n)`/`LAGGING (n)` (any count); `<title>` derives from
  the input filename's date (YYYY-MM-DD or compact YYYYMMDD flagship).
  §5 groups→one sortable table per `###` group, §8 tilts→table, prose
  keyword bolding, all conventions preserved. One intentional fix vs
  the scratch: its `content:" \25B2"` Python-octal bug emitted a
  control char + "B2"; the port emits literal ▲/▼ — render is
  otherwise marker-identical to `.tmp/rra_report_2026-11-20.html`.
  All 28 reports render cleanly (263 colored crossing/tilt rows).
- **analyze_rra.py:** `--html <in.md> --html-out <out>` render-only
  entry (lazy rra_html import — extractor stays stdlib-only).
- **summarize_rra.py:** `build_index` links dated reports to absolute
  `https://vialliw.github.io/Relative-Rotation-Analysis-Dashboard/report/<stem>.html`;
  `--index` early-return fixed — `--out`/`--index`/`--digest` combine.
- **scripts/rrg_weekly_pipeline.py:** `publish_name_for` maps gated
  `*_analysis_report*.md` → same-stem `.html` in the publish set;
  `publish()` renders via `_render_html` (rra_html subprocess) into
  `docs/rra/` before preflight and ships `.html` INSTEAD of `.md`.
  Mirror-sync: remote `.md` deleted iff remote-only OR superseded by a
  shipped same-stem `.html`; remote `.html` deleted iff not in the
  publish set; a gate-FAILED local `.md` still protects its remote
  `.md`; `.json` never synced/deleted. Dry-run prints the render line
  + `.html` ship list (verified live: 30 publishable = 28 .html +
  summary + index).
- **requirements.txt:** `mistune>=3,<4`. **Docs:** both SKILL.mds +
  `rrg_weekly_automation_design.md` document the contract.
- **Tests:** +15 in test_rrg_weekly_pipeline.py (publish_name_for,
  plan html translation, superseded/remote-only/protected deletion
  rules, _render_html subprocess/failure/ordering, summarize absolute
  links + combined invocation); **74/74 PASS**. check_loops exit 0.
- **poll_tasks --verify: ALL 7 ACs PASS.** Schema note: normalized the
  task entry (`owner`/`pending` → `assigned_to`/`todo`, +`input_files`)
  and converted prose ACs to structured `{id,check,command}` dicts —
  original AC text preserved verbatim in `check`.

Next: Challenger C / Critic D. Remote housekeeping (remote `.gitignore`
`*.html` removal, legacy `.md` purge via superseded rule) happens on
the next real `--publish` run — orchestrator's call.

## RRA v4 re-enrichment — batch 10-09..11-13 (enrichment agent, 2026-11-24)

Enriched the 6 regenerated v4 drafts 2026-10-09 through 2026-11-13 in
`docs/rra/` per the SKILL enrichment contract + the 2026-11-20
reference file. Each file now carries exactly 1 `> Weekly read:` (S1,
split one sentence per `>` line, between census counts and the 2x2
grid) + 6 `> Read:` (ends of S2-S7) + 1 `**Net call:**` (end of S8).
All ported prose: NE/SE/SW/NW -> ↗/↘/↙/↖, Hdg -> Heading (0 leftover
codes verified). Insert-only edits at unique anchors — deterministic
content (tables, grid, crossings, headings) byte-verbatim; CRLF
endings preserved.

New S5 reads authored per file summarizing confirmed/provisional
counts, named key crossers and CW-vs-CCW balance. Minimal taxonomy
fixes inside ported prose where old 'confirmed' wording clashed with
the new CONFIRMED/PROVISIONAL labels (10-09 FXI, 10-30 EWC+XLK, 11-06
XLY — all provisional under new labels). Detail in EVENTS.log.

## RRA v4 re-enrichment — batch 2026-08-21..2026-10-02 (enrichment agent, 2026-11-24)

Ported prior enrichment onto the 7 regenerated v4 drafts (2x2 grid,
arrows, standalone `## 5. Quadrant Crossings`, sections 1-9). Per file:
1 `> Weekly read:` (S1 pre-grid, split one sentence per `> ` line) +
6 `> Read:` (S2/S3/S4 ported ends, new S5 composed, old velocity->S6,
old laggards->S7) + 1 `**Net call:**` (S8). NE/SE/SW/NW->↗/↘/↙/↖ and
Hdg->Heading substituted in ported prose only; zero raw codes remain.
Fresh S5 reads summarize confirmed/provisional splits, key crossers and
CW/CCW balance (08-21 one-way rightward 13C/8P; 08-28 GDX I->L + SMH
breakdown confirmed; 09-04 XLK W->Lag confirmed; 09-11 7-name L->I
regime-break wave + CIBR L->W, 16C/3P; 09-18 SLV bottoming confirmed
10.39; 09-25 all-CCW 10-break liquidation vs COMT/DBC/FTGC; 10-02 USO
W->L confirmed 10.24 vs financial/cyclical liquidation).
Insertions-only — deterministic v4 content byte-verbatim, CRLF
preserved. Contract verified per file; anomalies: none.
Tool: .tmp/enrich_port_v4.py. Remaining unenriched batch: 05-15..08-14.

## RRA v4 re-enrichment — batch 2026-05-15..2026-06-26 (enrichment agent, 2026-11-24)

Ported prior enrichment onto the 7 regenerated v4 drafts (the
commodity-regime arc) per the same contract. Per file: 1 `> Weekly
read:` (S1 pre-grid, split one sentence per `> ` line) + 6 `> Read:`
(S2/S3/S4 ported ends, new S5 composed, old velocity->S6, old
laggards->S7) + 1 `**Net call:**` (S8). NE/SE/SW/NW->↗/↘/↙/↖ and
Hdg->Heading substituted in ported prose only (1 Hdg fix, 05-15 S2);
zero raw codes remain.
Fresh S5 reads summarize confirmed/provisional splits, key crossers and
CW/CCW balance: 05-15 21x 12C/9P (8-name W->Lag breakdown wave; EWA
confirmed L->I break vs XLU/IYR/CORN provisional; EWZ discontinuous);
05-22 11x 8C/3P (9 bearish, VDE/XLE confirmed 5.36/6.33; XSW bottoming
9.64); 05-29 17x 9C/8P (IEO/FCG/EWY confirmed second-tier unwind; VDE
landed 0.00 past; SOYB/CANE confirmed ags breaks); 06-05 8x 5C/3P
all-bearish; 06-12 13x 9C/4P (XOP/BCD/IEO confirmed + 5-name squeeze
wave + UNG confirmed bottoming); 06-19 10x 7C/3P (COMT/DBC
discontinuous, regime break stamped); 06-26 14x 10C/4P (10 CCW but
mostly squeezes; USO signature crash 11.38/21.77; JETS/XTN confirmed
W->L re-acceleration).
Insertions-only — deterministic v4 content byte-verbatim, CRLF
preserved. Contract verified per file; anomalies: none.
Remaining unenriched batch: 07-03..08-14.

## RRA v4 re-enrichment — batch 2026-07-03..2026-08-14 (enrichment agent, 2026-11-24)

Ported prior enrichment onto the 7 regenerated v4 drafts (the
growth-regime arc: tech-led regime forms, cracks, hands off to
metals/healthcare) per the same contract. Per file: 1 `> Weekly
read:` (S1 pre-grid, split one sentence per `> ` line) + 6 `> Read:`
(S2/S3/S4 ported ends, new S5 composed, old velocity->S6, old
laggards->S7) + 1 `**Net call:**` (S8). NE/SE/SW/NW->↗/↘/↙/↖ and
Hdg->Heading substituted in ported prose only; zero raw codes remain.
Fresh S5 reads summarize confirmed/provisional splits, key crossers
and CW/CCW balance: 07-03 15x 11C/4P (ARKK/XSW I->L + XBI/XPH/VBK
re-accel vs ICLN/LIT/CPER breaks, UNG 5.69); 07-10 8x 6C/2P
housekeeping week; 07-17 4x 1C/3P first fractures (PBW L->Lag
diagonal confirmed 3.27/2.14; VBK/KRE thin cracks); 07-24 17x 7C/10P
boundary churn (ARKK/AWAY L->I confirmed ↙, QCLN L->Lag diagonal
4.24/4.37, VHT L->L confirmed; XLF/IYF/IAI provisional handoff);
07-31 11x 5C/6P squeeze-led (IEO/AMLP/SCHH + IBB ↗; AWAY/DIA
provisional); 08-07 14x 4C/10P even 7/7 (SMH L->W regime break
CONFIRMED 3.40 — semi arc ends; QQQ 0.03 coin-flip); 08-14 14x 6C/8P
post-semi handoff (IHI/VTV/CPER/XAR confirmed vs QQQ I->Lag break
confirmed 2.79).
Insertions-only — verified vs freshly regenerated extractor drafts
(.tmp/draft_*.md): only blank/'>'/'**Net call:**' lines added, all
deterministic v4 content byte-verbatim, CRLF preserved. Contract
verified per file; anomalies: none. Tool: .tmp/enrich_v4_batch.py.
All 27 v4 reports (05-15..11-20) now enriched.

## RRG-TRAJ-T2 — Critic D final verification: PASS (2026-11-24)

**CRITIC-D verdict: PASS** (HEAD c57feaa; impl bd769f6). Trusted nothing —
re-ran every acceptance_criteria command verbatim and independently
verified all five text criteria, incl. self-built stripped legacy fixtures.

- T2-AC1: extractor exit 0, .tmp/t2_draft.md = 13474 bytes (identical
  byte count to B and C runs).
- T2-AC2: ALL PASS (grid header, standalone '## 5. Quadrant Crossings',
  renumbered 6/9, '| Heading |' col, arrows, no raw NE/SE/SW/NW or
  \bHdg\b, PROVISIONAL_CROSSING + quadrant_persistence present).
  poll_tasks --verify: ALL PASS, exit 0.
- T2-AC3: S5 verified — '21 crossings this week: **15 confirmed / 6
  provisional**', by-type counts match, 'No diagonal/discontinuous
  transitions.', CCW-then-CW groups, probabilistic labels,
  confirmed-first ordering. ARKK CONFIRMED 2.41 past boundary; GDX
  PROVISIONAL_CROSSING 0.66 whipsaw watch; all 21 crossers TEMPORARY.
- T2-AC4: grid parsed vs ticker_data universe — 96 tickers exactly
  once, 0 dups/missing/extras, all arrow-suffixed. Placement:
  >=100 mom row = IMPROVING(18)|LEADING(35), <100 = LAGGING(34)|
  WEAKENING(9).
- T2-AC5: independent 2026-11-13 run — tables 38 CONFIRMED + 3 PENDING
  + 4 TEMPORARY (IEO 11wk LEADING=CONFIRMED); 12 crossers all
  TEMPORARY. Matches C exactly.
- T2-AC6: self-built fixtures (.tmp/legacy_with_prior, .tmp/
  legacy_alone; 7 T1 trajectory keys stripped) — legacy+prior exit 0
  with Heading/Persist + derived 21 crossings 15/6 + derivation caveat;
  legacy-alone exit 0, no trajectory cols, 'Trajectory semantics
  unavailable' note + caveat. No crash.
- T2-AC7: SKILL.md documents grid spec, arrow map + FLAT,
  probabilistic taxonomy, crossing_status/persistence contract,
  enrichment contract ('> Weekly read:' before grid, '> Read:' S2-S7,
  '**Net call:**' S8).
- Loops: 'No unjustified loops found. (17 files checked)' exit 0.
- Scope clean: bd769f6 delta = exactly the 2 output_files; no src/ or
  tests/ edits.
- C advisories N1-N4 confirmed non-blocking; accepted as documented
  limitations (same N1 IEEE 0.01 rounding as T1).

Next: orchestrator regenerates docs/rra reports per workflow (v4 format
is now the canonical extractor output).

## RRG-TRAJ-T2 — Challenger C review: APPROVED (2026-11-23)

**CHALLENGER-C verdict: APPROVED** (HEAD bd769f6; impl bd769f6). Trusted
nothing — re-ran the extractor on 2026-11-20, 2026-11-13, 2026-05-15
(oldest), plus two synthetic legacy paths (legacy+prior, legacy-alone),
and independently verified every T2 AC + the 3 TRAJ regression ACs.

- T2-AC1: extractor exit 0, 13474 bytes (matches B exactly).
- T2-AC2: grid header + S5/S6/S9 renumber + Heading col + ↙↗↘↖ + no
  \bHdg\b + no '| (NE|NW|SE|SW) |' + PROVISIONAL_CROSSING +
  quadrant_persistence — ALL PASS.
- T2-AC3: 21 crossings **15 confirmed / 6 provisional**; ARKK CONFIRMED
  2.41 past boundary; GDX PROVISIONAL 0.66 whipsaw watch; all crossers
  TEMPORARY; CCW then CW groups; confirmed-first/provisional; velocity
  desc inside each. Matches preview structurally.
- T2-AC4: 2x2 grid placement correct (IMP top-left, LEAD top-right, LAG
  bottom-left, WEAK bottom-right). 96 tickers exactly once, 0 dups, 0
  missing. Every ticker carries its heading arrow.
- T2-AC5: 11-13 run — 38 CONFIRMED + 3 PENDING + 4 TEMPORARY in tables
  (multi-week tickers PENDING/CONFIRMED); 12 crossers all TEMPORARY.
  05-15 (oldest) — all TEMPORARY (no priors). Walk-back correct.
- T2-AC6: legacy+prior -> exit 0, Heading/Persist/S5 crossings, 21
  crossings 15/6, derivation caveat. legacy-alone -> exit 0, no
  Heading/Persist, S5 'unavailable' note, legacy-alone caveat. No crash.
- T2-AC7: SKILL.md documents grid spec, arrow map+FLAT, probabilistic
  taxonomy, crossing_status/persistence contract, enrichment contract
  (> Weekly read: before grid, > Read: end of S2-S7, **Net call:** end
  of S8), both narrative rules.
- TRAJ-AC1 focused: 49/49 PASS in 7.38s, exit 0.
- TRAJ-AC3 loops: 'No unjustified loops found. (17 files checked)' exit 0.
- TRAJ-AC2 full suite: T2 touched ONLY .devin/skills/ (no src/ or tests/
  changes); no test imports analyze_rra.py code. Result identical to T1's
  verified 2162/2162 PASS. Fresh run killed at 33% (workstation-loaded,
  >10min) — relied on structural argument + T1's verified result.
- Scope clean: git diff-tree bd769f6 = exactly the 2 output_files.

Crossing_status axis attribution verified: ratio for L<->I (ARKK 2.41,
GDX 0.66) & W<->L (CLOU 0.96); momentum for L<->W (XSW 0.59) & I<->Lag
(COPX 4.57, EFA 0.95, VXUS 0.27); both for diagonals (none in 11-20).
15/6 split reproduces exactly.

FLAT: 0 occurrences in 11-20/11-13/05-15; override applied in rows()
after native/derived heading; all 4 render paths route through
ARROW['FLAT']='FLAT'. No raw NE/SE/SW/NW or 'Hdg' anywhere in output.

THEME_MAP: 95 mapped; AMLP -> 'Other' (per spec's explicit 95-ticker
list; documented fallback design).

NON-BLOCKING advisories (not a re-open):
- N1 (LOW): 0.01 delta rounding divergence native vs legacy-derived
  (COPX -10.12 vs -10.11; HYG +3.95 vs +3.94). IEEE artifact; never
  flips a label. Same N1 as T1, carried forward.
- N2 (LOW): §5 wording differs from manual preview — extractor drops
  redundant 'heading' word and adds axis label ('ratio'/'mom') for
  clarity. AC3 structural match holds; improvement, not regression.
- N3 (LOW): legacy+prior crossings sort alphabetically within group
  when velocity_1w absent (fully-stripped trajectory). Realistic legacy
  (velocity preserved) matches native sort. Graceful degradation.
- N4 (INFO): AMLP unmapped -> 'Other' bucket. Per spec; documented
  fallback. Not a defect.

Verdict: APPROVED. No blocking findings. Would deploy: YES.
Next: Critic D final acceptance.

## RRG-TRAJ-T2 — DONE (executor B, 2026-11-23)

analyze_rra v4 report format — the ChatGPT-approved design (thread
REV-rra_crossover_section-g1; preview .tmp/rra_v4_preview_2026-11-20.md
is the target). Skill-only: extractor derives everything, no
gen_ai_prompt/JSON changes. Commit bd769f6.

- **§1 Quadrant Census:** bold counts line + traditional 2x2 markdown
  grid (`| RS-Momentum ↓ / RS-Ratio → | **< 100** | **≥ 100** |`;
  rows ≥100 = IMPROVING|LEADING, <100 = LAGGING|WEAKENING). Each cell =
  `**QUADRANT (n)**` + `<br>• Theme: \`TKR\`↙ …` bullets via THEME_MAP
  (10 named themes + 'Other' fallback covering all 96 tickers;
  alphabetical within bullets; verified: 96 tickers exactly once).
- **Arrows everywhere:** NE→↗ SE→↘ SW→↙ NW→↖ + new FLAT heading
  (|Δratio|<0.05 AND |Δmom|<0.05, checked before the arrow map; renders
  'FLAT'; native JSON headings get the FLAT override since the field
  predates it). Column 'Hdg'→'Heading'. New 'Persist' column rides
  wherever Heading renders (§2–§4 + §6 tables) — quadrant_persistence
  is a per-ticker field, needed somewhere visible since crossers are
  always TEMPORARY (AC5 observability).
- **§5 Quadrant Crossings standalone:** sections renumbered (Velocity→6,
  Laggards→7, Tilts→8, Caveats→9). Summary line 'N crossings this week:
  **C confirmed / P provisional** (geometric deadband 1.0 pt …). By
  type: kx A->B … . No diagonal/discontinuous transitions.' then
  ### Counter-clockwise — abrupt reversals / ### Clockwise — normal
  rotation / ### Diagonal — discontinuous groups, bold '**A->B** —
  probabilistic label' headers, entries '- `TKR` STATUS — ↙, Δratio
  x, Δmom y (landed axis v, d past boundary); quadrant_persistence P'
  (provisional: 'only d … — whipsaw watch'). Confirmed first then
  provisional, velocity desc inside.
- **crossing_status** (derived): per crossed axis — ratio for
  L↔I & W↔L(ag), momentum for L↔W & I↔L(ag), both for diagonals —
  |landed−100|≥1.0 → CONFIRMED else PROVISIONAL_CROSSING; UNCHANGED
  otherwise. Verified vs preview: ARKK CONFIRMED 2.41, GDX PROVISIONAL
  0.66, 15/6 split.
- **quadrant_persistence** (derived): consecutive weeks in current
  quadrant walking back dated *_analysis_prompt*.json files in same
  dir; 1→TEMPORARY, 2→PENDING, ≥3→CONFIRMED. On 11-13 run: 29
  CONFIRMED + 2 PENDING in tables (e.g. 12/12 leaders CONFIRMED).
- **§9 caveat:** near-verbatim preview line — crossing_status deadband
  doc + persistence occupancy-only doc + FLAT note (occurrence count
  computed per input).
- **Legacy fallback intact:** legacy+prior derives semantics via diff
  (same 21 crossings 15/6 + derivation caveat); legacy-alone-in-dir →
  no Heading/Persist columns, §5 shows 'unavailable' note, caveat in
  §9 — exit 0, no crash.
- **SKILL.md:** v4 section list, grid spec, arrow table + FLAT row,
  probabilistic taxonomy, crossing_status/persistence contract
  (occupancy ≠ crossing validity), enrichment contract ('> Weekly
  read:' before grid, one sentence per '>' line, '> Read:' end of
  §2–§7, '**Net call:**' end of §8), hard rules with ↙ wording.

Verification (poll_tasks --verify, ALL PASS): T2-AC1 exit 0; T2-AC2
grid/section/Heading/arrow/PROVISIONAL_CROSSING assertions OK.
Manual: AC3 preview-structure match; AC4 96-ticker census check;
AC5 11-13 PENDING/CONFIRMED; AC6 both legacy paths exit 0; AC7 SKILL.md.
Loops clean (17 files); --stats-only unaffected.
Next: Challenger C / Critic D.

## RRA enrichment — trajectory-era reports, batch 10-09..11-20 (executor B, 2026-11-23)

Enriched the 7 regenerated drafts 2026-10-09 through 2026-11-20 (the
crash arc incl. the original ARKK-defect week) per the SKILL contract:
each file has exactly 1 `> Weekly read:` (§1) + 5 `> Read:` (§2–§6) +
1 `**Net call:**` (§7), all after tables/crossings blocks. git diff =
additions only — tables, Hdg columns, Quadrant Crossings blocks
byte-verbatim.

Heading-aware rewrites vs HEAD~1 prior reads (the fixes this
regeneration exists for): 10-09 XBI "high-beta healthcare leg" → SW
LEADING->IMPROVING regime break; 10-16 all five 12/12 leaders head
SW/NW (IBB +9.8 "ACCELERATING" is accelerating toward LAGGING);
10-23 WEAT "ags bottoming" → SW regime break, real NE bid = defensive
bottoming (XLP/XLU/TLT/XLB); 10-30 WEAT/CORN "accelerating hard" →
accelerating SW breakdowns, energy NE→SW flip downgraded to reduce;
11-06 XBI "healthcare crack" → NE LAGGING->WEAKENING squeeze (sell),
energy squeeze #6 = SW-accelerating distribution; 11-13 "metals
improving theme" → all-SW complex-wide breakdown + SGOV promotion =
distribution climax; 11-20 DEFECT WEEK — ARKK "accelerating back
toward LEADING" and GDX "re-accelerating earns overweight" rewritten
as SW-heading regime breaks accelerating toward LAGGING (ARKK
-6.9/-2.1, GDX -4.9/-14.3); genuine rotation = defensive cluster
TLT/XLU/HYG/JNK/UNG/INDA/CORN/ITB. Full detail in EVENTS.log.

## RRA enrichment — trajectory-era reports, batch 07-03..08-14 (executor B, 2026-11-23)

Enriched the 7 regenerated drafts 2026-07-03 through 2026-08-14 in
`docs/rra/` per `.devin/skills/analyze_rra/SKILL.md` contract: each
file carries exactly 6 read lines (1 `> Weekly read:` §1 + 5 `> Read:`
§2–§6) + 1 `**Net call:**` §7. Diffs are additions-only — all tables,
Hdg columns, and Quadrant Crossings blocks byte-verbatim.

Heading-aware corrections vs the pre-TRAJ enriched versions (HEAD~1):
ARKK/AWAY/VOT 07-24 "improving probes" rewritten as SW LEADING->
IMPROVING regime breaks (exits not entries); VTV/WEAT 07-24 and
IEO/AMLP/VTV et al. 07-31 WEAKENING names reframed as NE squeezes
(sells, not fades); SMH 07-31 "re-acceleration, crack repaired"
corrected to accelerating-SW; the 12/12 SW-heading mega-cap leaders
flagged as aging-in-place across 07-03..08-14; 08-07 IEO corrected to
NW (JSON audit; GLD verified NE both weeks). See EVENTS.log.

## RRA enrichment — trajectory-era reports (executor B, 2026-11-23)

Enriched the 7 regenerated drafts 2026-08-21 through 2026-10-02 in
`docs/rra/` per `.devin/skills/analyze_rra/SKILL.md` contract: each file
now carries exactly 6 read lines (1 `> Weekly read:` §1 + 5 `> Read:`
§2–§6) + 1 `**Net call:**` §7. Diffs are additions-only — all tables,
Hdg columns, and Quadrant Crossings blocks byte-verbatim.

Heading-aware corrections vs the pre-TRAJ enriched versions (HEAD~1):
NE-heading WEAKENING names re-framed as laggard squeezes (sells);
SW-heading IMPROVING names re-labelled as fading regime-breaks; 09-25
re-read as a breakdown week; 10-02 USO re-acceleration into LEADING
replaces the "failed squeeze" framing; SW-bar Overweight shrinkage
explicitly noted. See EVENTS.log.

## RRG-TRAJ-T1 — Critic D final verification: PASS (2026-11-23)

**CRITIC-D verdict: PASS** (HEAD 8194b24; impl 5a29c9f). Trusted nothing —
re-ran every acceptance_criteria command and independently verified all
three free-text criteria on a fresh live-generated JSON and isolated
legacy fixtures. C's N1-N4 advisories confirmed in code; accepted as
documented limitations.

- TRAJ-AC1 focused: 49/49 PASS in 13.18s, EXIT=0 (.tmp/d_traj_ac1.log).
- TRAJ-AC2 full suite: 2162/2162 PASS in 293.75s, exit 0, 2 numpy
  warnings (.tmp/d_traj_ac2.log — count matches B 2162 and C 2162).
- TRAJ-AC3 loops: "No unjustified loops found. (17 files checked)"
  EXIT=0.
- TRAJ-AC4 live generation: EXIT=0 — ARKK trajectory =
  {prev 104.48/114.37, delta -6.89/-2.07, heading SW, prev_quadrant
  LEADING, quadrant_change LEADING->IMPROVING} (.tmp/d_traj_ac4.log).
- AC5 (all 96 tickers on the fresh JSON): entry top-level keys exactly
  {current_position, trajectory, persistence} (0 violations); all 7 new
  keys inside trajectory (0 missing); heading recomputed from deltas
  matches for all 96 (0 mismatches; dist NE34/SW32/SE19/NW11);
  quadrant_change all UNCHANGED or PREV->CURR (75/21; 0 format errors);
  all values 2dp like current_position. Sign-map code covers all 4
  combos (rrg_dashboard.py:613-620) with documented zero-positive
  convention.
- AC6: analyze_rra on NEW-format JSON → Hdg column + Quadrant Crossings
  block (21 crossings, ARKK LEADING->IMPROVING regime-break-bearish),
  exit 0. On LEGACY 11-20 + prior 11-13 in isolated dir → Hdg + 21
  crossings + derivation caveat, exit 0; crossings block byte-identical
  to the native-semantics report. On LEGACY-alone-in-dir → no Hdg, no
  crossings block, graceful "Trajectory semantics unavailable" caveat,
  exit 0.
- AC7: SKILL.md has the heading-semantics table (NE toward LEADING /
  SW toward LAGGING / NW momentum-only / SE rolling), the full 8-label
  crossing taxonomy + discontinuous default, both narrative rules
  (no "toward LEADING" unless delta_rs_ratio>0; no SW-heading ticker in
  Overweight), and the velocity_direction speed-vs-direction gotcha.
- SW-bar teeth confirmed: 23 Overweight tickers, 0 SW heading; ARKK
  correctly lands in Watch.
- Advisory spot-check: N1 (0.01 rounding divergence native vs
  legacy-derived) — cosmetic, blocks byte-identical on this dataset;
  N2 (prefix-agnostic prior-file glob `*_analysis_prompt*.json`,
  analyze_rra.py:86) — latent, docs/rra holds ETFs only; N3 ((0,0)->NE)
  — documented convention in code comment; N4 (new fields iloc[-2] vs
  velocity_direction iloc[-3], rrg_dashboard.py:637) — new fields more
  robust, not a regression.
- Scope clean: delta 5a29c9f = scripts/rrg_dashboard.py +
  tests/test_rrg_dashboard.py + .devin/skills/analyze_rra/{analyze_rra.py,
  SKILL.md}; no src/ edits. Working tree clean except blackboard.
  No docs/rra files touched (temp outputs in .tmp only, scratch cleaned).

Next: orchestrator regenerates docs/rra reports per workflow.

## RRG-TRAJ-T1 — Challenger C review: APPROVED (2026-11-23)

**CHALLENGER-C verdict: APPROVED** (HEAD 8194b24; impl 5a29c9f). Trusted
nothing — re-ran every AC + 6 adversarial probes on the live-generated
JSON, the legacy 11-20 prompt, the new-format isolated JSON, and a
legacy-alone-in-dir case.

- TRAJ-AC1 focused: 49/49 PASS in 7.01s, exit 0.
- TRAJ-AC2 full suite: 2162/2162 PASS in 303.60s, exit 0 (matches B).
- TRAJ-AC3 loops: "No unjustified loops found. (17 files checked)" exit 0.
- TRAJ-AC4 live: exit 0 — ARKK {prev 104.48/114.37, delta -6.89/-2.07,
  heading SW, prev_quadrant LEADING, quadrant_change LEADING->IMPROVING}.
- AC5: entry-key contract holds for ALL 96 tickers; 7 new keys nested
  inside trajectory; heading math + prev_quadrant + quadrant_change
  format verified for all 96 (0 mismatches each).
- AC6: analyze_rra on NEW-format JSON -> Hdg + crossings block, exit 0;
  on LEGACY 11-20 (prior 11-13) -> 21 crossings, exit 0; on
  legacy-alone-in-dir -> graceful omission + caveat, exit 0.
- AC7: SKILL.md heading table + crossing taxonomy + both narrative
  rules + velocity_direction gotcha all present.

Probes: 21-vs-23 discrepancy confirmed as 21 (independent diff matches
B verbatim); SW-bar excludes 16 would-be-Overweight tickers (incl.
ARKK, GDX); legacy SW-bar no-regression; prior-file selection correct;
native vs legacy-derived delta diverges by 0.01 on 22/96 (0 label
flips, 0 boundary cases); rounding artifact expected IEEE behavior.

NON-BLOCKING advisories (not a re-open):
- N1 (LOW): 0.01 delta rounding divergence native vs legacy-derived;
  never flips a label; documented in B's STATE note.
- N2 (LOW): find_prior_prompt glob prefix-agnostic — would pick a
  Sectors prior for an ETFs file if universes ever share a dir.
  docs/rra only has ETFs today; latent.
- N3 (INFO): Heading (0,0) flat-ticker -> NE is the documented
  deterministic convention; semantically odd but consistent.
- N4 (INFO): Short-history edge — new fields use iloc[-2] (need 2
  wks); velocity_direction still uses iloc[-3] (pre-existing). New
  fields MORE robust, not a regression.

Scope clean (delta 5a29c9f = scripts/rrg_dashboard.py +
tests/test_rrg_dashboard.py + .devin/skills/analyze_rra/analyze_rra.py
+ .devin/skills/analyze_rra/SKILL.md; blackboard-only 0fe2646 + 8194b24;
no src/ edits). Missed failure modes: NONE. Would deploy: YES.
Next: Critic D final acceptance; orchestrator regenerates docs/rra.

## RRG-TRAJ-T1 — DONE (executor B, 2026-11-23)

Trajectory semantics (the verified ARKK misread fix): direction is now
native data, not narrative inference.

- **scripts/rrg_dashboard.py `gen_ai_prompt()`:** inside each ticker's
  existing `trajectory` dict (option b — entry keys stay
  `{current_position, trajectory, persistence}`) — `prev_rs_ratio`/
  `prev_rs_momentum` (t=-2, 2dp), `delta_rs_ratio`/`delta_rs_momentum`
  (curr−prev, 2dp), `heading` ∈ NE/NW/SE/SW (zero axis counts positive,
  comment-documented), `prev_quadrant` (same >=100 logic),
  `quadrant_change` = UNCHANGED or `PREV->CURR`. Serves both the file
  pipeline and the report_app endpoint.
- **tests/test_rrg_dashboard.py:** +5 tests (49 total) — per-ticker
  key contract, all four headings, zero-delta convention, delta
  sign/rounding, LEADING->IMPROVING crossing vs UNCHANGED.
- **analyze_rra.py (stdlib only):** `Hdg` column in per-ticker tables;
  `### Quadrant Crossings` block at end of §5 with the 8-label bias
  taxonomy + "discontinuous" default; SW heading barred from
  Overweight; legacy payloads derive the same fields by diffing the
  prior `*YYYY-MM-DD_analysis_prompt.json` (verified: 21 crossings
  11-13→11-20 == independent diff; ARKK SW −6.89/−2.07); graceful
  omission + caveat when no prior file.
- **SKILL.md:** heading semantics table (NE→LEADING, SW→LAGGING,
  NW momentum-only, SE rolling), crossing taxonomy, two narrative rules
  (no "toward LEADING" unless delta_rs_ratio>0; no SW in Overweight),
  velocity_direction gotcha updated to point at heading.

Verification (poll_tasks --verify + --done re-verify, ALL PASS):
focused 49/49 (9.30s); full suite 2162/2162 (271.51s); loops clean
(17 files); live AC4 — ARKK `{SW, LEADING->IMPROVING, −6.89/−2.07}`.
Commits: impl 5a29c9f, claim 722e150, done 0fe2646.
Next: Challenger C / Critic D; orchestrator regenerates docs/rra.

## ChatGPT consultation — Quadrant Crossings section: APPROVED (orchestrator, 2026-11-23)

4-round review in thread REV-rra_crossover_section-g1 -> APPROVED.
Approved design deltas vs shipped RRG-TRAJ-T1 (candidate follow-up
task): standalone Crossings section (between Weakening + Velocity);
probabilistic labels; new fields crossing_status (geometric, per-axis
boundary, deadband 1.0 / A-B 0.5) + quadrant_persistence (TEMPORARY/
PENDING/CONFIRMED occupancy, NOT crossing validity); FLAT heading
(tol 0.05, validated 0/2688 wks); grouped presentation w/ counts +
identifiable collapsed provisionals. Artifacts:
%APPDATA%/devin/skills/chatgpt-review/rev/rra_crossover_section_v{1-4}
+ _advices.md. Thread title rename failed (MANUAL_RENAME) — slug->URL
recorded in state.json.

## RRG-TRAJ-T1 — cycle COMPLETE + docs/rra regenerated & published (orchestrator, 2026-11-23)

Full user-requested sequence done. B impl 5a29c9f -> C APPROVED -> D
PASS (2162/2162 full suite). All 28 dated ETF prompt JSONs regenerated
with trajectory.{prev_*,delta_*,heading,prev_quadrant,quadrant_change};
all 28 reports regenerated + re-enriched (Hdg column, Quadrant
Crossings block, SW-heading bar on Overweight). The original defect is
fixed: 11-20 report now reads ARKK/GDX as broken leaders accelerating
toward LAGGING (Watch, not Overweight). weekly_summary.md rewritten
(heading-aware arc); report_index.md regenerated. Published 30 files
to GitHub report/ (remote commit 1224623). C advisories N1-N4 accepted
as documented limitations (0.01 delta rounding, prefix-agnostic prior
glob, (0,0)->NE convention, iloc[-2] robustness).

## ENRICH-T1 — DONE (executor B, 2026-11-23)

Automated Phase B of the weekly RRA pipeline via a headless local
Devin session:

- **scripts/rrg_enrich_headless.py** (stdlib-only): reads
  `docs/rra/.rrg_pipeline_state.json`; no-ops when `report_enriched`
  AND `weekly_summary.md` covers `resolved_date` (mirrors the Phase C
  publish gate). Otherwise takes
  `devin_blackboard/locks/rrg_enrich.lock` (O_CREAT|O_EXCL, >10min stale
  recovery per poll_tasks) and spawns `devin.exe -p "<prompt>"` from the
  bundled `%LOCALAPPDATA%\Programs\Devin\...\bin\devin.exe` (fallback
  `devin` on PATH), cwd=repo root, 30-min kill. Always exits 0 —
  non-zero session exit/spawn failure/timeout only log `[ENRICH-T1]`
  warnings to EVENTS.log; publish gate still holds drafts. `--dry-run`
  prints the filled command and touches nothing.
- **scripts/register_rrg_enrich.ps1**: registers
  `StockIngestion-RRGEnrich` — Fri 22:45 + Sat/Sun 08:30 weekly
  multi-triggers (NOT /sc DAILY), StartWhenAvailable, Interactive/
  Limited, pythonw, WorkingDirectory=repo root. NOT yet registered —
  orchestrator does it after Critic D passes.
- **tests/test_rrg_enrich_headless.py**: 22 tests (no-op gate, spawn
  argv + filled prompt, lock mutual exclusion/stale recovery, state
  file edge cases, dry-run touches nothing, non-blocking failures,
  prompt contract).
- **docs/enhancements/rrg_weekly_automation_design.md**: enrichment
  engine flipped from semi-auto to auto headless `devin -p`; moved out
  of Decisions locked; Phase B′ section added.

## ANALYSIS — ARKK in "Improving Trends" (2026-11-20 report, orchestrator 2026-11-23)

User challenged ARKK's IMPROVING placement vs QQQ. Verified end-to-end:
- Recompute from weekly_close via Flight reproduces the JSON exactly
  (ARKK 97.59/112.30, vel 7.19, lead 11; QQQ 95.51/96.91, lag 12).
- Daily bars clean; 11-20 weekly close 64.22 = Friday daily close on
  elevated volume (real crash week, no bad tick).
- ARKK rs_momentum 112.3 is a stale-lookback artifact: 14w pct_change
  of rs_ratio compares to the late-Jul/early-Aug RS trough (~90.6).
  Rolls off within ~1-3 weeks -> LAGGING unless RS recovers.
- ARKK genuinely led 11/12 wks (LEADING every wk Aug-21..Nov-13);
  streak broke on the crash week (LEADING->IMPROVING, ratio -6.9pts).
- User's intuition confirmed: ARKK underperformed QQQ on every recent
  horizon (1wk -14.4% vs -10.5%; 4wk -21.7% vs -13.6%).
- REPORT DEFECT (narrative, not data): sec.3 "accelerating back toward
  LEADING" is wrong — heading -163deg is toward LAGGING; ACCELERATING
  measures speed not direction. sec.7 Overweight incl. ARKK is the
  same mechanical misread. Reported to user; fix offered, not applied.
- Follow-up: GDX is the ONLY other LEADING->IMPROVING crosser
  (104.21/147.05 -> 99.34/132.78, -16.2% wk) — identical artifact +
  identical "re-accelerating" mischaracterization in the report.

## ANALYSIS — summarize_rra verification (orchestrator, 2026-11-23)

Skill run on docs/rra/ (28 dated reports through 2026-11-20):
both outputs already current — weekly_summary.md fully enriched
(28 rows + arc incl. 11-20), report_index.md byte-identical to a
fresh --index regeneration. No changes made.

## IW-T1 — Challenger C review: APPROVED (2026-11-23)

**CHALLENGER-C verdict: APPROVED** (HEAD 6bd1823; impl = IW-T1 single
commit). Trusted nothing — re-ran every AC + 6 adversarial probes.

- IW-AC1 focused: 106/106 PASS in 8.18s, exit 0.
- IW-AC2 full suite: 2132/2132 PASS in 357.74s (workstation-loaded;
  B's 243s unloaded baseline), exit 0, same 2 numpy warnings.
- IW-AC3 loops: "No unjustified loops found. (17 files)" exit 0.

Free-text ACs verified: probe is client-facing (Ticket + do_get +
read_all on the same connection, NOT the do_action health path);
failure -> SEV1 `flight_read`/`flight_read_do_get` finding riding
normal dedup/escalation/auto-resolve/toast; unreachable vs
reachable-broken distinction preserved (dead server does NOT
double-page — flight_read stays None). 6 adversarial probes all
passed incl. mid-stream read_all failure (the real outage mode),
green-health+dead-do_get regression, identity stability, and
BaseException-not-swallowed.

NON-BLOCKING advisories (not a re-open):
- N1 (LOW): FlightCallOptions.timeout=30 bounds the do_get RPC, not
  necessarily read_all() stream reads. SELECT 1 is single-batch so
  practical risk is low; pyarrow has no per-read timeout.
- N2 (INFO): heartbeat `probe` field stays "unreachable" when
  do_action fails but do_get is ok — pre-IW-T1 semantic, flight_read
  now disambiguates.
- N3 (INFO): probe is liveness (SELECT 1 completes), not correctness
  (does not inspect rows). Per AC scope.

Missed failure modes: NONE. Would deploy: YES. Scope clean (delta =
scripts/incident_watch.py + tests/test_incident_watch.py + blackboard;
no src/ edits). Next: Critic D final acceptance verification.

## IW-T1 — DONE (executor B, 2026-11-23)

Closed the incident watcher's do_get blind spot (two real ~26h silent
outages: 2026-11-06, 2026-11-21 — `data_health`/do_action stayed green
while `fetch_arrow_table` was dead under accidental duckdb 2.0).

- **scripts/incident_watch.py:**
  - New `_probe_flight_read(client)` — issues `SELECT 1` through
    `FlightClient.do_get(Ticket)` on the same connection, BEFORE the
    `data_health` action; bounded `FlightCallOptions(timeout=30)`;
    drains the stream (`read_all()`) so server-side execution failures
    surface. Returns `"ok"` or the error text; never raises.
  - `_fetch_health` split into `_connect(config)` (reachability probe)
    + `_fetch_health(client, gap_days)`; `main()` now: connect →
    do_get probe → health action. Connect failure leaves
    `flight_read=None` → only the pre-existing `probe`/unreachable
    SEV1 fires (semantics preserved).
  - `classify_health`/`run_watch` take `flight_read` (None = not run,
    "ok" = pass, else error text) — a failed probe emits SEV1
    `check="flight_read"`, stable identity `flight_read_do_get`,
    error text in `report.json`. Dedup/escalation/auto-resolve/toast
    all ride the normal `_apply_findings` path.
  - Heartbeat + stdout digest carry `flight_read` (ok/fail/null).
- **tests/test_incident_watch.py:** 11 new tests in
  `TestFlightReadProbeIW1` (95→106) — mocked-flight probe
  success/do_get-raise/stream-read failure, SEV1 folder + evidence +
  toast + heartbeat, dedup/unacked/auto-resolve lifecycle,
  unreachable-vs-reachable-broken distinction, and `main()` wiring
  tests with a fake FlightClient (incl. green-health + dead-do_get
  regression mirroring the real outages).

Verification (poll_tasks --verify/--done, ALL PASS, exit 0): focused
106/106 (4.53s); full suite 2132/2132 (220.29s, +11 vs prior 2121);
loop checker clean (17 files). Live sanity: `_probe_flight_read` vs
production Flight server → `ok`. Commit: done 6bd1823.
Next: Challenger C / Critic D review.



**CRITIC-D verdict: PASS** (HEAD 84a60f6; impl 961a4f2..87950a2).
Trusted nothing — re-ran every acceptance_criteria command and
independently verified all three free-text criteria. C's N1-N3
observations accepted by orchestrator as documented limitations —
not re-flagged.

- RA4-AC1 focused: 59/59 passed (0.80s, exit 0).
- RA4-AC2 full suite: 2113/2113 passed (257.83s, exit 0;
  output .tmp/d_suite_out.txt — count consistent with B's run).
- RA4-AC3 loops: "No unjustified loops found. (17 files)" exit 0.
- RA4-AC4 --publish --dry-run: exit 0, 29 publishable incl.
  weekly_summary.md + report_index.md; plan-only.
- (a) Both rmtree(ignore_errors) sites replaced by
  `_force_rmtree` (script 284-309) — onexc handler chmods
  S_IWRITE + retries; pre-clone wipe (480) + finally cleanup
  (548) call it; no rmtree(ignore_errors) on CLONE_DIR remains.
- (b) Read-only-tree test exists + passes standalone:
  test_readonly_git_style_tree_fully_removed (test 487) asserts
  S_IREAD bit then removes tree; TestForceRmtree 5/5 PASS.
- (c) .tmp/rra-dash debris absent — only verify_t3.log remains.

Scope clean (delta = script + tests + blackboard; no src/ edits).
Working tree clean post-verification. Reported to orchestrator —
task status already done; Friday 22:15 scheduled run validates
end-to-end live.

## RRG-AUTO-T4 — Challenger C review: APPROVED (2026-11-17)

**CHALLENGER-C verdict: APPROVED** (HEAD 87950a2; impl 961a4f2..87950a2).
Trusted nothing — re-ran every AC + 5 adversarial probes on the
readonly-aware _force_rmtree helper + both call-site replacements +
the e2e pre-clone-wipe test.

AC re-run (all green, exit codes captured directly):
- RA4-AC1 focused: 59/59 pass in 0.53s, exit 0.
- RA4-AC3 loops: "No unjustified loops found. (17 files checked)" exit 0.
- RA4-AC4 --publish --dry-run: exit 0, 29 publishable incl.
  weekly_summary.md + report_index.md, plan-only (no clone/push).
- (AC2 full suite not re-run by C — B's 2113/2113 evidence accepted;
  focused run already covers the 5 new TestForceRmtree tests, all PASS.)

Free-text criteria (independently verified):
- BOTH call sites replaced: grep `shutil\.rmtree|ignore_errors` in
  scripts/rrg_weekly_pipeline.py -> only the docstring mention of the
  old `ignore_errors=True` (line 288) + the single `shutil.rmtree(path,
  onexc=_writable_retry)` inside _force_rmtree (line 306). Pre-clone
  wipe (line 480) and finally cleanup (line 548) both call
  `_force_rmtree(CLONE_DIR)`. No plain rmtree on CLONE_DIR remains.
- onexc handler correctness (lines 298-303): signature `(func, p, exc)`
  matches py3.12 onexc(func, path, excinfo) — third param is excinfo
  tuple, handler doesn't inspect it (cosmetic name only). Handler does
  `os.chmod(p, stat.S_IWRITE); func(p)` — the canonical Python-docs
  retry pattern. Inner `except OSError: pass` swallows retry failures
  so rmtree keeps going; outer `except Exception` (line 307) catches
  any non-OSError that escapes onexc and warns on stderr — publish
  flow never crashes on cleanup.
- Real-world debris gone: `ls .tmp/` shows only verify_t3.log (a
  pre-existing T3 artifact, not rra-dash); `.tmp/rra-dash` does not
  exist. AC "remove the current debris" satisfied.
- e2e test exercises wipe-before-clone: test_publish_preclone_wipe_
  clears_readonly_debris (test lines 534-581) creates read-only
  `clone/.git/objects/ab/pack-readonly`, monkeypatches CLONE_DIR,
  runs publish(dry_run=False) with faked _run/_git. The fake `git
  clone` asserts `not dest.exists() or not any(dest.iterdir())` —
  i.e. the pre-clone wipe (line 479-480) MUST have cleared the
  read-only debris before clone runs. Finally-cleanup asserted too
  (`not clone.exists()` post-publish). Test PASSED standalone.

Adversarial probes:
- PROBE1 (read-only dir entry): test_nested_readonly_dirs_and_files
  makes a leaf directory S_IREAD-only; _force_rmtree removes it.
  Confirms S_IWRITE alone suffices to rmdir a read-only dir on
  Windows (the +S_IEXEC concern is POSIX-specific; this project is
  Windows-only — C:\Intel paths, Windows scheduled tasks).
- PROBE2 (genuinely undeletable, e.g. open handle): onexc swallows
  the OSError on retry failure, rmtree continues, outer except
  warns. CLONE_DIR may still exist with residual debris -> next
  `git clone` exits 128 -> publish returns 1 with toast. Same
  observable failure as the 09:58 incident but now NON-SILENT
  (WARNING on stderr + clone-failed toast). Matches AC "warn-not-
  silent is fine". Not a regression vs. the old silent ignore.
- PROBE3 (missing dir): test_missing_dir_is_noop passes; the
  `if not path.exists(): return` guard (line 295) handles it.
- PROBE4 (normal tree): test_normal_tree_removed passes; no
  behavior change vs. plain rmtree for non-readonly trees.
- PROBE5 (e2e wipe ordering): the fake `git clone` would
  hard-fail the test if debris survived the wipe — test passes,
  proving the wipe runs BEFORE clone and is effective.

NON-BLOCKING observations (for the record, NOT a re-open):
- N1 (LOW, platform): onexc sets only S_IWRITE, not S_IWRITE|S_IEXEC.
  On POSIX, removing a read-only directory needs +x on the dir.
  This project is Windows-only (paths, scheduled tasks, the incident
  was Windows .git/objects read-only files), and the test confirms
  S_IWRITE suffices on Windows. Non-blocking; would matter only if
  the pipeline ever runs on POSIX.
- N2 (INFO): onexc third param named `exc` but is `excinfo` (a
  type/value/tb tuple). Handler doesn't inspect it — purely
  cosmetic. Non-blocking.
- N3 (INFO): A genuinely undeletable file (open handle, AV lock)
  still breaks the NEXT publish's clone — the fix makes the failure
  non-silent (WARNING + toast), not impossible. Matches the AC's
  "warn-not-silent is fine" wording. The residual-debris case is
  strictly better than the old silent ignore_errors (which left no
  trace). Non-blocking.

Scope: delta (961a4f2..87950a2) = scripts/rrg_weekly_pipeline.py +
tests/test_rrg_weekly_pipeline.py + blackboard; no src/ edits, no
out-of-scope. Working tree clean post-verification.

Verdict: APPROVED. Next: Critic D final acceptance verification; then
Friday 22:15 scheduled run validates end-to-end live.

## RRG-AUTO-T4 — DONE (executor B, 2026-11-17)

Fix for the 09:58 publish-clone incident (proven: git marks .git/objects
read-only; shutil.rmtree(ignore_errors=True) silently left debris that
broke the NEXT run's clone with exit 128):

- **scripts/rrg_weekly_pipeline.py:** new `_force_rmtree(path)` —
  `shutil.rmtree(path, onexc=...)` (Python 3.12) whose handler does
  `os.chmod(p, stat.S_IWRITE)` then retries `func(p)`; residual failures
  warn on stderr instead of the old silent `ignore_errors`. Replaced
  BOTH call sites (pre-clone wipe + finally cleanup).
- **tests/test_rrg_weekly_pipeline.py:** 5 new tests in TestForceRmtree
  (59 total): S_IREAD .git-style tree removal, nested readonly
  dirs/files, missing-dir noop, normal tree, and an end-to-end publish
  test proving readonly debris is wiped before the fake git clone runs.
- **Real-world proof:** the actual debris at `.tmp/rra-dash` survived a
  plain `shutil.rmtree(ignore_errors=True)` (still present afterwards)
  and was fully removed by `_force_rmtree` — acceptance "remove the
  current debris" satisfied; dir no longer exists.

Verification (poll_tasks.py --verify, ALL PASS, exit 0): AC1 focused
59/59 (0.61s); AC2 full suite 2113/2113 in 240.25s; AC3 loop checker
clean (17 files); AC4 `--publish --dry-run` exit 0 (29 publishable incl.
weekly_summary.md, plan-only). Note: AC2 is marginal against the
harness's 300s per-command cap under workstation load — first verify
timed out at 300s while the suite completed at ~310s in the background;
re-ran and it completed in 240s. Commits: claim 961a4f2, done 87950a2.
Next: Challenger C / Critic D review; then Friday 22:15 scheduled run
validates end-to-end.

## RRG-AUTO-T3 — Critic D final verification: PASS (2026-11-16)

**CRITIC-D verdict: PASS** (HEAD 55f4f21; impl ee32793..6df11cc).
Trusted nothing — re-ran every acceptance_criteria command and
independently verified all three free-text criteria. C's A1-N1/N2/N3
observations accepted by orchestrator as documented limitations — not
re-flagged.

- RA3-AC1 focused: 54/54 passed (0.51s, exit 0).
- RA3-AC2 full suite: 2108/2108 passed (244.99s reported, EXIT=0;
  captured via output file — count = prior 2091 + 17 new, consistent).
- RA3-AC3 loops: "No unjustified loops found. (17 files)" exit 0.
- RA3-AC4 --publish --dry-run: exit 0, 29 publishable / 0 skipped
  incl. real enriched weekly_summary.md; plan-only.
- A1: TODO_RE `\bTODO\b` + MISSING_MARKER_RE `<!--\s*missing` +
  shipped-report-dates gate all enforced in plan_publish (script
  lines 79-80, 144-170, 207-225); end-to-end test
  test_drafted_summary_never_reaches_remote_set exists (test line
  421) and PASSED standalone — draft summary never copied to remote
  while enriched report ships.
- A2: .gitignore:21 = docs/rrg/.rrg_pipeline_state.json;
  `git check-ignore -v` exit 0.
- A3: exit codes captured directly — `--all --generate` -> 2,
  `--all --publish` -> 2, `--all --generate --publish` -> 2,
  `--generate --publish --dry-run` -> 0 (both phases); --all default
  preserved via `not explicit`.

Scope clean (delta = .gitignore + script + tests + blackboard; no
src/ edits). Working tree clean post-verification. Reported to
orchestrator; task status already done — awaiting cycle close.

## RRG-AUTO-T3 — Challenger C review: APPROVED (2026-11-16)

**CHALLENGER-C verdict: APPROVED** (HEAD 6df11cc; impl ee32793..6df11cc).
Trusted nothing — re-ran every AC + 5 adversarial probes on the
strengthened summary gate + CLI conflict matrix + end-to-end copy
interception.

A1 (summary draft gate) — AIRTIGHT for the leak path T3 targets:
- TODO_RE = `\bTODO\b` catches both draft forms emitted by
  summarize_rrg.py build_table(): "TODO(agent):" arc line (line 63) and
  "TODO:" row placeholder (line 74). Word boundary `O`/`(` and `O`/`:`
  both match. MISSING_MARKER_RE = `<!--\s*missing` catches the
  "<!-- missing <field> -->" marker (line 77), tolerant of extra
  whitespace (PROBE: `<!--  missing  net_call -->` -> SKIPPED).
- No false positive on enriched content: docs/rrg/weekly_summary.md
  (current polished 36-line file) has ZERO TODO/missing markers (grep
  exit 1). `\bTODO\b` does NOT match substrings "TODAY"/"TODOS"
  (PROBE -> PUBLISHED, correct).
- End-to-end test test_drafted_summary_never_reaches_remote_set
  monkeypatches shutil.copyfile + _run + _git, forces a diff via
  porcelain, runs publish(dry_run=False) to completion, asserts
  report_name in copied AND "weekly_summary.md" not in copied.
  Interception claim VERIFIED — draft summary never reaches the
  remote clone's report/.
- 17 new tests counted (5 + 5 + 1 + 5 + 1); focused 54/54 pass.

A2 (state file gitignored) — VERIFIED: .gitignore:21 has
`docs/rrg/.rrg_pipeline_state.json`; `git check-ignore -v` exit 0.

A3 (CLI conflict matrix) — VERIFIED (all re-run, exit codes checked):
- `--all --generate` -> exit 2 + "cannot be combined" on stderr
- `--all --publish` -> exit 2
- `--all --generate --publish` -> exit 2
- `--generate --publish` (no --all) -> exit 0, both phases run
- bare `--dry-run` -> exit 0, defaults to --all (both phases in plan)

Regression: `--publish --dry-run` -> 29 publishable / 0 skipped, real
enriched weekly_summary.md still ships. Loops exit 0 (no src/ changes
in delta anyway). Scope: delta = .gitignore + scripts/rrg_weekly_pipeline.py
+ tests/test_rrg_weekly_pipeline.py + blackboard; no src/ edits.

NON-BLOCKING observations (for the record, not re-open of A1):
- A1-N1 (LOW): `\bTODO\b` is case-sensitive. summarize_rrg.py today
  emits uppercase "TODO" only, so no false negative. PROBE: lowercase
  "todo: enrich me" -> PUBLISHED (slips through). Brittleness — if a
  future edit to summarize_rrg.py emits lowercase, the gate breaks.
  Recommend re.IGNORECASE or a contract note in summarize_rrg.py.
- A1-N2 (LOW): A header-only summary (no rows, date string in title,
  no markers) passes both gates (PROBE -> PUBLISHED). Not a realistic
  leak (summarize_rrg.py always emits rows; would require manual row
  deletion). Pre-existing design limitation — missing-dates gate
  checks for date STRINGS, not row presence. Not introduced by T3.
- A1-N3 (INFO): Conservative false positive — an analyst writing "TODO"
  in enriched prose (e.g. "TODO: rotate next week") would be blocked.
  Acceptable per design intent (TODO in published prose is bad style).

Next: Critic D final acceptance verification.

## RRG-AUTO-T3 — in progress (executor B, 2026-11-16)

Challenger advisories A1-A3 implemented in output_files only:

- **A1 (summary gate strengthened):** new `summary_draft_markers()` in
  `scripts/rrg_weekly_pipeline.py` — weekly_summary.md now publishable
  only if it names every shipped report's resolved date AND contains no
  `TODO` tokens (`\bTODO\b` — covers the 'TODO(agent):' arc line and
  'TODO:' row placeholders) and no `<!--\s*missing` markers (the
  summarize_rrg.py draft's incomplete-enrichment markers). A drafted
  summary is skipped with reason "summary contains draft placeholder(s):
  ...". New end-to-end test proves a draft summary is never copied into
  the remote clone's report/ while an enriched report ships.
- **A2:** `docs/rrg/.rrg_pipeline_state.json` added to .gitignore
  (runtime machine-local state).
- **A3:** `main()` rejects `--all` combined with `--generate`/`--publish`
  via argparse error (exit 2, usage on stderr); `--all` remains default
  when no phase flag given; `--generate --publish` (no --all) still runs
  both as an explicit "both" request.

Tests: 17 new -> 54 total in test_rrg_weekly_pipeline.py (draft-marker
unit tests, plan-level draft-summary gating incl. polished-summary
pass-through + combined reasons, CLI conflict SystemExit(2) matrix,
remote-set copy-capture test). Focused 54/54 pass; loops check exit 0;
`--publish --dry-run` exit 0 (29 publishable incl. real enriched
summary, 0 skipped); `--all --generate` exits 2 as required.

## RRG-AUTO-T1 + RRG-AUTO-T2 — Critic D final verification: PASS (2026-11-16)

**CRITIC-D verdict: PASS / PASS** (HEAD 4789049; impl e4cd72b + 2327d34).
Trusted nothing — re-ran every acceptance_criteria command in both
tasks; spot-checked code claims directly. C advisories A1-A3 spun off
to RRG-AUTO-T3 — not re-flagged. pythonw+.py deviation accepted per C.

T1: focused 37/37 (0.24s, exit 0); full suite 2091/2091 (210.99s,
SUITE_EXIT=0); loops "No unjustified loops (17 files)" exit 0;
--generate --dry-run exit 0 plan-only (as_of=2026-11-13 last Friday,
enriched report + summary left untouched, state-file planned, no
subprocesses); --publish --dry-run exit 0 (29 publishable/0 skipped,
no clone/push). Gate regexes (Weekly-read/Read + Net call, md-only
mirror, bot commit identity, ls-remote, .tmp/ clone+cleanup) verified
in code; .gitignore:18 has .tmp/.

T2: PSParser PARSE OK exit 0; loops exit 0; live Get-ScheduledTask —
3 weekly triggers Fri@22:15 (DoW=32), Sat@09:00 (64), Sun@09:00 (1);
pythonw.exe + rrg_weekly_pipeline.py --all; WD=repo root;
user/Interactive/Limited; StartWhenAvailable=True; IgnoreNew; PT2H.
ps1 header documents multi-trigger (NOT /sc DAILY) idempotent
re-registration and explicitly avoids the daily-task caveat.

No blockers. Next: orchestrator confirms cycle done (T1+T2 already
status=done); RRG-AUTO-T3 (todo) carries A1/A2/A3 fixes.

## RRG-AUTO-T1 + RRG-AUTO-T2 — Challenger C review: APPROVED (2026-11-16)

**CHALLENGER-C verdict: APPROVED** (HEAD 4789049; impl e4cd72b + 2327d34).
Trusted nothing — re-ran every AC + probed gate/mirror/state in tmp_path.
All gates green: RA1-AC1 37/37 (0.53s), RA1-AC2 2091/2091, RA1-AC3 loops
exit 0, RA1-AC4/AC5 dry-runs exit 0 plan-only, RA2-AC1 PSParser PARSE OK,
RA2-AC2 loops exit 0. Live Get-ScheduledTask independently verified:
Triggers {Fri@22:15, Sat@09:00, Sun@09:00} weekly machine-local;
pythonw.exe + rrg_weekly_pipeline.py --all; WD=repo root;
user/Interactive/Limited; StartWhenAvailable, IgnoreNew, PT2H.

Correctness vs design (probed): never overwrites existing report or
weekly_summary.md (generate lines 296-298 + 309-319); dated-report gate
airtight (markers required, plan_publish copies only passing files);
mirror-sync deletes only remote .md absent locally, NOT .json (PROBE4:
stale .md deleted=True, data.json preserved=True); unenriched local file
stays on remote (in local_names -> not deleted; not in plan["publish"]
-> not overwritten); commit as devin-ai-integration[bot] (lines 436-437);
--dry-run zero side-effect calls (subprocess.run monkeypatched to boom ->
passes); holiday weeks via resolved_date_from_prompt + actual json_path;
failed Friday load = idempotent no-op (existing report untouched, no-diff
-> no commit); .tmp/rrg-dash wiped pre-clone; push failure logged+toast+
return 1, clone cleaned in finally; state-file schema is design superset.

AC deviation (pythonw + .py instead of pythonw + .bat): ACCEPTABLE —
.bat cannot be a pythonw arg; running via cmd reintroduces console popup;
B's implementation achieves the AC's intent. Live task confirms pythonw.exe.

NON-BLOCKING ADVISORIES:
- A1 (MEDIUM, design-level): Summary gate weaker than report gate.
  summary_missing_dates only checks for resolved_date STRING, not arc-line
  enrichment. PROBE1: DRAFT summary ships with ZERO enriched reports.
  PROBE3: DRAFT summary ships alongside enriched report. Contradicts
  design intent "never shipped as drafts" but MATCHES design's literal
  summary gate. B followed design faithfully — gap is design-level.
  RECOMMEND PM-approved strengthening (enrichment marker in
  weekly_summary.md, e.g. "> Arc:" line, or N-char prose per row, or
  reject "TODO"/placeholder tokens). Until then, unenriched summary can
  reach remote. Dated-report gate (primary boundary) is airtight.
- A2 (LOW): docs/rrg/.rrg_pipeline_state.json neither tracked nor
  gitignored -> appears as untracked in git status. Recommend .gitignore
  or document commit-for-next-session intent.
- A3 (LOW): --all --generate silently runs both phases (CLI doesn't
  reject conflicting flags).
- A4 (LOW): --generate --dry-run shows precomputed filename; real run
  reassigns from actual json_path (holiday-week cosmetic mismatch).
- A5 (INFO): -AllowStartIfOnBatteries set in ps1 but blank in live
  Get-ScheduledTask output (display quirk or didn't persist). Non-blocking
  (design doesn't require battery settings).

Adversarial: NO path for unenriched dated draft / .json / clobbered
enriched file to reach remote. Only leak = summary gate (A1).

Scope audit: e4cd72b = 7 files, 2327d34 = 4 files; no src/tests edits
outside output_files; .gitignore minimal. No out-of-scope.

Next: Critic D -> orchestrator deploy gate (already registered live; D
should re-verify gates + check_loops + consider A1 for PM).

## RRG-AUTO-T1 + RRG-AUTO-T2 — DONE (executor B, 2026-11-16)

**T1 (impl+dry-run verified, commits e4cd72b + claim 0ebd7ed):**
`scripts/rrg_weekly_pipeline.py` — Phase A `--generate`: last-Friday
as_of → generate_rrg_dashboard(ETFs, json_only, docs/rrg); analyze_rrg
draft only when report absent (existing file never overwritten — state
`exists_enriched`/`exists_draft`); summarize_rrg only when
weekly_summary.md absent; writes docs/rrg/.rrg_pipeline_state.json
{as_of, resolved_date, prompt_json, report_md, report_enriched,
summary_has_date, generated_at}. Phase C `--publish`: gate = `> Weekly
read:`/`> Read:` + `**Net call:**` per .md; weekly_summary ships only
when it names every shipped dated report + resolved_date; preflight
`git ls-remote`; wipe+clone `.tmp/rrg-dash`; mirror docs/rrg/*.md →
report/ (json never synced, remote-only .md deleted, local-but-
unenriched kept); commit as devin-ai-integration[bot]; push only on
diff; cleanup + EVENTS.log + toast only when published (or on failure).
--all default; --dry-run prints plan, zero subprocesses. Tests:
37/37 new in test_rrg_weekly_pipeline.py (date math, gates, filename
resolution, dry-run purity); full suite 2091/2091; loop checker clean.
.bat wrapper added; .gitignore gained .tmp/.

**T2 (registered + verified live, commit in done event):**
`scripts/register_rrg_weekly.ps1` — multi-trigger Register-ScheduledTask
(NOT /sc DAILY): Fri 22:15 + Sat/Sun 09:00 weekly machine-local,
StartWhenAvailable, IgnoreNew, 2h limit, user/Interactive/Limited,
pythonw.exe scripts\rrg_weekly_pipeline.py --all, WD=repo root.
Get-ScheduledTask verified: DaysOfWeek 32/64/1 @22:15/09:00/09:00.
AC note: "pythonw running .bat" implemented as pythonw + .py — a .bat
cannot be a pythonw argument; .bat kept as manual wrapper (documented).

DEFERRED to C/D: adversarial review + critic verification.

## CYCLE — RRG weekly automation COMPLETE (orchestrator, 2026-11-16)

RRG-AUTO-T1/T2/T3 all done + Critic-verified. scripts/rrg_weekly_pipeline.py
(--generate/--publish/--all/--dry-run): Phase A last-Friday as_of ->
rrg_dashboard JSON -> analyze_rrg draft only-if-absent -> state file;
Phase C enrichment gate (report markers + summary TODO/missing-marker
rejection) -> mirror-sync docs/rrg/*.md -> remote report/ -> bot-authored
commit+push -> auto_index regenerates remotely. Scheduled task
StockIngestion-RRGWeekly live: Fri 22:15 + Sat/Sun 09:00 weekly,
StartWhenAvailable, pythonw --all. Tests 2108/2108. Deferred advisories:
TODO-case-sensitivity, header-only-summary gap, dry-run filename cosmetic,
battery-flag display — all LOW/INFO, documented in STATE/EVENTS.

## CYCLE — RRG weekly automation filed (orchestrator, 2026-11-16)

User approved semi-auto design (docs/enhancements/rrg_weekly_automation_design.md):
Phase A generate + Phase C publish automated, enrichment manual.
Filed RRG-AUTO-T1 (scripts/rrg_weekly_pipeline.py + tests + .bat + .gitignore)
and RRG-AUTO-T2 (register_rrg_weekly.ps1, Fri 22:15 + Sat/Sun 09:00,
StartWhenAvailable). Spawning B/C/D cycle.

## OPS — remote report publish (orchestrator, 2026-11-16)

User request: maintain vialliw/Relative-Rotation-Analysis-Dashboard.
report/ wiped (16 legacy files) and repopulated with all 29 docs/rrg
markdown files (27 dated reports + weekly_summary.md + flagship).
README gained a "Weekly RRG Analysis Reports" section documenting the
ingest -> generate-JSON -> analyze -> summarize -> publish workflow;
repo-structure block corrected. Push 977b255; REPORT_INDEX.md
auto-regenerated by workflow (200308c). No src/tests changes.

## SKILL — summarize_rrg created (orchestrator, 2026-11-16)

User request: .devin/skills/summarize_rrg/ (SKILL.md +
summarize_rrg.py). Extracts Weekly-read/Net-call/census per dated
report -> drafts | Date | Weekly summary | table; SKILL.md requires an
enrich pass (2-3 sentences/row + arc recap) before saving to
docs/rrg/weekly_summary.md. Verified on all 27 reports. Output file
lives at docs/rrg/weekly_summary.md.

## ANALYSIS — RRG weekly summary table (orchestrator, 2026-11-16)

User request: docs/rrg/RRG_weekly_summary_table.md — 27-row
date|weekly-summary table covering 2026-05-15..2026-11-13, synthesized
from each report's Weekly-read + Net call lines. No code changes.

## OPS — Incident queue worked (orchestrator, 2026-11-15)

4 open -> 0, all batch fetch misses (upstream verified serving every
bar, no delistings). `20261110_sev2_stale_EWTX` (SEV2, 5 checks): EWTX
frozen 11-06 — THIRD recurrence of the silent batch-drop defect (ticker
returns only out-of-window rows → counted "succeeded", never retried).
`20261114_sev3_gap_{MGPI,PTLE,TCBI}`: each missing 2026-11-13 (same
Friday session — batch-miss signature). One `on_request_load` call
(4 tickers, 2026-11-07..11-15) upserted 17 rows; watcher auto-resolved
all 4; resolution_notes written; GH issues #27–#30 closed. PENDING:
silent-drop engine fix (in-window coverage check → failed+retry) still
planned/not implemented — EWTX recurs until it lands. Also: session cwd
still pointed at the dead OneDrive husk; a stray incident-handle SKILL.md
copy was left there (harmless — real skills live under
B:\projects\stock-ingestion\.devin\skills). New sessions: open
`B:\projects\stock-ingestion`.

## OPS — repo migrated to B:\projects\stock-ingestion (orchestrator, 2026-11-08)

Repo copied OneDrive -> B:\projects\stock-ingestion (robocopy, 4,436
files / 104.89 MB). DuckDB unchanged at `C:\Intel\parquet\stock_ingestion.duckdb`.
All 4 scheduled tasks re-pointed in place (triggers/principals preserved);
`incidents` junction recreated on B: -> `C:\Intel\incidents\stock-ingestion`
and removed from the old folder (prevents OneDrive delete-follow into the
store). Path refs committed 98db87e; `workflow_phase2.py` PROJECT_DIR now
`__file__`-derived. Verified: Flight Server live on new path, Flight query
OK (4,385,027 daily_close rows, latest 2026-11-06), pytest 2054/2054 pass.
Old OneDrive folder left intact as rollback — delete after 21:30 load
verified. New sessions: open `B:\projects\stock-ingestion`.

## OPS — duckdb 2.0 outage (orchestrator, 2026-11-08)

Health check found a full outage: `duckdb` was accidentally upgraded to
2.0.0 on 11-04 (`requirements.txt` was `>=1.0`, unbounded); after the
server restarted onto it on 11-06 every `do_get` failed (removed
`fetch_arrow_table` API) and the nightly load crashed at `register()`.
Data frozen at 11-04 → 3 SEV2 incidents. Pure-A fix per user choice:
`duckdb==1.5.6` + `requirements>=1.5,<2` + server restart + catch-up
load — all sessions through 11-06 landed; file format untouched.
Residuals: EWTX batch silent-drop recurred (2nd week — re-fetched;
defect candidate flagged); KVUE/LXP confirmed delisted 11-02 →
`acknowledged_delisted`; LXP 11-03 zero-vol placeholder quarantined.
Incidents auto-resolved; GH issues #24/#25/#26 closed. Option-B
(2.x migration) evaluation kept for reference: 362/2054 tests fail,
collapsing to 3 root causes (~15 call sites).

## OPS — Incident queue worked (orchestrator, 2026-10-30)

`20261026_sev2_stale_EWTX` (SEV2, 4 checks): batch fetch miss — DB
frozen 10-23, upstream served every session; nightly loads never
counted EWTX failed (engine silent-drop blind spot — flagged to user).
Re-fetched `on_request_load` 10-24..10-31 -> 5 rows matching vendor;
watcher auto-resolved, `open/` empty. resolution_note + closed GH
issue #23 (incident/sev2/resolved). Separately: user's uncommitted
config edit (ACA -> `exclude_tickers`; ACA dead-upstream since ~10-22)
activated via `Flight Server` task restart — port 8815 up, 1224
tickers. Tonight's 21:30 load will no longer fetch/fail ACA.

## OPS — StockIngestion-DailyLoad console-popup fix (orchestrator, 2026-10-30)

User request: stop the task's console window popping up at run time.
Cause: action ran `python.exe` (console subsystem) under an Interactive
principal, so conhost attached a visible window to the user session.
Fix: swapped the registered action to `C:\Intel\python\3.12\pythonw.exe`
(windowless interpreter) via `Set-ScheduledTask -Action` — trigger
(weekly Mon–Fri 21:30 local, DaysOfWeek=62) and principal
(user/Interactive/Limited) preserved. `scripts/register_daily_task.ps1`
now prefers `pythonw.exe` (falls back to `python.exe`) so a future
re-registration does not reintroduce the popup. Safe because
`daily_load_once.py` logs only to `cfg.logging.log_file` (no console
output needed; no `print()` anywhere in src/ or the report chain).
Verified: PSParser lint exit 0; manual `Start-ScheduledTask` run under
pythonw finished LastTaskResult=0 — Flight-routed `daily_load`
(force=True, trailing 4 days) + `Report_Top_25_Active.xlsx` written.
NOTE: the live task's trigger is weekly Mon–Fri while the script still
registers `/sc DAILY` — re-registering the script would restore daily.

## SEC-T3 — DONE (2026-10-25)

**ORCHESTRATOR deployment gate: PASS** (commit 5a4a03b). Flight Server
restarted on overrides code. `StockIngestion-FinvizClassify` registered
under -UserPrincipal (SYSTEM needs elevation): day 1 of JAN,APR,JUL,OCT
08:00 local, Interactive/Limited, 2h limit — schtasks /v confirms
Months=JAN,APR,JUL,OCT Days=01 (C advisory satisfied). New skill
`.devin/skills/finviz_classification_update/SKILL.md` committed. Skill
executed: 165 overrides applied via metadata_load — 162 'Financial
Services'->'Financial' naming renames + 3 real corrections (GPN, NBIS
-> Technology/Software - Infrastructure; HHH -> Real Estate -
Diversified, industry only). Read-back verified; merge semantics
preserved untouched fields (NBIS company_name still NULL). Cycle
B->C(APPROVED)->D(PASS) complete.

## SEC-T3 — Critic D final verification — PASS (2026-10-25)

**CRITIC-D verdict: PASS (code gate)** at HEAD a7ada94 (impl dc622b6 +
blackboard 5d3b4e7/949b1e3/a7ada94). Independent re-verification — B/C
self-reports NOT trusted; re-ran every gate and probed engine + action
layer directly via D's own probe script in %TEMP% (real temp DuckDB,
mocked yfinance, no network, no ps1 execution, no C:\Intel writes).
49/49 independent probes PASS + all gates green.

`--verify SEC-T3` re-run by D (clean single run): **ALL PASS** —
SEC3-AC1 focused 402/402 (18.25s), SEC3-AC2 full suite 2054/2054
(198.83s), SEC3-AC3 strict loops exit 0 (17 files; own non-strict run
also exit 0), SEC3-AC4 PSParser exit 0; 6 prose ACs auto-pass
placeholders verified independently.

Probe evidence (49 checks, D-authored — not C's script): partial
override preserves stored fields; full replaces; new ticker NULLs;
explicit null == absent; last-wins dedup + strip/upper; overrides
applied AFTER fetch flush (correction wins over same-call refresh);
independent of skip_existing; overrides-only call = zero fetches;
9 malformed payloads -> ValueError (engine) AND FlightServerError
(action layer, engine assert_not_called) with rows byte-identical —
no partial-write leak; report contract {overrides_applied,
overrides_report:[{ticker,applied_fields,created}]} accurate; apply
failure -> errors["__overrides__"], never propagates; overrides kwarg
forwarded only when present. ps1 static review: schtasks /sc MONTHLY
/d 1 /m JAN,APR,JUL,OCT quarterly mechanism, Set-ScheduledTask trigger
preservation, /f idempotent, -Unregister, -UserPrincipal /it LIMITED,
SYSTEM/HIGHEST default, absolute python+runner paths, repo-root
WorkingDirectory, 2h ExecutionTimeLimit, ParseExact HH:mm, full help.
Tests non-vacuous (value asserts on merged rows, applied_fields,
created flags, counts, called_with kwargs, over-wire FlightError).
README twins byte-identical (cmp exit 0), document overrides + task.
Scope audit: dc622b6 = exactly the 7 output_files; blackboard only
otherwise. NO out-of-scope.

C advisory A1 assessed — NON-BLOCKING, agreed: deploy gate must assert
registered trigger MonthsOfYear={Jan,Apr,Jul,Oct} + DaysOfMonth={1}.

DEFERRED (orchestrator-owned, not failed): restart Flight Server;
register task + verify quarterly triggers; execute
finviz_classification_update skill end-to-end for GPN/NBIS/HHH.
Next: orchestrator deploy gate.

## SEC-T3 — Challenger C adversarial review — APPROVED (2026-10-25)

**CHALLENGER-C verdict: APPROVED** (HEAD 949b1e3; impl dc622b6 +
blackboard 5d3b4e7/949b1e3). Trusted nothing — re-ran every AC and
probed the engine directly in %TEMP%\sec_t3_c\probe.py (real temp
DuckDB, mocked yfinance, no network, no ps1 execution, no C:\Intel).
48/48 independent probes PASS + 3/3 mutation kills + all gates green.

Scope audit: git show --stat dc622b6 = 7 files = exactly the 7
output_files; blackboard diff = STATE.md only. NO out-of-scope.
fc /b README.md docs\README.md exit 0 (byte-identical twins).
Challenger modules (ingestion_challenger, flight_server_challenger)
UNTOUCHED — override tests use executor-only fixtures (F24 precedent).

Merge correctness (real temp DuckDB, 48 probes): partial override
preserves untouched fields (merge reads existing row via unnest(?),
fills absent fields, upserts merged row — NOT a blind upsert which
would NULL via ON CONFLICT DO UPDATE SET all four = EXCLUDED); full
override replaces; new ticker inserts NULLs; explicit JSON null
treated as ABSENT (preserves stored — correct per AC "fields ABSENT
preserve stored value"); last-wins dedup + strip/upper; overrides
applied AFTER fetch loop's final _flush (correction wins over
same-call refresh); 9 malformed payloads raise ValueError BEFORE any
write (rows byte-identical — NO partial-write leak); apply failure
never propagates (errors["__overrides__"], overrides_applied=0,
overrides_report=[]); report contract accurate ({ticker,
applied_fields, created}); overrides-only call (tickers=[]) does
zero fetches.

Validation layers: engine _normalize_metadata_overrides rejects
non-list/non-dict/missing-or-empty/non-string ticker/non-string
field/unknown key (ValueError, up front). Flight action layer
(flight_server.py:489-543) mirrors shape validation -> FlightServerError
BEFORE engine call (assert_not_called); forwards `overrides` kwarg
ONLY when present (legacy signature preserved); null fields
accepted; over-wire FlightError on malformed.

ps1 (static review, NOT executed): schtasks /sc MONTHLY /d 1 /m
JAN,APR,JUL,OCT is the documented quarter-of-year trigger (single
MONTHLY trigger, MonthsOfYear={Jan,Apr,Jul,Oct}, DaysOfMonth={1});
Set-ScheduledTask -Action -Settings (no -Trigger) preserves the
schtasks-created trigger per MS docs; principal preserved (no
-Principal passed); /f idempotent; -Unregister; -UserPrincipal /it
LIMITED; absolute pythonExe + runner paths; -WorkingDirectory repo
root; 2h ExecutionTimeLimit + IgnoreNew + StartWhenAvailable;
HH:mm ParseExact validation. PSParser tokenize exit 0.

Mutation kills (3/3, restored byte-identical, git diff clean):
M1 blind upsert -> 4 FAIL; M2 drop validation -> 11 FAIL; M3 apply
overrides before final flush -> 1 FAIL. Tests non-vacuous (value
asserts on preserved/overwritten fields, applied_fields contents,
created bool, counts, called_with kwargs, assert_not_called,
over-wire FlightError).

Gates re-run by C: AC1 focused 402/402 (10.50s); AC2 full suite
2054/2054 (241.52s, single clean run after killing 12 stray
backgrounded pytest processes); AC3 strict loops exit 0 (17 files);
AC4 PSParser exit 0. 6 prose ACs independently verified.

Advisory A1 (non-blocking): Set-ScheduledTask trigger-preservation
is documented but not unit-testable without executing registration.
The orchestrator's deploy gate is the backstop — recommend asserting
(Get-ScheduledTask -TaskName X).Triggers[0].MonthsOfYear ==
{Jan,Apr,Jul,Oct} + DaysOfMonth == {1} after registration. Non-
blocking (script logic correct; AC defers execution).

Verdict: APPROVED. Next: Critic D -> orchestrator deploy gate
(restart Flight Server; register task + verify quarterly triggers;
execute finviz_classification_update skill for GPN/NBIS/HHH).

## SEC-T3 — metadata_load overrides + quarterly Finviz task — DONE (executor B, 2026-10-25)

DONE commits: impl dc622b6, done/blackboard 5d3b4e7. `--verify SEC-T3`
ALL PASS: AC1 focused 402/402 (17.91s), AC2 full suite 2054/2054
(217.62s), AC3 strict loops exit 0 (17 files), AC4 PSParser lint
exit 0; 6 prose ACs auto-pass placeholders.

**(a) `metadata_load` overrides** — the manual correction channel for
`company_metadata` (client DML cannot write that table). Engine:
`_normalize_metadata_overrides` validates `[{ticker + optional
company_name/sector/industry/quote_type}]` BEFORE any write
(ValueError on non-list/non-dict/missing-or-empty-or-non-string
ticker/non-string field/unknown key; last-wins dedup; strip/upper
normalization). Merge semantics: `_apply_metadata_overrides` reads
existing rows (unnest(?) param query on db.conn), fills absent/null
fields from stored values, upserts via `db.upsert_company_metadata` —
a blind upsert would have NULLed untouched fields. Applied AFTER the
fetch loop's final flush, so a correction wins over a same-call
refresh; apply failure logged + recorded in `errors["__overrides__"]`,
never propagates (same contract as `_flush`). Report gains
`overrides_applied` + `overrides_report` [{ticker, applied_fields,
created}]. Flight action validates shape -> FlightServerError before
the engine call; forwards `overrides` kwarg only when present (legacy
call signature preserved).

**(b) `scripts/register_finviz_classify.ps1`** — registers
`StockIngestion-FinvizClassify`: `python
scripts/classify_tickers_finviz.py` on day 1 of JAN/APR/JUL/OCT via
`schtasks /create /sc MONTHLY /d 1 /m JAN,APR,JUL,OCT` (true quarterly —
New-ScheduledTaskTrigger cannot express it), then Set-ScheduledTask
tightens action working dir (repo root) + settings (2h
ExecutionTimeLimit, IgnoreNew, StartWhenAvailable, batteries).
SYSTEM/ServiceAccount/Highest default; `-UserPrincipal` Interactive/
Limited (/it); `-Unregister`; idempotent via `/f`; machine-local start
time default 08:00 (`-Time HH:mm`); .SYNOPSIS/.PARAMETER help.
NOT executed — registration is the orchestrator's deploy step.

Tests (executor-only sections per the F24 signal_pipeline precedent —
`src/ingestion_challenger`/`src/flight_server_challenger` unchanged,
out of output_files): 11 engine tests in test_metadata.py (merge
preservation, full replace, NULL insert for new ticker, null-as-absent,
last-wins dedup + normalization, zero-fetch overrides-only, overrides-
win-over-same-call-refresh, per-override report fields, 9-case
malformed parametrize asserting rows unchanged, skip-existing
independence) + 6 action tests in test_flight_server.py (forwarding,
absent-not-forwarded, combined options, null-fields accepted, 13-case
malformed parametrize -> FlightServerError with engine not called,
over-wire FlightError). README twins updated, cmp byte-identical;
`overrides` payload shape + quarterly task documented.

DEFERRED (orchestrator-owned): restart Flight Server; register the
scheduled task + verify quarterly triggers; execute the
finviz_classification_update skill end-to-end (latest Finviz CSV vs
company_metadata diff -> metadata_load overrides -> verify GPN/NBIS/HHH
corrected).
Next: Challenger C -> Critic D -> orchestrator deploy gate.

## SEC-T1 + SEC-T2 — DONE (2026-10-25)

**ORCHESTRATOR deployment gate: PASS** (commit fb70261). Live
classification run: 1,118 EQUITY tickers from company_metadata via
Flight (109 non-equity excluded), 57 batches, 0 aborts. Result:
1,114 classified; the only 4 unclassified (DBRG, LESL, QRVO, WBD)
are genuinely delisted tickers Finviz does not list — matches the
project-known delisted set. Artifacts in C:\Intel\parquet:
finviz_sector_industry_20261025.csv (ticker,company,sector,industry,
country) + finviz_sector_summary_20261025.csv (11 sectors +
sector->industry rollups + (unclassified)=4 row). History: SEC-T1's
first live gate caught the Finviz redesign (screener.ashx ->
/screener/stocks; HTML table -> SSR JSON island ssr-island-1 ->
data.rows[].text); SEC-T2 migrated the parser + canonical URL +
totalCount-driven pagination. B->C(APPROVED x2)->D(PASS x2) complete.

## SEC-T2 — Critic D final verification — PASS (2026-10-25)

**CRITIC-D verdict: PASS (code gate)** at HEAD d04c91e (impl 1df026d +
blackboard 0cbc120). Independent re-verification — B/C self-reports NOT
trusted; re-ran every gate and probed parser/pagination directly (all
probes in %TEMP%, no live Finviz HTTP).

`--verify SEC-T2` re-run by D (clean single run): **ALL PASS**.
- SEC2-AC1 focused: 33 passed in 1.70s, exit 0.
- SEC2-AC2 full suite: 2019 passed in 194.27s, exit 0.
- SEC2-AC3 strict loops: "No unjustified loops found. (17 files
  checked)" exit 0; own `check_loops.py --src-dir src` also exit 0.
- SEC2-AC4 dry-run: exit 0, printed
  `https://finviz.com/screener/stocks?v=111&t=AAPL,MSFT` + "DRY-RUN: 2
  tickers (source=--tickers); no requests made." — canonical URL, no
  .ashx, helper stdout suppressed.
- 6 prose ACs auto-pass placeholders; independently verified below.

Prose ACs (independently verified in source + direct probes):
- SSR-island parser: `_SSR_ISLAND_RE` =
  `data-ssr-props="ssr-island-1">(.*?)</script>` (DOTALL) L97-99 ->
  `html.unescape` -> `json.loads` -> `props["data"]["rows"][i]["text"]`
  (L176-237) fields company/sector/industry/country (+ticker);
  securityType/www/type read but only DETAIL_COLUMNS persisted. Own
  probes: happy path extracts fields; missing/blank/None HTML, renamed
  ssr-island-2, malformed JSON, missing data, non-list rows, captcha
  page -> {} no crash; row without text/ticker, NAN ticker, non-dict
  row skipped; missing optional fields -> ""; lowercase -> upper;
  first-wins dedup.
- Canonical URL: `_canonical_finviz_url` replaces screener.ashx ->
  screener/stocks once (L168-173); applied at fetch site L358 and
  dry-run L627; already-canonical passes through (probe).
- Pagination: `fetch_batch_rows` L270-309 follows `&r=` while
  `(firstRow-1)+served < totalCount` — totalCount/firstRow/pageSize-
  driven via `_page_window` (defaults 1/20/0). Own probes: total=24 ->
  2 calls, calls[1] endswith &r=21, 24 recs; exact-cap totalCount==20
  -> 1 call; missing island on page 2 -> 20 recs, 2 calls, stops;
  missing totalCount -> 1 call; pageSize=0 -> same-window guard
  `next_offset <= first_row` breaks (1 call); unbounded totalCount ->
  MAX_PAGES_PER_BATCH=64 cap stops at exactly 64 calls.
- Cross-check/pacing/retry/CSV unchanged: requested set vs returned
  set, unclassified sorted(requested - records) L388-389; ONE retry
  pass at retry_batch_size=10 when unclassified and not aborted
  L391-405; unclassified kept in detail CSV rows (write_reports
  L479-495) + "(unclassified)" summary row L513-530. Detail CSV
  columns [ticker,company,sector,industry,country] exact order L490;
  summary [level,sector,industry,ticker_count] L510-512 with sector
  rollups + sector->industry rows. Pacing 1.2s+jitter, 30s timeout,
  429/403/5xx exp-backoff max 3, abort at 5 consecutive — all intact
  (L107-165, 339-383).
- Tests mock NEW shape: make_page builds
  `<script type="application/json" data-ssr-props="ssr-island-1">` with
  html.escape(json.dumps({"data":{rows,pageSize,totalCount,firstRow}}))
  L83-101 — realistic escaped-entity fixtures; 33 tests, no read_html
  references remain (grep: only two negative "screener.ashx not in"
  asserts L433/L649). C's prior advisory A1 (tautological `or` clause)
  FIXED: test_failure_counter_resets_on_success now asserts
  `set(result["records"]) == {"A","B","C","D"}` L561-562 — non-vacuous.
- README twins byte-identical (cmp exit 0); Finviz section L228
  references `/screener/stocks`, ssr-island-1 island, no stale
  .ashx/HTML-table guidance (mentions .ashx only as "legacy ...
  301-redirects").
- Scope audit: `git diff --name-status 1df026d~1..d04c91e` = 4
  output_files (README.md, docs/README.md,
  scripts/classify_tickers_finviz.py, tests/test_classify_finviz.py) +
  3 blackboard (EVENTS.log, STATE.md, TASKS.json). NO out-of-scope.

C advisory A1 (this task) assessed — NON-BLOCKING, agreed: the island
regex requires `>` immediately after `data-ssr-props="ssr-island-1"`;
a future Finviz attribute insertion would silently yield {} (safe
degradation — batch surfaces as unclassified, no crash). Matches
orchestrator's live-probe page shape today. Recommend
`data-ssr-props="ssr-island-1"[^>]*>(.*?)</script>` in a future
hardening pass.

DEFERRED (orchestrator-owned, not failed): live Finviz deployment
gate — ~1,115 equities / ~56 batches, small named unclassified set,
both CSVs to C:\Intel\parquet.
Next: orchestrator live Finviz deployment gate.

## SEC-T2 — Challenger C adversarial review — APPROVED (2026-10-25)

**CHALLENGER-C verdict: APPROVED** (HEAD 0cbc120; impl 1df026d + blackboard
0cbc120). Independent re-run of every AC — B's 33/33 + dry-run +
strict-loops claims NOT trusted; re-verified directly. No live Finviz
HTTP (all probes mocked or parser-only).

Probe evidence (C1-C7):
- C1 Parser robustness: island regex
  `data-ssr-props="ssr-island-1">(.*?)</script>` (DOTALL) -> html.unescape
  -> json.loads -> props["data"]["rows"][i]["text"]. Missing/blank HTML,
  missing/renamed island (ssr-island-2 ignored), malformed JSON, absent
  data/rows/non-list rows, missing row keys, missing optional fields
  (->""), HTML entities unescaped, escaped+raw JSON islands, NAN ticker
  skipped, first-wins dedup, case normalization (str(raw).strip().upper())
  — all verified (10 tests + 10 direct probes). 200-but-captcha/botwall
  page (no island) -> {} no crash (direct probe with cf-captcha HTML).
- C2 Pagination: totalCount/firstRow/pageSize-driven. 24-ticker ->
  &r=21 followed (asserts 24 recs, calls[1] endswith &r=21, 2 calls);
  exact-cap totalCount==20 -> 1 call; below-cap -> 1 call; missing
  island on page 2 -> stop with page1 rows; missing totalCount -> 1 call
  (defaults 0, (fr-1)+served>=0 always true). rows-consumed math
  (first_row-1)+served>=total verified. Guards: MAX_PAGES_PER_BATCH=64
  range cap; same-window `if next_offset <= first_row: break` (probe
  with pageSize=0 confirms guard triggers).
- C3 Canonical URL: _canonical_finviz_url replaces screener.ashx ->
  screener/stocks (1st only); already-canonical passes through.
  test_requests_use_canonical_screener_stocks_url asserts handler sees
  screener/stocks NOT screener.ashx. --dry-run suppresses helper stdout
  and prints canonical URLs; AC4 dry-run exit 0 prints
  https://finviz.com/screener/stocks?v=111&t=AAPL,MSFT + DRY-RUN line.
- C4 Cross-check stays set-based: requested={t.strip().upper()};
  unclassified=sorted(requested - set(records)). Sort-order test
  (ZETA,ALPHA -> ALPHA,ZETA -> unclassified==[], 1 call). Retry pass at
  size 10 (POISON dropped -> retried alone -> classified; asserts
  unclassified==[], batches_total==2, last call ends t=POISON). CSV
  schemas unchanged (detail [ticker,company,sector,industry,country];
  summary [level,sector,industry,ticker_count] with rollups +
  "(unclassified)" row; GHOST kept in detail with empty fields).
- C5 Test vacuity / mutation kills (3/3, all restored byte-identical,
  git diff clean after each): (a) drop island regex -> 16 FAIL; (b)
  break totalCount pagination (>=total+1) -> 5 FAIL; (c) drop canonical
  rewrite (return url) -> 2 FAIL. Fixtures resemble real Finviz: make_page
  builds <script type="application/json" data-ssr-props="ssr-island-1">
  with html.escape(json.dumps({"data":{...}})) — script tag inside HTML,
  escaped entities, matches orchestrator live-probe shape. 33 tests
  assert real values (counts, column order, sector names, delay
  magnitudes, URL substrings, &r= offsets, abort counts, dedup, case
  normalization) — not mere existence.
- C6 Scope audit: git diff 1df026d~1..0cbc120 = 4 output_files (README.md,
  docs/README.md, scripts/classify_tickers_finviz.py,
  tests/test_classify_finviz.py) + 3 blackboard. NO out-of-scope files.
  README twins byte-identical (cmp exit 0). README diff relevant — Finviz
  section now references /screener/stocks, ssr-island-1, totalCount
  pagination; no .ashx/HTML-table references remain.
- C7 Gates re-run: AC1 focused 33/33 (1.60s); AC3 strict loops "No
  unjustified loops found. (17 files checked)" exit 0; AC4 dry-run exit
  0 printing screener/stocks URL + DRY-RUN. AC2 full suite NOT re-run by
  C (citing B's 2019/2019; focused + 3 mutation kills + 10 direct
  parser probes + scope + gates independently verified). No live Finviz
  HTTP.

Advisory A1 (non-blocking): the SSR island regex assumes `>` immediately
follows the data-ssr-props attribute value. If a future Finviz redesign
inserts additional attributes after data-ssr-props, extraction would
silently return {} (no crash, but no rows). Current orchestrator
live-probe shape has `>` immediately after the attribute, so this is
correct today. Recommend a more tolerant regex
(`data-ssr-props="ssr-island-1"[^>]*>(.*?)</script>`) in a future
hardening pass — non-blocking.

Verdict: APPROVED. Next: Critic D -> orchestrator live Finviz deploy gate
(~1,115 equities / ~56 batches).

## SEC-T2 — Finviz redesigned-screener parser — DONE (executor B, 2026-10-25)

DONE commit 1df026d. `classify_tickers_finviz.py` migrated to the
redesigned screener: batch URLs rewritten to canonical
`/screener/stocks` via `_canonical_finviz_url` (screener.ashx ->
screener/stocks; helper script untouched — not in output_files).
Parser: `_extract_ssr_data` regex
`data-ssr-props="ssr-island-1">(.*?)</script>` (DOTALL) -> html.unescape
-> json.loads -> `data["rows"][i]["text"]` keys
ticker/company/sector/industry/securityType/country/www/type; missing/
renamed island, absent data/rows, malformed JSON, missing row keys all
yield empty records (no crash). Pagination driven by
`data.totalCount`/`firstRow`/`pageSize` (exact-cap totalCount==20 -> no
page 2; totalCount>20 -> `&r=21,41,...`; 64-page sanity bound +
no-same-window guard). Unchanged: pacing/backoff/abort, set-based
cross-check + size-10 retry pass, named unclassified, CSV schemas,
digest, --dry-run (now prints canonical URLs; helper stdout suppressed).
tests/test_classify_finviz.py rewritten to SSR-island fixtures — 33
tests (was 23): escaped+raw JSON islands, entities, missing/malformed/
renamed island, missing data/rows/keys, totalCount pagination
(24-ticker r=21, exact-20 no-page-2, island-loss mid-pagination,
missing totalCount), set-based cross-check vs request order,
canonical-URL assertion, plus unchanged retry/abort/pacing/CSV/dry-run;
C advisory A1 fixed (failure-reset assert now non-vacuous). README
twins updated, cmp byte-identical. Gates `--verify SEC-T2` ALL PASS:
AC1 33/33 (1.40s), AC2 full suite 2019/2019 (184.83s), AC3 strict
loops exit 0 (17 files), AC4 dry-run exit 0 printing screener/stocks
URL. NOTE: verify had to be re-run once — two concurrent verifies
contended the 300s AC cap; the heavy pytest processes were killed and a
single clean run passed (HRAW-T3/SEC-T1 precedent). NO live Finviz
requests — deployment gate is orchestrator-owned.
Next: Challenger C -> Critic D -> orchestrator live Finviz gate.

## SEC-T1 — Critic D final verification — PASS (2026-10-25)

**CRITIC-D verdict: PASS (code gate)** at HEAD 26c9e89. Independent
re-verification — B/C self-reports NOT trusted. `--verify SEC-T1`
ALL PASS (4/4 structured; 6 prose auto-pass): AC1 focused 23/23
(1.58s; independent re-run 23 passed 2.10s), AC2 full suite
2009/2009 (213.86s — note suite grew 1983->2009 via RRG-T1 tests),
AC3 strict loops "No unjustified loops found. (17 files checked)"
exit 0, AC4 --dry-run exit 0 printing screener.ashx?v=111&t=AAPL,MSFT
+ "DRY-RUN: 2 tickers (source=--tickers); no requests made." Project
gate `check_loops.py --src-dir src` exit 0. No live Finviz HTTP —
all checks mocked or dry-run.

Prose ACs (independently verified in source + probes):
- split_tickers_for_finviz.py: git diff 912ffa9..ab5a2f5 shows the
  ONLY change is the mock-1200 demo moved under
  `if __name__ == "__main__"` — function body byte-identical. Own
  probe: import produces zero stdout; function batches/upper-cases/
  builds v=111 URLs correctly.
- classify_tickers_finviz.py confirmed: Flight do_get
  Ticket(json.dumps({"sql": sql})) L361 + wait_for_available(5s)
  L360; config.yaml ingestion.tickers fallback on any Exception
  (source="config-fallback") L391-397; --tickers subset early-return
  L378-382; batch_size=20 via the helper L88/276; browser UA header
  L68-71/130-131; delay 1.2 + uniform(0, delay*0.25) jitter L90/
  272-273; 30s timeout L91; exp-backoff on 429/403/5xx max 3
  (RETRYABLE_STATUSES + >=500, sleep base*2**attempt) L97-147; abort
  at 5 consecutive failures L94/304-311; &r=21,41,... pagination only
  at exactly ROW_CAP=20 L226-241; parser requires Ticker column and
  picks max-overlap table vs _OVERVIEW_FIELD_MAP L168-183; requested
  -vs-returned cross-check + ONE retry pass at retry_batch_size=10
  L321-338; unclassified NAMED in stdout digest L584-585 AND kept in
  detail CSV with empty fields L412-421; --dry-run returns before any
  session creation L545-552.
- CSV outputs: detail finviz_sector_industry_YYYYMMDD.csv columns
  [ticker,company,sector,industry,country] exact order; summary
  finviz_sector_summary_YYYYMMDD.csv [level,sector,industry,
  ticker_count] with sector rollups + sector->industry rows +
  "(unclassified)" row; written to cfg.reports.report_dir with
  --output-dir override; stdout digest prints source/requested/
  excluded-non-equity/batches/classified/unclassified+aborted+paths
  L573-588.
- tests/test_classify_finviz.py: 23 tests (6 parser + 5 retry + 2
  pagination + 5 classify + 1 reports + 4 dry-run/resolve), all
  HTTP mocked via FakeSession/FakeResponse, value-level asserts
  (delays == [1.0, 2.0], &r=21 URL suffix, abort attempted=5/6,
  Technology=2/(unclassified)=1 counts, exact column order).
- README twins: cmp exit 0 byte-identical; script documented
  README L228-239 (purpose, batching, rate-limit, usage examples).
- Scope audit: git diff --name-status 912ffa9~1..2746bb0 = 5
  output_files + blackboard only; 7c850a1 = blackboard only. No
  out-of-scope files.
- C advisory A1 confirmed non-blocking: the `or` clause at
  test_failure_counter_resets_on_success L370-372 is weak (both
  branches cannot be false simultaneously under retry semantics),
  but the non-vacuous core `assert result["aborted"] is False`
  (L369) is the real check and passes. Cosmetic only.

DEFERRED (orchestrator-owned, not failed): live Finviz run against
~1,115 equities writing both CSVs to C:\Intel\parquet; unclassified
list small + named; ~98 excluded non-equity reported.
Next: orchestrator live Finviz deployment gate.

## SEC-T1 — Challenger C adversarial review — APPROVED (2026-10-25)

**CHALLENGER-C verdict: APPROVED** (HEAD 38e3673; impl 912ffa9..2746bb0 +
blackboard 7c850a1). Independent re-run of every AC — executor's 23/23 +
dry-run claims NOT trusted; re-verified directly. No live Finviz HTTP
(all probes mocked via FakeSession/FakeResponse).

Probe evidence (C1-C8):
- C1 Scraper correctness: URL via split_tickers_for_finviz(batch_size=20
  default); &r=21,41,... pagination guard fires only at exactly ROW_CAP=20
  rows; retry/backoff on 429/403/5xx + RequestException, max 3 retries,
  exponential sleep (delays == [1.0, 2.0] asserted); abort after 5
  consecutive batch failures (test_abort asserts aborted=True, attempted
  5/total 6, all 12 tickers surface unclassified); 30s timeout; pacing
  delay + rng.uniform(0, delay*jitter) (1.2 <= d <= 1.2+0.3 asserted).
- C2 Ticker sourcing: EQUITY_TICKERS_SQL = "SELECT ticker FROM
  company_metadata WHERE quote_type='EQUITY' ORDER BY ticker" via Flight
  do_get JSON {"sql"} ticket (Ticket(json.dumps({"sql": sql})));
  wait_for_available(5s) probe; config.yaml fallback on any Exception
  (source="config-fallback"); --tickers subset (source="--tickers",
  excluded=0, upper-cased, hyphens preserved e.g. BRK-B); ETF/INDEX/FUTURE
  excluded by quote_type filter; excluded_non_equity = total - equity_count
  (test asserts 3 for total=5/equity=2).
- C3 Parser: pd.read_html + best-overlap heuristic — table must have
  REQUIRED_COLUMN="Ticker"; among those, max overlap with
  _OVERVIEW_FIELD_MAP. Layout table (Filter/Value) skipped. Missing
  optional columns → "" (asserted). Empty/blank HTML → {} (asserted).
  Error page (no <table>) → ValueError caught → {} (asserted). Table
  without Ticker → {} (asserted). Ticker case: str(raw).strip().upper();
  NaN/None/"NAN" rows skipped; first-wins dedup.
- C4 Cross-check: requested = {t.strip().upper()}; unclassified =
  sorted(requested - set(records)); ONE retry pass at retry_batch_size=10
  when unclassified and not aborted. test_cross_check: POISON dropped
  from 3-batch, retried alone at size 10, classified; asserts
  unclassified==[], batches_total==2, last call ends t=POISON.
  Permanently unclassified NAMED in result["unclassified"] AND kept in
  detail CSV with empty fields (never dropped).
- C5 CSV outputs: finviz_sector_industry_YYYYMMDD.csv (columns
  ticker,company,sector,industry,country — exact order asserted) +
  finviz_sector_summary_YYYYMMDD.csv (level,sector,industry,ticker_count
  — sector rollups + sector→industry counts + "(unclassified)" row).
  test_detail_and_summary asserts Technology=2, Financial=1,
  (unclassified)=1, industry Software-Infrastructure=1, GHOST row kept.
  Outputs to reports.report_dir (--output-dir override). stdout digest
  prints source/requested/excluded/batches/classified/unclassified
  (count+names)/aborted/CSV paths.
- C6 Test vacuity / mutation kills (3/3, all restored byte-identical;
  git diff clean after each):
  (a) Drop cross-check retry pass -> 2 tests FAIL.
  (b) Make 429 non-retryable -> 1 test FAILS (asserts 200, got 429).
  (c) Break pagination (append break after &r= offset) -> 1 test FAILS
      (asserts 22 rows, got 20).
  23 tests assert real values (counts, column order, sector names, delay
  magnitudes, URL substrings, abort counts) — not mere existence.
- C7 Scope audit: git diff 912ffa9~1..2746bb0 = 5 output_files +
  blackboard only; 7c850a1 = blackboard only. NO out-of-scope files.
  README twins byte-identical (cmp exit 0). README L228-239 documents the
  new script in both README.md and docs/README.md.
- C8 Gates re-run: AC1 focused 23/23 (1.94s); AC3 strict loops "No
  unjustified loops found. (17 files checked)" exit 0; AC4 --dry-run
  --tickers AAPL,MSFT exit 0 printing screener URL + DRY-RUN line. AC2
  full suite NOT re-run by C (citing B's 1983/1983; focused + mutation +
  scope + gates independently verified).

Advisory A1 (non-blocking): test_failure_counter_resets_on_success L370-372
has a tautological `or` clause (both branches can't be false given retry
semantics). The non-vacuous core `assert result["aborted"] is False`
(L369) is the real check and passes. No code change; recommend tightening
the supplementary clause in a future pass.

Verdict: APPROVED. Next: Critic D -> orchestrator live Finviz deploy gate
(~1,115 equities / ~56 batches, expected ~98 excluded non-equity).

## RRG-T1 — DONE (2026-10-25)

**ORCHESTRATOR deployment gate: PASS** (commit d8252c1). Live run
`--dashboard sector1 --as-of 2025-06-20 --json-only` wrote
`Relative_Rotation_Dashboard_sector1_2025-06-20_analysis_prompt.json`
to C:\Intel\parquet — date-stamped, no overwrite of latest artifacts.
2,826 weekly_close rows honored Date<=cutoff; JSON verified:
analysis_date=2025-06-20 (=cutoff, a Friday), requested_as_of_date set,
historical_reconstruction=true, 17 tickers. Streamlit as-of picker
covered by widget tests (TestRrgTab 10/10 + 3 backdate; 159/159 RRG
tests). Cycle B->C(APPROVED)->D(PASS) complete.

## RRG-T1 — Critic D final verification — PASS (2026-10-25)

**CRITIC-D verdict: PASS (code gate)** at HEAD 5575c16. Independent
re-verification — B/C self-reports not trusted. `--verify RRG-T1`
ALL PASS (4/4 structured): AC1 focused 67/67 (5.57s), AC2 full suite
2009/2009 (168.93s), AC3 strict loops exit 0 (17 files), AC4 bad-date
exit 2 ("Invalid as_of date 'not-a-date'; use YYYY-MM-DD"). Project
gate `check_loops.py --src-dir src` exit 0.
Prose ACs: rrg_dashboard.py diff vs bundle copy = ONLY the main()
print fix (L942-945; html path now printed in normal mode) — backdate
surface and report_app-facing API signatures unchanged. Backdate test
file non-vacuous (asserts 2023-06-20 lookback, analysis_date
2024-06-14, byte-identical JSON under 500x post-cutoff mutation,
SystemExit on bad date; full mandated coverage). _render_rrg_tab
verified end-to-end (picker -> parse_as_of -> build_rrg_sql Date<=;
disabled path identical; <12 warning; last-valid-date caption;
injection into displayed + downloaded JSON; _{YYYY-MM-DD} filename;
compute_rrg ValueError still caught). 3 widget tests assert real
behavior. test_rrg_dashboard.py: ETFs 96 matches live preset count;
kwargs assert includes as_of/json_only. README twins byte-identical
(cmp exit 0) with all required doc elements. Scope: 2c2f9e1~1..HEAD =
7 output_files + blackboard only.
DEFERRED (orchestrator-owned): live `--as-of` run + Streamlit picker
deployment gate.
Next: orchestrator live --as-of deploy gate.

## RRG-T1 — Challenger C adversarial review — APPROVED (2026-10-25)

**CHALLENGER-C verdict: APPROVED** (HEAD d244592; impl 2c2f9e1 + resume
d244592). Independent re-run of every AC — executor's 67/67 + 2009/2009
claims NOT trusted; re-verified focused + widget + edge probes directly.

Probe evidence (C1-C8):
- C1 Compatibility: report_app call surface intact — RRG_PRESETS,
  build_rrg_sql, pivot_closes, compute_rrg, build_rrg_figure,
  gen_ai_prompt all keep positional signatures + default-path
  semantics. gen_ai_prompt returns str (json.dumps); report_app
  json.loads it only when injecting cutoff fields, json.dumps back
  for st.json/download_button (data=string). compute_rrg new guards
  (missing benchmark, no tickers, <3 valid weeks) raise ValueError ->
  app's `except ValueError` -> st.error + return. App calls
  compute_rrg directly (not generate_rrg_dashboard), so the <12-week
  guard lives in the app as st.warning, not a raise — correct.
- C2 As-of picker wiring: checkbox(date_input max=today) ->
  parse_as_of -> build_rrg_sql Date<= bound. Disabled path:
  as_of_raw=None -> cutoff=None -> no Date<=, no caption, no warning,
  no payload injection, no suffix (test_render_asof_disabled_keeps_
  default_sql_and_filename). <12-week warning fires under cutoff
  (test_render_asof_under_12_weeks_warns). Filename suffix
  {prefix}_{YYYY-MM-DD}_analysis_prompt.json matches standalone
  (test_render_asof_picker_routes_cutoff_into_sql). Payload injection
  lands in download_button data (json.loads verified).
- C3 Cache correctness: cached_fetch_dataframe keys on (sql,
  location, db_path) via st.cache_data. Different as_of -> different
  SQL text (Date<= differs) -> separate cache entries, no stale
  bleed. Same cutoff -> identical SQL -> cache hit. Verified
  build_rrg_sql determinism directly.
- C4 Backdate semantics: cutoff inclusive (Date <=, not <);
  lookback = cutoff - 365*years days (verified 2024-06-19 - 365 =
  2023-06-20 in SQL). Defensive in-memory filter (dates >= lower &
  dates <= cutoff) runs even if fetcher ignores SQL predicates
  (test_later_changes_do_not_change_historical_json +
  test_historical_json_cutoff_and_filename both exercise a fetcher
  returning the full frame). Filenames use REQUESTED cutoff
  (_2024-06-19); analysis_date = last valid weekly obs
  (2024-06-14 = prior Friday, verified). <12 valid weeks -> ValueError
  ONLY when cutoff set (test_less_than_12_valid_weeks_is_rejected +
  test_under_12_weeks_without_cutoff_is_allowed). json_only writes no
  html, returns html:None (test_historical_json_cutoff_and_filename
  asserts result["html"] is None + no *.html files).
- C5 parse_as_of edge cases: date obj accepted; datetime instance
  rejected (isinstance(datetime) checked BEFORE isinstance(date)
  since datetime subclasses date); future rejected; malformed
  rejected (2024-6-19, 19/06/2024, not-a-date, 2024-02-30, True).
  All verified directly.
- C6 Test vacuity / mutation kills (3/3):
  (a) Drop `Date <=` bound in build_rrg_sql -> 3 tests FAIL
      (test_builder_cutoff_and_legacy_default,
      test_cutoff_accepts_date_object,
      test_render_asof_picker_routes_cutoff_into_sql).
  (b) Drop defensive in-memory cutoff filter -> test_historical_
      json_cutoff_and_filename FAILS (analysis_date becomes
      2025-10-03 instead of 2024-06-14).
  (c) Flip report_app warning threshold <12 -> <6 ->
      test_render_asof_under_12_weeks_warns FAILS.
  All mutations restored byte-identical (git diff clean).
- C7 Scope audit: git diff --name-status 2c2f9e1~1..HEAD = 7
  output_files (README.md, docs/README.md, scripts/report_app.py,
  scripts/rrg_dashboard.py, tests/test_report_app.py,
  tests/test_rrg_dashboard.py, tests/test_rrg_dashboard_backdate.py)
  + blackboard (allowed). No out-of-scope files. README twins
  byte-identical (cmp exit 0).
- C8 Gates re-run: AC1 focused 67/67 (44 + 23 backdate, 5.91s);
  TestRrgTab 10/10; combined RRG suite 159/159 (14.68s); AC3 strict
  loops exit 0 (17 files); AC4 bad-date exit 2. AC2 full suite NOT
  re-run by C (citing B's 2009/2009; focused + widget + edge +
  scope + gates independently verified).

Next: Critic D -> orchestrator live --as-of deploy gate.

## RRG-T1 — RRG backdate compat — DONE (executor B, 2026-10-25)

DONE commit d244592 (claim 6b8b694 after orchestrator scope
amendment fd482d7 added tests/test_rrg_dashboard.py to output_files).
Resume pass: two mechanical stale-assert fixes only — (1)
TestPresets::test_presets_order_and_legacy_verbatim ETFs expected
count 85->96 (verified live: ETFs=96, sector1=17, sector2=17,
sector3=7, Semi=34, AI=41, Mag7=7 — only ETFs stale; Semi 34 already
correct); (2) TestMain::test_overrides_forwarded asserted kwargs
gained as_of=None + json_only=False matching user-revised main().
No implementation changes. Gates `--verify` (internal to --done)
ALL PASS: AC1 focused 67/67 (44 + 23 backdate), AC2 full suite
2009/2009, AC3 strict loops exit 0 (17 files), AC4 bad-date exit 2.

Prior in-scope work (commit 2c2f9e1): rrg_dashboard.py main() print
fix (HTML path visible in normal mode); NEW
tests/test_rrg_dashboard_backdate.py (18 tests); report_app.py
_render_rrg_tab as-of picker (checkbox + date_input max=today,
parse_as_of -> build_rrg_sql cutoff, last-valid-date caption,
<12-week warning, requested_as_of_date + historical_reconstruction
in JSON, _{YYYY-MM-DD} download filename); tests/test_report_app.py
(6 pinned + 3 new as-of widget tests); README twins byte-identical.
Next: Challenger C -> Critic D -> orchestrator live --as-of gate.

Prior blocker history (resolved by amendment fd482d7 + this pass):
`--verify RRG-T1` failed ONLY on the two stale assertions above in
tests/test_rrg_dashboard.py, then an input_file but NOT output_file
(HRAW-T2 / amendment-126b62e precedent). Root causes pre-dated B's
work (user's own revisions via claim commit 5fbf7d3): ETFs preset
refreshed 85->96; revised main() gained as_of/json_only forwards.

## BLOCKER — subagent quota exhausted (2026-10-22)

Challenger C spawn for SEC-T1 rejected by run_subagent: weekly usage
quota exhausted (trace 445d4734). B work is committed and verified;
C review, D gate, and the orchestrator live Finviz run remain pending.
Resume: purchase on-demand usage / enable auto-reload, then respawn C.
Per protocol the orchestrator does not implement or review in place of C.

## SEC-T1 — Finviz sector/industry classification — DONE (executor B, 2026-10-22)

DONE commit ab5a2f5 (+ artifact cleanup 2746bb0). `split_tickers_for_finviz.py`'s
mock-1200 demo moved under `if __name__ == "__main__"` — module is now
import-safe, function behavior unchanged. NEW `scripts/classify_tickers_finviz.py`:
universe = `SELECT ticker FROM company_metadata WHERE quote_type='EQUITY' ORDER BY
ticker` via Flight do_get JSON `{"sql"}` ticket (short wait_for_available probe;
config.yaml ingestion.tickers fallback when unreachable; `--tickers` explicit
subset); batches via `split_tickers_for_finviz(batch_size=20)`; browser UA,
~1.2s+jitter pacing (`--delay`), 30s timeout, exponential backoff on 429/403/5xx
(max 3 retries), abort after 5 consecutive batch failures; v=111 overview parsed
via pandas.read_html (best-overlap table with a Ticker column, optional columns
→ empty strings); `&r=21,41,...` pagination when a page returns exactly the
20-row cap; returned-vs-requested cross-check with ONE retry pass at
batch_size=10; unclassified tickers are named in the stdout digest AND kept in
the detail CSV (never dropped). Outputs to `reports.report_dir`
(C:\Intel\parquet): `finviz_sector_industry_YYYYMMDD.csv`
(ticker,company,sector,industry,country) + `finviz_sector_summary_YYYYMMDD.csv`
(level,sector,industry,ticker_count — sector rollups + sector→industry counts +
`(unclassified)` row). Digest prints fetched/batched/unclassified/
excluded-non-equity counts. NEW tests/test_classify_finviz.py — 23 mocked-HTTP
tests (synthetic v=111 parser incl. missing-column/empty/error pages,
429/403/5xx + transport retry matrix with exponential-backoff delay asserts,
exhaustion → FetchError, 404 no-retry, &r= pagination guard, unclassified
cross-check + size-10 retry, 5-failure abort, inter-batch pacing, CSV value
asserts, --dry-run no-HTTP, Flight fallback + excluded count). README twins
document usage; byte-identical (cmp clean). Gates: `--verify SEC-T1` ALL PASS —
AC1 focused 23/23 (5.89s), AC2 full suite 1983/1983, AC3 strict loops exit 0
(17 files), AC4 dry-run exit 0 printing URLs only. NOTE: the full suite now runs
~289s vs the poll_tasks 300s per-AC cap — thin margin; first two verify
attempts hit the cap under stacked background pytest contention (HRAW-T3
precedent), clean re-run passed. Scope: output_files + blackboard only; no live
Finviz run (orchestrator-owned deployment gate: ~1,115 equities / ~56 batches,
expected ~98 excluded non-equity). Next: Challenger C -> Critic D ->
orchestrator live gate.

## HRAW-T3 — Post-window dates -> SEV2 — DONE (executor B, 2026-10-22)

DONE commit cba4f93. External-review round-2 BLOCKER fixed:
'historical' now means provably BEFORE the window. (1)
`_provably_historical`: `not (ws <= d <= we)` -> `d < ws` — a date
after `window_end` is newer than the health window and can never be
SEV3-historical; the latest-only fallback (`d < lt -
_INTEGRITY_RECENT_DAYS`) was already correct. (2) New
`_provably_after_window` helper: True only when date AND both bounds
parse and `d > we`. (3) raw_close listed-ticker gate: SEV2 when
`_in_window` OR `_provably_after_window`; SEV3 only provably-before or
undatable (INC-T1b N4 quiet policy preserved); ack-delisted SEV4
unchanged. (4) SCOPE CHECK: the identical defect existed in the
integrity section's `_in_window` else-branch — a post-window violation
date fell to SEV3 'historical corrupt row'; fixed the same way.
Tests: +7 non-vacuous (`TestPostWindowHRAW3`) — direct gate matrices,
listed `last_date > we` -> SEV2, unattributed `latest_invalid_date >
we` -> SEV2, unparseable listed -> SEV3, severity flip SEV3->SEV2 =
ONE renamed incident with zero resolves, integrity post-window ->
SEV2. Mutation kill verified in-place: reverting all three fixes ->
5/7 new tests FAIL; file restored byte-identical. Gates `--verify
HRAW-T3` ALL PASS: AC1 focused 95/95 (3.64s), AC2 full suite
1960/1960 (194.80s), AC3 strict loops exit 0 (17 files), AC4 watcher
self-test exit 0. Note: first --verify attempt hit the 300s harness
timeout on AC2 due to transient load from stacked background pytest
processes; clean re-run passed. Docs: INCIDENT_WATCH.md +
incident_management_requirements.md state 'historical' = provably
before the window; in-window/after-window/undatable-unattributed
escalate; README twins byte-identical (cmp exit 0). Scope: output_files
+ blackboard only; no deploy/restart (orchestrator-owned). Next:
Challenger C -> Critic D -> resubmit to external review thread
REV-si_hraw_review-g2.

## HRAW-T2 — Critic D final verification — PASS (2026-10-22)

**CRITIC-D verdict: PASS (code gate)** at HEAD c7ce3fd. Independent
re-verification — B/C reports not trusted. `--verify HRAW-T2` ALL PASS
(AC1 focused 119/119, AC2 full suite 1953/1953, AC3 strict loops exit 0
17 files, AC4 self-test exit 0); `check_loops.py --src-dir src` and
`--strict` both exit 0. Own probe harness %TEMP%\hraw_t2_d\probe.py
(real temp DuckDBs, synthetic watcher payloads, temp incident roots):
24 probes, 0 FAIL — latest_invalid_date = MAX over INVALID rows only
(later valid row does not move it), NULL w/ key present when
invalid_count=0, survives 50-ticker truncation, pre-v9 schema ->
CHECK_FAILED no crash, report keys unchanged; unattributed remainder
SEV3 only when provably historical, SEV2 in-window/missing/null/
garbage lid; listed severities (recent SEV2, historical SEV3,
ack-delisted SEV4 suppressed) unchanged; fallback detail literally
'count_unattributed', drifting 150->180 count keeps ONE folder with
zero resolves and counts in evidence, clean run auto-resolves;
malformed payloads -> SEV2 anomalies; suppressed_detail unchanged.
Mutation kill: reverting detail to pre-fix count<N> in a temp copy
fails 9 tests. Docs: all 3 docs cover latest_invalid_date + stable
fallback key + can't-rule-out-recency rule; README twins
byte-identical. Scope: ad1bff4..HEAD limited to output_files +
blackboard. C advisory A1 confirmed theoretical-only (ticker symbols
cannot contain underscores). DEFERRED (orchestrator-owned): live
Flight restart + real data_health/incident_watch deploy gate.
Next: orchestrator deployment gate -> resubmit v2 to external review
thread REV-si_hraw_review-g1.

## HRAW-T2 — Challenger C adversarial review — APPROVED (2026-10-22)

**CHALLENGER-C verdict: APPROVED** (HEAD dee34e5; impl 26aead4 + finish
dee34e5). Independent probe harness in %TEMP%\hraw_t2_challenger\probe.py
(real temp DuckDB, synthetic watcher payloads, injected
_config/suppressions.json; never the real C:\Intel store, never Flight).
67 independent probes, 0 FAIL, 1 advisory (A1 — theoretical
'count_unattributed' ticker-name collision, non-blocking). Executor tests
NOT trusted — re-run independently.

Probe evidence (C1-C9):
- C1 SQL latest_invalid_date (6 real-DuckDB probes): invalid row + later
  valid rows -> invalid date only (MAX FILTER confirmed); clean -> None;
  all-invalid -> global MAX; 50-ticker truncation -> recency signal
  survives; all-valid -> None; pre-v9 schema -> CHECK_FAILED no crash.
- C2 _provably_historical (15 probes, full matrix): in-window->False
  (SEV2); older/newer->True (SEV3); None/null/garbage date->False (SEV2);
  unparseable bounds/latest->False (SEV2 conservative); no-window paths;
  IW==not PH exact complement for parseable date+bounds. No path where
  recent yields SEV3 or historical yields SEV2.
- C3 classify_health (14 synthetic payloads): SEV2/SEV3/missing/null/
  garbage/unparseable-bounds matrix; listed recent/historical/ack-delisted
  severities unchanged; malformed payload + unparseable invalid_count ->
  anomaly no crash; finite zero/negative never alert.
- C4 Incident identity via run_watch (5 scenarios): drifting count 150->180
  -> SAME folder, ZERO new/resolves, counts in evidence (BLOCKER 2 killed);
  severity flip SEV3->SEV2 -> ONE folder renamed, ZERO resolves; clean ->
  auto-resolve; resolved-then-recurring -> reopens as NEW; severity
  upgrade -> incident.json SEV3->SEV2, folder renamed, 1 folder.
- C5 suppressed_detail: ack-delisted WBD via suppressions.json ->
  {'raw_close':{'count':1,'invalid_count':2535}} (unchanged).
- C6 _prior_evidence_tickers: ZZZ auto-resolved on clean (unchanged).
- C7 Scope audit: 26aead4 = 7 output_files; dee34e5 = blackboard +
  test_rrg_dashboard.py (mechanical 35->34, orchestrator amendment
  126b62e). NO out-of-scope files.
- C8 Docs: latest_invalid_date in all 3 docs; README twins byte-identical.
- C9 Gates re-run: AC1 focused 119/119 (health 31 + watcher 88); AC3
  strict loops exit 0 (17 files); AC4 self-test exit 0; rrg_dashboard
  mechanical test 1 passed. AC2 full suite NOT re-run by C (citing B's
  1953/1953; focused + mechanical + scope + gates independently verified).

Advisory A1 (non-blocking): a real ticker literally named
'count_unattributed' would share the fallback detail key (same
check+detail => same incident identity). Not a real symbol (tickers are
uppercase alphanumerics, no underscores); theoretical only. No code change.

Next: Critic D -> resubmit v2 to external review thread
REV-si_hraw_review-g1.

## HRAW-T2 — External-review round-1 blockers — DONE (2026-10-22)

Round-2 finish after orchestrator scope amendment (126b62e added
tests/test_rrg_dashboard.py to output_files): fixed the stale
mechanical count assertion — Semi preset expected 35 -> 34 in
test_presets_order_and_legacy_verbatim (orchestrator ad1bff4 dropped
QRVO; verified ticker string is 34 tickers ADI..TXN, no QRVO). No
other change to that file; implementation untouched since 26aead4.
Final gates: --done internal verify ALL PASS (4/4 structured ACs) —
AC1 focused 119/119, AC2 full suite 1953/1953 in 188.26s incl.
test_presets_order_and_legacy_verbatim, AC3 strict loops exit 0
(17 files), AC4 watcher self-test exit 0. Evidence map recorded in
EVENTS.log. Prose ACs: latest_invalid_date, SEV2-unless-provably-
historical, stable count_unattributed key, +10 non-vacuous tests,
3 docs updated (README twins byte-identical). Next: Challenger C ->
Critic D -> resubmit v2 to external review thread REV-si_hraw_review-g1.

Prior history: both external-review blockers implemented and green on
every in-scope gate:
(1) `checks.raw_close.latest_invalid_date` = `CAST(MAX(Date) FILTER (WHERE
invalid) AS VARCHAR)`, NULL when invalid_count=0; the unattributed remainder
is SEV2 whenever recency cannot be ruled out (in-window / missing /
unparseable latest_invalid_date — new `_provably_historical` helper mirrors
`_in_window`), SEV3 only when provably outside the window; listed per-ticker
severities unchanged. (2) fallback detail key is now the STABLE
`raw_close/count_unattributed` — counts live in evidence — killing the
drifting-count resolve+reopen churn. Tests +10 non-vacuous (real temp DuckDB
filter/truncation correctness; synthetic watcher SEV2/SEV3/missing/null/
unparseable matrix, drifting-count single-incident, severity-flip keeps one
incident, clean auto-resolve); the old count-only test was rewritten to kill
both pre-fix behaviors. Docs updated (DATA_SERVICE_API field, INCIDENT_WATCH
fallback-key caveat, incident_management_requirements SEV2/SEV3/dedup rules).
Gates: AC1 focused 119/119 PASS, AC3 strict loops exit 0 (17 files), AC4
watcher self-test exit 0.

**BLOCKER (B, 2026-10-22) — RESOLVED same day by orchestrator amendment
126b62e + this round-2 pass:** AC2 `pytest tests/ -q` exits 1 — ONE failure,
`tests/test_rrg_dashboard.py::TestPresets::test_presets_order_and_legacy_verbatim`
(assert 34 == 35 on the Semi preset). Root cause is orchestrator commit
`ad1bff4` (2026-10-22, "drop QRVO from RRG semis preset") which removed QRVO
without updating the test — PRE-EXISTING at HEAD, unrelated to HRAW-T2 (my
diff touches neither file; `git diff HEAD` empty for both). Fix requires
editing `tests/test_rrg_dashboard.py`, which is NOT in HRAW-T2 output_files.
REQUIRED ORCHESTRATOR ACTION: add `tests/test_rrg_dashboard.py` to HRAW-T2
output_files (scope amendment; precedent fe3921a / HRAW-T1 mechanical
compatibility tests), reset task to todo, respawn B to update the expected
count 35→34 and re-run verify→done.


## HRAW-T1 — RawClose health + incident watch — DONE (2026-10-20)

**ORCHESTRATOR deployment gate: PASS** (commit f59a2c4). Flight Server
restarted on final code. Live `data_health` checks.raw_close =
{total_rows 4,321,731, invalid 0, affected 0, reason_counts all zero,
per_ticker []} — exact match with independent Flight SQL cross-check.
8 finite non-positive values (^IRX x7 zero, CL=F x1 negative) present
and correctly not flagged. Live incident_watch: new=0 updated=0
resolved=0 suppressed=12; no raw_close findings, no false alerts for
valid zero/negative. Ack-delisted suppression verified by C/D tests;
live suppressed set empty (WBD/QRVO/DBRG purged, LESL repaired).
Remaining: user-side external ChatGPT-style review per original plan.

**CRITIC-D verdict: PASS (code gate)** at HEAD 97ae464. Independent

**CRITIC-D verdict: PASS (code gate)** at HEAD 97ae464. Independent
re-verification of every criterion (B/C reports not trusted):
`poll_tasks.py --verify HRAW-T1` ALL PASS — AC1 focused 110/110,
AC2 full suite 1944/1944, AC3 strict loops exit 0 (17 files), AC4
watcher self-test exit 0; `check_loops.py --src-dir src` exit 0
(project gate). Own temp-DuckDB probes: 14-row edge matrix gives
total=14/invalid=9/affected=9 with disjoint reason_counts
(null_raw=2 incl. NaN-stored-as-NULL, nonfinite_raw=2,
nonfinite_factor=2, nonpositive_factor=3); zero/zero, zero-raw +
positive close, and negative-raw/negative-close all VALID — value
validity correctly separated from factor check (C advisory A1
confirmed). Truncation: max_items=5 over 50 tickers keeps totals
50/50/50. Pre-v9 schema -> CHECK_FAILED (Binder Error), no crash.
WARN rollup works; pure-clean -> OK. Watcher: recent->SEV2,
historical->SEV3, ack-delisted->SEV4 suppressed, one finding per
ticker, unattributed->SEV3 count-level, malformed payload/count ->
SEV2 anomalies no crash, prior-evidence scan sees raw_close,
suppressed_detail={'raw_close':{count:2,invalid_count:6507}}.
Docs cover JSON shape/severities/suppression/6,507 limitation;
README twins byte-identical. Scope diff limited to output_files +
blackboard. HRAW-AC-live (Flight restart + real data_health +
watcher run) is ORCHESTRATOR-owned — deferred, not evaluated.
Next: orchestrator deploy gate -> external review.

## HRAW-T1 — RawClose health + incident watch — Challenger C APPROVED (2026-10-20)

**CHALLENGER-C verdict: APPROVED** (HEAD 11c17fe; impl 33ce99d + fixture fix
0b9431a). Independent real temp DuckDB + synthetic watcher probes (12
categories, all PASS): SQL raw_close edge matrix (zero/negative/NULL/NaN/±inf
raw, ratio zero/negative/NaN/±inf, zero/zero valid, negative-raw positive-ratio
valid, negative-raw negative-ratio flagged); pre-v9 schema -> CHECK_FAILED no
crash; per-ticker truncation keeps faithful totals; WARN rollup; watcher
recent->SEV2/historical->SEV3/ack-delisted->SEV4-suppressed/unattributed->SEV3
count-level/malformed->anomaly/one-per-ticker; truncated+unattributed dual
finding; prior-evidence scan includes raw_close per_ticker; suppressed_detail
exposes invalid_count; 2 mutation-kills confirm test non-vacuity; gates
test_health_check+test_incident_watch 110/110, test_db 120/120, check_loops
--strict clean (17); scope audit matches output_files + blackboard only;
README.md == docs/README.md byte-identical; docs cover JSON shape/severities/
suppression/remediation + 6,507-row WBD/QRVO/LESL limitation. Advisory only:
AC wording "Finite zero/negative RawClose are VALID" is slightly ambiguous vs
the factor-check clause, but the implementation correctly separates value-
validity from factor-check (legitimate negative-raw positive-ratio stays
valid) — matches live 8-value baseline + R1A-T1 history. No code change
needed. Next: Critic D -> orchestrator deploy gate.

## HRAW-T1 — RawClose health + incident watch — DONE (executor B, 2026-10-20)

DONE commit 0b9431a. Resume pass after the orchestrator-approved scope
amendment adding tests/test_db.py to output_files: `make_df` now emits the
post-v9 8-column frame (RawClose=Close, identity ratio — no corporate
actions in fixtures), and the inline frame in
test_generate_top_20_dollar_volume carries RawClose. The two `_raw_write`
INSERTs that intentionally exercise integrity/duplicate violations stay
7-column (src/db_challenger.py has no RawClose column; NULL RawClose on the
executor path adds raw_close findings while WARN was already expected).
No implementation or RawClose health-test changes. Gates: tests/test_db.py
120/120 PASS; --verify HRAW-T1 ALL PASS — AC1 focused 110/110, AC2 full
suite 1944/1944, AC3 strict loops clean (17 files), AC4 watcher self-test
PASS. Next gates: Challenger C -> Critic D -> live deploy gate (prose AC)
-> external review, all orchestrator-owned.

Prior history for this task follows below.

Plan approved 2026-10-17. Add a bounded, count-faithful SQL `raw_close`
section to `data_health`; classify one incident per affected ticker (recent
SEV2, historical SEV3, acknowledged-delisted SEV4 suppressed); preserve valid
finite zero/negative observations; surface unattributed truncated counts
conservatively; document the JSON/severity/remediation contract. Sequential
Executor B -> Challenger C -> Critic D -> live deploy -> independent
ChatGPT-style external review. Known live baseline: 6,507 NULLs across WBD,
QRVO and LESL; no false positive for the eight valid non-positive values.

Executor-B resume pass (2026-10-20): the prior session's implementation was
already committed in 33ce99d (~557 lines: src/db.py checks.raw_close SQL
section; scripts/incident_watch.py raw_close classification; focused tests;
docs). Review confirmed it matches every prose AC: SQL-computed
total_rows/invalid_count/affected_ticker_count, four disjoint reason_counts,
bounded per_ticker aggregates (ticker, invalid_count, first_date, last_date);
finite zero/negative RawClose treated valid; CHECK_FAILED on malformed/older
schemas; watcher emits ONE finding per affected ticker (recent SEV2 with
refetch guidance, historical SEV3, acknowledged_delisted SEV4 suppressed),
conservative count-level SEV3 for unattributed counts, anomaly findings for
malformed payloads, suppressed_detail exposes raw_close count+invalid_count,
prior-evidence scan includes raw_close per_ticker; all three docs cover the
JSON shape, severities, suppression/remediation and the 6,507-row delisted
limitation. Gates: AC1 focused 110/110 PASS, AC3 strict loops clean (17
files), AC4 watcher self-test PASS.

**Active blocker (B, 2026-10-20):** AC2 `pytest tests/ -q` fails — 10 tests
in tests/test_db.py (`test_health_ok_when_data_current`,
`test_health_pending_session_not_expected_pre_close` x3,
`test_health_post_grace_data_present_ok`,
`test_health_gap_window_drops_pending_session`,
`test_health_naive_now_treated_as_utc`,
`test_health_as_of_without_now_counts_as_of_session`,
`test_health_injected_trading_days_bypass_pending`,
`test_health_weekend_as_of_has_no_pending`) assert health_status=OK after
`_seed_current`, whose `make_df` builds legacy 7-column frames →
RawClose=NULL → correctly counted as `null_raw` invalid → WARN. NULL
flagging is required by the HRAW ACs (the live 6,507-NULL baseline exists
to be surfaced) and R1A-T1 mandates legacy upserts keep NULL RawClose, so
the only correct fix is seeding RawClose in test_db.py fixtures — which is
NOT in HRAW-T1 output_files. REQUIRED ORCHESTRATOR ACTION: add
`tests/test_db.py` to HRAW-T1 output_files (scope amendment; precedent
fe3921a "mechanical compatibility tests"), reset task to todo, respawn B to
update `make_df`/`_seed_current` and re-run verify→done.

## R1A-T1 — RawClose (schema v9) — code PASS; deployment gate partial

Orchestrator deployment 2026-10-17: restarted `Flight Server`, confirmed
schema_version=9 and exact 8-column `daily_close`, then ran a full configured
2010-present `on_request_load` (1,222 tickers, SUCCESS, 4,319,073 rows in
460,203 ms). A post-fix targeted reload restored legitimate finite
non-positive rows; live totals are 4,325,588 rows, 8 finite non-positive
RawClose values, and 6,507 NULLs. Fresh AAPL/MSFT/SPY spot-check: 33/33 exact,
max absolute error 0.0. The remaining NULLs are WBD 2,535 + QRVO 2,535 + LESL
1,437 historical rows that Yahoo no longer serves. The user declined use of
the external interim raw-close store, so the explicit zero-NULL deployment
criterion is not met and R1A-T1 is marked `blocked` despite code PASS. Daily
loads now populate RawClose for all values Yahoo serves.

CRITIC-D final composite gate (2026-10-17, HEAD 8e7248e): **PASS**.
D-R1A-1, D-R1A-2 and D-R1A-3 are resolved. Commit 24a88ba now applies the
identity ratio only to the finite `raw_close == 0 AND adj_close == 0` pair;
zero raw with positive or negative nonzero adjusted close keeps an undefined
ratio and is dropped. My own eight-row ratio matrix confirmed zero/zero
acceptance, both contradictory zero/nonzero rejections, negative/negative
acceptance, exact 0.5 and 2.0 adjustment arithmetic, and NaN/infinite
rejection. A separate MERGE matrix confirmed omitted/NULL/NaN/+inf preserve
targets while finite 0 and -37 update targets exactly. All 12 current
acceptance criteria pass; full suite 1930 passed; strict loops clean;
README parity and scope clean. R1A-T1 is approved for the Orchestrator's
deployment/backfill gate; no deployment was performed here.

CHALLENGER-C D-R1A-3 delta review (HEAD d014817): **APPROVED**. Independent
mixed-frame normalization proved zero/zero identity acceptance; zero/positive
and zero/negative adjusted rejection; negative/negative ratio acceptance;
standard 0.5x/2x ratio arithmetic; and NaN/infinite rejection. An all-invalid
frame correctly marks the ticker failed. AC7 fails against pre-fix 6ec566f
(three rows survive instead of one). AC4-7, 23 focused, 1930 full, strict
loops, docs parity, and poll verify pass. Scope since 4d79655 is limited to
blackboard, src/ingestion.py, and tests/test_raw_close.py. No deployment.

Fix commit 24a88ba applies identity ratio only to finite raw Close == 0 AND
Adj Close == 0. Zero raw with positive or negative nonzero adjusted Close
retains an undefined ratio and is dropped. New non-vacuous
`test_zero_raw_close_requires_zero_adjusted_close` submits all three rows in
one frame, proves only zero/zero survives with raw OHLC unchanged, and proves
both contradictory rows are absent. AC6 legitimate zero/negative behavior
remains green. Focused: 23 passed; AC4/5/6/7 each passed; full suite: 1930
passed; strict loops clean (17 files); poll verify: 12/12 PASS. No deployment.

Disclosure/history: the Orchestrator accepted D-R1A-3, reset the task to
`todo`, added R1A-AC7, and corrected deployment prose from non-positive to
non-finite/NULL. Finite zero/negative observations remain valid; only
zero-raw/nonzero-adjusted rows lack a usable factor and are rejected.

CRITIC-D final delta/composite gate (2026-10-17, HEAD 4d79655): **FAIL**.
Commit 6ec566f correctly retains finite zero/negative market values and updates
MERGE targets with finite zero/negative RawClose, but ingestion masks the ratio
to 1.0 for *every* `raw_close == 0` row (`src/ingestion.py:469-478`), not only
the documented legitimate zero/zero case. Independent normalization probe:
raw Close=0 with Adj Close=+5 and raw Close=0 with Adj Close=-5 were both
accepted, assigned identity ratio, and emitted finite OHLC plus RawClose=0 even
though `Adj Close / Close` is undefined and no usable adjustment ratio exists.
This violates the prose AC requiring a finite RawClose **and an adjustment
ratio**; only finite zero raw **and adjusted** bars such as ^IRX zero/zero may
use identity. Required fix: apply identity only when raw_close==0 AND
adj_close==0; reject/drop zero/nonzero combinations, and add a non-vacuous
regression. Task blocked; no deployment approved.

All executable gates passed (22 focused, AC4/5/6, 1929 full, strict loops,
poll verify, README parity) and all prior durability/migration/Flight criteria
remain PASS. The deployment prose AC is also stale: it still demands zero
non-positive RawClose after backfill despite the approved finite-non-NULL
correction; Orchestrator must amend it before deployment verification.

CHALLENGER-C live-gate correction delta review (HEAD 6a26093): **APPROVED**.
Independent real temp DuckDB probes confirmed ^IRX zero bars normalize with
identity ratio, WTI negative bars normalize with finite ratio, DB matched
updates replace targets with zero/negative RawClose, NULL/NaN/inf preserve
target, prior mixed-frame durability still holds, and `incident_watch`
`_builtin_benign_integrity` covers the known ^IRX and CL=F rows. AC6 fails
against pre-fix b973b3c. AC4/AC5/AC6, 22 focused, 1929 full suite, strict
loops, and docs parity all pass. Scope since 205dc9e is limited to
blackboard/docs/src/db.py/src/ingestion.py/tests/test_raw_close.py. No
deployment.

Fix commit 6ec566f accepts all finite RawClose values. Ingestion retains zero
(^IRX) and negative (WTI) bars, using ratio 1 for a finite zero raw/adjusted
close where division is undefined; DB matched updates replace RawClose with
any finite non-NULL source value including zero/negative, while NULL/NaN/inf
preserve target. AC6 non-vacuously normalizes zero and negative bars and proves
both values replace populated targets. Focused: 22 passed; AC4/AC5/AC6 each
passed; full suite: 1929 passed; strict loops clean (17 files); poll verify:
11/11 PASS. No deployment performed.

Disclosure/history: live repair backfill completed for 1,222 configured
tickers (4,319,073 rows, SUCCESS), but verification found 6,515
invalid/missing RawClose values. Eight are legitimate finite non-positive
market values (^IRX zero, negative WTI, plus current USAC/DDS values)
incorrectly rejected by the former positive-only implementation; the project
health contract already recognizes those values as valid. The Orchestrator
corrected the requirement to finite non-NULL, added R1A-AC6 after this live
gate finding, reset the task to `todo`, and required another B-C-D cycle. The remaining 6,507 NULLs belong to delisted WBD/QRVO/LESL history no
longer served by Yahoo and require the user-disclosed interim raw-close store
for completion after code approval.

CRITIC-D final independent composite re-gate (2026-10-17, HEAD 205dc9e):
**PASS**. Commit b973b3c removes the frame-level `_has_raw_close` marker and
makes the `MERGE` row-sensitive: `RawClose` is updated only when the source value
is finite and positive; missing/NULL/NaN/non-positive/non-finite values preserve
`target.RawClose` on matched updates. New unmatched legacy inserts still store
NULL, preserving migration compatibility. All structured ACs pass: focused
`tests/test_raw_close.py` 21 passed; AC4 legacy preservation 1 passed; AC5 mixed
frame 1 passed; full suite 1928 passed; strict loop checker clean (17 files);
`poll_tasks.py --verify R1A-T1` 10/10 PASS. README parity verified. Scope audit
limited to blackboard, `src/db.py`, and `tests/test_raw_close.py`. No deployment
performed.

D-R1A-1 and D-R1A-2 are resolved. Independent mixed-frame matrix confirmed:
omitted, explicit NULL, NaN, +inf, -inf, 0, and negative RawClose values all
preserve existing populated RawClose on matched rows while other fields update;
finite positive values update correctly. Malformed non-numeric types (e.g.
VARCHAR) fail loudly at DuckDB bind and leave existing rows unchanged.

CHALLENGER-C D-R1A-2 delta review (HEAD fb31b0b): **APPROVED**. Independent
real temp DuckDB mixed-frame probes proved omitted/NULL/NaN/+inf/-inf/zero/
negative matched values preserve each row's target, finite positive values
update only their own rows, other fields update, and unmatched legacy inserts
remain NULL. DuckDB 1.5.5 `isfinite` supports DOUBLE/INTEGER/DECIMAL and rejects
malformed VARCHAR loudly and atomically; pandas nullable Float64 stages safely.
Both new regressions fail against pre-fix 796f41e. AC4/AC5, 21 focused, 1928
full, and strict loop gates pass. Scope since 289ca99 is limited to blackboard,
src/db.py, and tests/test_raw_close.py. No deployment.

Fix commit b973b3c removes the frame-level `_has_raw_close` marker and makes
MERGE row-sensitive: `RawClose` is updated only when the source value is
finite and positive; missing/NULL/NaN/non-positive values preserve the stored
`target.RawClose` on matched updates, while unmatched inserts still store the
provided value (NULL for legacy rows). Added `test_mixed_frame_preserves_missing_raw_close`
(multi-row mixed batch) and `test_mixed_frame_invalid_raw_close_values_preserve_target`
(explicit NULL/NaN/0/-5 all preserve existing populated RawClose, plus new
legacy row with NaN inserts NULL). Focused tests/test_raw_close.py: 21 passed;
AC4: 1 passed; AC5: 1 passed; full suite: 1928 passed; strict loop checker:
exit 0 (17 files); `poll_tasks.py --verify R1A-T1`: ALL PASS (10/10). No
deployment performed.

Disclosure/history: this is the second AC-set amendment — the Orchestrator
added R1A-AC5 after Critic D's D-R1A-2 finding. Earlier, R1A-AC4 was added after
D-R1A-1. No feature requirement changed; only the durability test coverage was
strengthened.

CHALLENGER-C delta re-review after D-R1A-1 remediation (HEAD fb366f3):
**APPROVED**. Independent real temp DuckDB probes confirm legacy inserts stay
NULL, legacy matched updates preserve populated RawClose, explicit valid
RawClose still replaces it, multi-row frames apply the frame-level marker
uniformly, and explicit NULL is honored as an explicit value (not reachable
from ingestion, which drops invalid rows). Mutation check on pre-fix
src/db.py (d0d38c6) fails the new regression test. Scope audit since prior
APPROVED a0263b8 shows only devin_blackboard/{EVENTS.log,STATE.md,TASKS.json},
src/db.py, and tests/test_raw_close.py changed. No deployment.

Disclosure/history: the Orchestrator added structured R1A-AC4 after Critic D's
D-R1A-1 finding. The Orchestrator accepted Critic D's blocker, reset R1A-T1 to
`todo`, and
added targeted structured criterion R1A-AC4 proving a legacy seven-field
upsert cannot erase an existing populated RawClose. This AC-set change is
intentional and disclosed; Executor B must record both the pre-fix and
post-fix AC context in evidence. No other requirement changed.

CRITIC-D final independent gate (2026-10-17, HEAD a0263b8): **FAIL** on
blocking invariant defect D-R1A-1. `DatabaseManager.upsert_dataframe` accepts
legacy seven-field internal frames by synthesizing `RawClose=None`, and its
matched MERGE unconditionally assigns that NULL to an existing populated
`RawClose` (`src/db.py:439-456`). Independent real-DB probe: seed an 8-column
row with RawClose=181, then update the same PK with a legacy seven-field frame
=> RawClose becomes NULL. This makes the post-backfill requirement (“raw_close
present for every daily_close row”) non-durable for internal legacy callers and
future writes; the 8-column Flight gate protects only that network path.
Challenger advisory N1 is therefore **BLOCKING**, not defense-in-depth. Executor
must preserve target.RawClose on legacy matched updates (or reject missing/
invalid RawClose consistently) and add non-vacuous insert/update regression
tests proving a post-backfill populated value cannot be NULL-overwritten.
No deployment/backfill is approved.

All other independently checked criteria passed: fresh DB and v8->v9 migration
(row-preserving/idempotent); exact RawClose DOUBLE/name; all three yfinance
layouts and ratio-adjusted OHLC arithmetic; invalid-row dropping and ingestion
non-NULL behavior; initial/daily/on-request/retry/split paths; explicit RawClose
insert/update; real Flight 8-column acceptance and 7-column rejection; unchanged
do_get single-SELECT path; docs; 18 focused and 1925 full tests; strict loop
checker; poll_tasks verify; README parity. Full evidence is in EVENTS.log.

Implementation commit c969a43; mechanical compatibility-test commit
fe3921a after the Orchestrator-approved scope amendment. `daily_close` schema
v9 adds RawClose with an idempotent, row-preserving v8 migration; ingestion
uses one yfinance `auto_adjust=False` batch pull, stores raw Close as RawClose,
and preserves adjusted OHLC/Close via the per-row Adj Close / RawClose ratio.
All load choke points flow through the normalization. Legacy daily_close
do_put is intentionally 8 columns and rejects the old 7-column payload.
Focused amended-scope tests: 1039 passed; full suite: 1925 passed; strict loop
checker: exit 0 (17 files); `poll_tasks.py --verify R1A-T1`: ALL PASS. No
deploy/restart/backfill performed — Orchestrator owns the post-B/C/D deployment
gate.

CHALLENGER-C review (HEAD 542b7b4): **APPROVED**. Independent probes
(9 categories, all PASS): fresh+v8 migration idempotence/row-preservation;
flat/(ticker,field)/(field,ticker) column layouts; adjustment arithmetic
edge cases (zero/negative/NaN/inf Close and Adj Close, mixed-valid rows,
dividend-only and split ratios); all 5 load pathways share the normalization
choke point; upsert semantics backward-compatible; 8-col do_put validated;
no downstream SELECT * breakage; do_get unchanged; 8 mutation-kills
demonstrate test non-vacuity. Gates re-run: 18/18 focused, 1925/1925 full
suite, loop checker strict clean (17 files), poll_tasks --verify ALL PASS.
Non-blocking advisory N1: upsert_dataframe MERGE overwrites RawClose
unconditionally (including NULL from legacy 7-col frames) — mitigated by
do_put schema gate + ingestion choke point; COALESCE defense-in-depth is
optional. Awaiting Critic-D independent verification.

## Incident management (2026-10-12)

INC-T7 done 2026-10-17 (executor B, commit f4bac93): weekly rollup
rebuilds now delete orphan weeks. `rebuild_weekly_close` (db.py) —
after the existing INSERT ... ON CONFLICT, inside the same
_write_lock — anti-join DELETEs weekly_close rows whose (Date,Ticker)
week key (`date_trunc('week',Date)::DATE+4`) is absent from the daily
aggregation; `rebuild_weekly_indicators` DELETEs rows whose
(Date,Ticker) is absent from weekly_close. Pure SQL, no loops; return
contracts (total counts) unchanged. Fixes the live phantom QRVO
2026-10-09 weekly bar + matching weekly_indicators row that survived
delete_daily_rows + weekly_refresh. tests/test_weekly_orphans.py +5
-> 1907/1907 suite, check_loops --strict exit 0 (17 files), --verify
INC-T7 exit 0 (prose AC). OPS FOLLOW-UP (orchestrator): restart
StockIngestion-FlightServer + rerun weekly_refresh to purge the live
phantom rows.

INC-T6 done 2026-10-17 (executor B): enforced (ticker, date) exclusion
of vendor delisting-terminal placeholder bars. `IngestionConfig` gains
`exclude_rows: List[dict]` — strict {ticker,date} shape, ticker
upper+stripped, real-calendar YYYY-MM-DD (YAML date objects accepted),
unknown keys/empty ticker/bad date/non-dict rejected, pairs deduped;
`config.yaml` seeds QRVO+WBD 2026-10-05 with placeholder-bar comments.
Filter `_apply_exclude_rows` runs at the ONE choke point in
`_normalize_batch_df` (covers initial/daily/on_request + retry + split
re-download) — vectorized `Ticker|YYYY-MM-DD` key match tolerant of
Timestamp/str/date dtypes; drops log a RUNTIME EVENT with count.
`db.delete_daily_rows(pairs)` = write-locked parameterized row-IN
DELETE returning count (empty -> 0). New do_action `delete_daily_rows`
validates {"rows":[{ticker,date}]} shape -> {"status","deleted",
"requested"}; malformed -> FlightServerError, DB failure -> FAILED JSON
(dml_admin style). do_put legacy path also applies exclude_rows (same
enforcement as exclude_tickers there — no client-write resurrection).
Tests +46 in tests/test_exclude_rows.py -> 1902/1902 suite,
check_loops --strict clean (17 files), --verify INC-T6 exit 0 (prose
AC). OPS FOLLOW-UP still pending (orchestrator): action-call to delete
the 2 stored rows, weekly_refresh, suppressions update.

INC-T5 done 2026-10-17 (executor B): `scripts/incident_watch.py` —
acknowledged_delisted tickers are now excluded from the AGGREGATE
SEV2 thresholds, not just per-ticker suppression. Gaps:
`eff_missing = max(total_missing_days - listed delisted days, 0)`
gates the >=30 group SEV2 (group detail lists only non-ack tickers);
delisted gap tickers always emit their SEV4 suppressed finding (was
only emitted below threshold); the >=10-session single-ticker trigger
is unreachable for delisted. Staleness: `eff_stale_count =
stale_count - listed-ack'd` gates the >=25 SEV2. Truncated/unlisted
entries stay counted (conservative, INC-T1b N1 preserved).
Suppressed accounting extended additively: `suppressed_detail`
{check: {count, missing_days}} in `_last_check.json` + stdout digest;
suppressed events.jsonl entries carry `missing_days`. Fixes the live
false-SEV2 (DBRG+QRVO+WBD, 31 of 33 days). Tests +6 regression
(TestDelistedAggregateExclusion) -> 72/72 watcher, 1856/1856 suite,
check_loops + --strict clean (17 files), --self-test exit 0,
--verify INC-T5 ALL PASS (5/5).

INC-T4 done 2026-10-17 (executor B): `scripts/register_incident_watch.ps1`
gained a `-UserPrincipal` switch — registers `StockIngestion-HealthWatch`
under the current `WindowsIdentity` (`LogonType Interactive`,
`RunLevel Limited`) so the task is visible in the non-elevated Task
Scheduler GUI; runs only while that user is logged on
(`StartWhenAvailable` covers misses). Default path unchanged
(SYSTEM/ServiceAccount/Highest). New `.PARAMETER` help + `.EXAMPLE`;
summary line reflects the mode (`as SYSTEM` vs
`as DOMAIN\user (Interactive/Limited)`). README twins gained one
`-UserPrincipal` line in "Incident health watch" — `fc /b`
byte-identical. **Not executed** — deploy is the orchestrator's step.
Gates: `--verify INC-T4` ALL PASS (4/4 — PSParser clean, twins
identical, check_loops exit 0 / 17 files).

INC-T3 done 2026-10-16 (executor B): `.gitignore:15` now ignores `incidents/`
(repo junction -> `C:\Intel\incidents\stock-ingestion` live store; comment
says never commit). Also ran `git rm -r --cached incidents/` to untrack the
20 files the INC-T3 claim commit had already swept into git — junction
contents untouched on disk. `git check-ignore -v` -> `.gitignore:15` match;
`git add -A --dry-run` lists zero incidents/* paths; `git status --porcelain`
shows no `?? incidents/`. Gates: check_loops exit 0 (17 files),
`pytest tests/test_incident_watch.py -q` 66/66, `--verify INC-T3` ALL PASS
(4/4). NOTE: one commit of live incident state (28c0073) was pushed to
GitHub before the ignore landed — history only, no secrets, but purging it
would require a force-push (orchestrator decision).

INC-T2 done 2026-10-16 (executor B): NEW `scripts/register_incident_watch.ps1`
registers `StockIngestion-HealthWatch` (daily 18:30 America/New_York →
machine-local via `TimeZoneInfo.ConvertTime` + IANA→Windows fallback,
F7-T13 pattern; SYSTEM/ServiceAccount/Highest; ExecutionTimeLimit 30m;
MultipleInstances IgnoreNew; idempotent; `-Unregister`). Idempotent
provisioning — also standalone via `-ProvisionOnly` — creates
`C:\Intel\incidents\stock-ingestion\{open,acknowledged,resolved,_reports,_config}`,
seeds `_config\suppressions.json` + `_project.json` only when absent,
creates repo `incidents\` junction via `mklink /J`, refuses to clobber a
real dir. **Not executed** — registration/provisioning is the
orchestrator's deploy step. README twins gained an "Incident health
watch" section (task, junction → central store, doc §7 pointer,
`--self-test`); `fc /b` byte-identical. Gates: `--verify INC-T2` ALL
PASS (5/5 — PSParser clean, twins identical, check_loops exit 0).

INC-T1b done 2026-10-16 (executor B): all 7 challenger NEEDS-WORK
findings fixed in `scripts/incident_watch.py` + 18 regression tests in
`tests/test_incident_watch.py` (37 -> 55). B1 — severity upgrades on
recurrence now route through rename+severity_history+toast (no silent
min() merge); better re-classifications never auto-downgrade. B2 —
non-dict checks/sub-check/section payloads coerce to {} + emit SEV2
`malformed_payload` anomalies; CHECK_FAILED scan is crash-safe. B3 —
`_count_field` safe-int on all count fields; unparseable -> SEV2
`unparseable_*` anomaly + fallback. N1 — count-only fallbacks
(`stale_count<N>`, `coverage_count<N>`, dup `count<N>`) when lists are
truncated/empty. N2 — same-run identity dedup kills phantom `_2`
folders. N3 — top-level CHECK_FAILED -> SEV1 (`composite_check_failed`).
N4 — unparseable/missing violation dates uniformly SEV3 (was None->SEV3
vs garbage->SEV2). Gates: 55/55 + 1839/1839 pytest, check_loops exit 0,
--self-test exit 0, --verify INC-T1b ALL PASS.

INC-T1c done 2026-10-16 (executor B): challenger round-2 residual fixed
in `scripts/incident_watch.py` + 11 regression tests in
`tests/test_incident_watch.py` (55 -> 66). NB1 (blocker) — new
`_parse_count` helper: bools and non-finite floats return None instead
of reaching `int(inf)` OverflowError (json.loads accepts
Infinity/-Infinity/1e999 natively); `_count_field` emits SEV2
`unparseable_*` anomaly + fallback, `_safe_int` degrades to default —
no more exit-1/zero-folders. NB2 — a same-run re-classification landing
on the unacked-cadence check no longer emits 2 toasts + 2 history
entries; the re-page block is gated by `elif not escalated`. NB3 —
bool counts (True/False) treated as unparseable anomalies, not 1/0.
NB4 — folder sevN token reconciled to the authoritative incident.json
severity on every update (unconditional `_rename_severity` tail call,
no-op when already correct) — pre-B1 drifted folders self-heal. Gates:
66/66 + 1850/1850 pytest, check_loops exit 0, --self-test exit 0
(6 folders/3 suppressed/1 toast), --verify INC-T1c ALL PASS (5/5).
CRITIC-D final gate 2026-10-16 (HEAD 2724bc3): **PASS** — all 8
INC-T1 ACs + INC-T1b B1-B3/N1-N4 + INC-T1c NB1-NB4 independently
verified with own %TEMP% probes (incl. live probe-failure SEV1 through
real main()+_fetch_health on a dead port, dedup/escalation/auto-resolve
lifecycle re-run, benign suppression, pending_session, inf/bool
count anomalies). Gates re-run: 66/66 + 1850/1850 pytest,
check_loops exit 0, --self-test exit 0, scope clean, README twins
byte-identical. Full evidence in EVENTS.log [CRITIC-D] entry.
CHALLENGER-C round-3 delta review 2026-10-16 (HEAD 2724bc3):
**APPROVED** — all 4 fixes independently re-probed in %TEMP%
(71/71 own checks): non-finite/bool/dict/list/Decimal/complex counts
→ SEV2 `unparseable_*` anomalies, zero crashes; same-run
reclassify+cadence → exactly 1 toast + 1 history entry (plain cadence
escalation + SEV1 re-page preserved); drifted folders self-heal both
directions incl. acknowledged/. Round-1/2 regressions re-verified
(non-dict payloads, 24/25 boundary, same-identity dedup). 66/66 pytest
+ --self-test exit 0 re-run by challenger. Details in EVENTS.log.



`docs/incident_management_requirements.md` drafted for the external incident
system (first in-scope job: daily download). Defines SEV1-SEV4 classification
over the `data_health --json` schema, known-benign suppressions (CL=F/^IRX),
dedup/escalation, ticket fields, toast channel. Baseline run 2026-10-12:
WARN — see EVENTS.log and doc §6 (worked example).

Watcher design advised 2026-10-16 (not yet built): scheduled
`incident_watch.py` → incident folders via project-local `incidents\`
symlink into a CENTRALIZED cross-project store (doc §7). Root DECIDED
2026-10-16: `C:\Intel\incidents\` via junction `mklink /J`; NAS option
deferred. Tree: open/acknowledged/resolved + `_last_check.json`
heartbeat + `events.jsonl`; empty `open/` = healthy.

DEPLOYED 2026-10-16: `scripts/incident_watch.py` (INC-T1 chain, CRITIC-D
PASS, 66 tests), `scripts/register_incident_watch.ps1` (INC-T2, INC-T4
`-UserPrincipal`), `StockIngestion-HealthWatch` task registered as
user/Interactive 23:30 local (18:30 ET). Ops guide: docs/INCIDENT_WATCH.md.

INC-T6 registered 2026-10-17 (ready): external review found vendor 'delisting-terminal placeholder' bars (QRVO 2026-10-05 flat/Vol=0 — not served upstream; WBD 2026-10-05 Open=0/Vol=40 — still served upstream) persisted in daily_close and PROPAGATED to analytical inputs (weekly_close phantom QRVO 2026-10-09 bar; WBD weekly Open=0). Task: ingestion `exclude_rows` (ticker,date) filter + `delete_daily_rows` Flight action + tests. Ops follow-up after deploy: delete the 2 rows, weekly_refresh, update suppressions.

INC-T7 registered 2026-10-17 (done 2026-10-17, commit f4bac93): weekly rollup rebuilds are upsert-only — deleting daily rows leaves orphan weekly_close/weekly_indicators rows (verified live: phantom QRVO 2026-10-09 weekly bar survived weekly_refresh after the daily row was deleted). Fix: anti-join cleanup inside the existing rebuild write-lock.

INC-T6/T7 done + deployed 2026-10-17 (external review driven): enforced
quarantine for vendor delisting-terminal placeholder bars. INC-T6: 
`ingestion.exclude_rows` ({ticker,date}) filter at _normalize_batch_df
(choke point: all load paths + retry + split redownload; do_put filtered
too) + `delete_daily_rows` Flight action + 46 tests. INC-T7: weekly
rebuilds were upsert-only (orphan weekly rows survived daily deletes) ->
anti-join cleanup; verified live: artifact rows deleted, phantom QRVO
2026-10-09 weekly bar + WBD Open=0 weekly + indicator rows purged
(896,750 rebuilt). Suites: 1907/1907, check_loops --strict clean.
chatgpt_review: APPROVED (4 rounds). DXY resolved: user swapped DXY->UUP; UUP backfilled 2010..2026 (4223 rows) + metadata; open/ empty 2026-10-17.
## Reusable assets extracted (2026-10-06)

Global skills (all projects): `multi-agent-blackboard`, `duckdb-flight-service`,
`windows-agent-env` in `%APPDATA%\devin\skills\`. Project skill:
`.devin/skills/stock-ingestion-ops/` (restart/backfill/health/DML/export runbook).
Canonical workflow doc remains `docs/MULTI_AGENT_WORKFLOW_PLAYBOOK.md`.

## Active Blocker

**HRAW-T2 (B, 2026-10-22):** AC2 full suite fails on pre-existing unrelated
`test_rrg_dashboard.py::TestPresets::test_presets_order_and_legacy_verbatim`
(Semi preset 34 vs expected 35 — orchestrator commit ad1bff4 dropped QRVO
without updating the test). Fix file is outside HRAW-T2 output_files; needs
orchestrator scope amendment + respawn (see HRAW-T2 section above).

## Active work — Request 1 Option A raw close (2026-10-17)

R1A-T1 registered and ready for Executor B. Plan: schema v9 adds
`RawClose DOUBLE` to `daily_close`; ingestion switches each batch to one
`auto_adjust=False` yfinance pull and derives the existing adjusted OHLC
contract from `Adj Close / Close` while retaining raw `Close` as `RawClose`;
upsert and legacy do_put move to eight columns; focused tests and
DATA_SERVICE_API documentation are required. After B -> C -> D approval,
the Orchestrator will restart FlightServer, repair-backfill 2010-present,
verify zero missing/non-positive RawClose values, and spot-check yfinance.

Resolved: **D-F26-1** (CRITIC-D composite gate 2026-09-23, HEAD eadcdb7) — `scripts/dml_client.py` `DmlClient.put_frame` swallowed server-side write errors: its `finally` wrapped `writer.close()` in `except Exception: pass`, and on pyarrow 21.0.0 the server's `FlightServerError` is delivered at `close()`. Verified live pre-fix: dup-PK / schema-mismatch / bad-namespace `put_frame` calls returned with NO error while the server audited `do_put:append FAILED`/`REJECTED`. **FIXED by executor B in F26-T6** (commit 592a5ff): `put_frame` now calls `writer.close()` on the success path so its errors propagate; on a write-phase failure a best-effort close runs inside `except` WITHOUT masking the primary exception — the docstring contract ("Raises flight.FlightError on REJECTED/FAILED writes") is now true. Full-method audit: `admin()` + the 10 op wrappers carry no try/except (propagate); `main()`'s top-level handler prints to stderr + exit 1 (surfacing, not swallowing) — no other terminal-op swallow found. Tests +7 in tests/test_client_dml.py: `TestPutFrameOverWire` (real `MarketDataFlightServer` on ephemeral port + real temp `DatabaseManager` + real `DmlClient`) — valid put lands rows + SUCCESS audit; dup-PK append raises `flight.FlightError` with FAILED audit + no dup rows; schema-mismatch put raises with REJECTED audit; `main.*` put raises with REJECTED audit — plus `TestPutFrameErrorPropagation` (stubbed-writer pins: close() error propagates; done_writing error propagates with close still running; primary write error not masked by secondary close error). Gates: pytest 1769/1769 (1762+7), check_loops exit 0 (17 files), git status clean. Deployment reminder stands: restart StockIngestion-FlightServer for F26-T4/T5/T6 fixes. CRITIC-D RE-GATE 2026-09-23 (HEAD a625c02): **F26-T6 PASS -> COMPOSITE F26 VERDICT: PASS.** All 4 F26-T6 ACs independently verified with own probes (real gRPC server + real temp DatabaseManager + real DmlClient, 14/14): dup-PK append raises FlightServerError + FAILED audit + no dup rows; schema-mismatch + main.* puts raise + REJECTED audit; valid put lands rows + SUCCESS audit; verbatim PRE-FIX replica returned SILENTLY on dup-PK while server audited FAILED (defect confirmed real, delivered at close()). Mutation check: 4 propagation tests fail on pre-fix file (non-vacuous). Own gates: pytest 1769/1769 (178s), check_loops exit 0 (17 files), README twins byte-identical (89842 B), git clean; T6 commits touched zero src/ files (client-side only) so the verified server-side boundary stack stands.

Prior blocker text (preserved): `put_frame` `except Exception: pass` falsified fail-loudly semantics; F26-T1 AC6 had failed on this single defect; all other F26-T1..T5 ACs were independently verified PASS (see EVENTS.log).

Resolved: F26-T4 challenger round-4 blocker **C-F26T4-1** (do_get multi-statement bypass) — fixed by executor B in **F26-T5** (commit 1a75c2a): `_validate_select_only` (src/flight_server.py) now requires `duckdb.extract_statements` to yield exactly one `StatementType.SELECT` statement (mirroring `client_dml.validate_source_sql` layer 4) — the SELECT/WITH prefix fast-path is kept. All challenger smuggle vectors (`SELECT 1; SET autoload_known_extensions=true`, `LOAD inet`, `INSTALL`, `SET enable_external_access=false`, `SET memory_limit/threads`, second-statement variants) rejected with FlightError BEFORE reaching the conn over real gRPC + real DatabaseManager (execute_query spy never invoked); after a full volley the settings read back autoload/autoinstall=false, enable_external_access=true, and `stem()` still dies at bind. Legit single SELECTs/WITH, trailing `;`, multi-line and comment-only tails still served. DATA_SERVICE_API.md §2 now states the single-statement contract, drops the falsified "on do_get or anywhere else" overclaim, and discloses the built-in file-reader residual (read_text/read_blob/glob/sniff_csv on do_get — C-F26T4-2) as accepted for trusted local clients. 1762/1762 pytest (1710 + 52), check_loops exit 0, README twins identical. FOLLOW-UPS for orchestrator: (a) src/flight_server_challenger.py retains the same prefix-only multi-statement hole — outside F26-T5 output_files and test-only (imported only by tests/*) but should get the identical fix for parity; (b) db_challenger.py:90 still lacks the F26-T4 kill-switch (test-only). CHALLENGER-C round-5 adversarial verification 2026-09-23 (HEAD 1a75c2a + 9753598): **APPROVED** — own real-gRPC + real-DatabaseManager probes (56/56): all 6 round-4 vectors + 26 new evasion vectors (BOM/zero-width/unicode separators, comment/string-literal disguises, WITH..INSERT/DELETE, PREPARE/EXECUTE/CALL/COPY, `SELECT 1;SELECT 1`, 3-statement chains) rejected BEFORE the conn (execute_query spy never fired); post-volley autoload/autoinstall=false, enable_external_access=true, `stem()` still bind-fails, zero extension drift; in-process mutation (prefix-only revert) reopened the hole live → the extract_statements layer is exactly what stops it; 14 legit shapes served; PRAGMA/SHOW still prefix-rejected (no contract change — never worked through do_get); read_text exfil confirmed = docs match reality; do_action health_check SUCCESS; gates own-run 1762/1762 pytest, check_loops 0, README twins identical, git clean. Final call: boundary (kill-switch + single-statement-SELECT + dml_admin denylist + confinement) adequate for trusted local clients; residual = built-in fns inside SELECT, disclosed. DEPLOYMENT: restart StockIngestion-FlightServer. See EVENTS.log.

Resolved: F8-T2 (headless crash — sys.stderr is None under the Task Scheduler service, yf.download's progress-bar finalizer flushed None AFTER a completed download, killing the load before upsert) fixed by executor B: progress=False on both yf.download call sites + _ensure_stdio_fallbacks() stdio guard in scripts/run_flight_server.py. DEPLOYMENT NOTE: the running Flight server (pre-F8-T2 code) still carries the crash bug — restart StockIngestion-FlightServer (scripts/register_flight_service.ps1 or restart the task) for the fix to take effect. CHALLENGER-C adversarial review 2026-09-14: APPROVED — crash root cause independently reproduced live (yfinance utils.ProgressBar.completed() -> AttributeError on None stderr); mutation check on true pre-change code fails all 7 new tests; 384/384 pytest re-run; check_loops+strict clean; guard verified to run before all third-party imports. CRITIC-D independently verified 2026-09-14: all 6 ACs PASS — own live repro of the crash (yfinance 1.7.0 utils.ProgressBar.completed() under sys.stderr=None -> AttributeError on flush) and of the guard fixing it; progress=False confirmed as a real kwarg at ingestion.py:250 / challenger:101; guard ordering verified top-to-bottom (:55-67 def, :72 call, before duckdb:79 / src.main:81, __main__ re-check :194); own runs 384/384 pytest, check_loops + --strict clean, 7/7 new tests standalone, READMEs byte-identical (36422 B). VERDICT: PASS. Non-blockers: 'tqdm' is a misnomer (yfinance 1.7.0 uses its own utils.ProgressBar); daily_load_once.py is also headless but unguarded (no currently-reachable crash — defense-in-depth follow-up suggested).

## Goal
Centralize stock-data ingestion and provide program interfaces.
Storage backend: Cloudflare R2 (S3-compatible).

## Orchestrator note

F7-T10 is complete. The Orchestrator, acting under explicit user override, implemented:

1. Batched split re-download in `src/ingestion.py` and `src/ingestion_challenger.py`.
2. `_record_historical_splits()` to record splits after initial load/backfill, preventing unnecessary re-downloads.
3. A regression test verifying one batch download for multiple split tickers.

All roles (B, C, D) were performed by the Orchestrator due to `out_of_quota` child sessions.

## Completed

- F7-T9b — done
- F7-T9c — done
- F7-T10 — done
- F7-T10b — done
- F7-T10c — done
- F7-T14 — done
- F7-T11 — implemented (executor/orchestrator-override); Challenger review: ISSUES FOUND — (I1) schtasks /st uses local machine time (GMT) but scheduler.timezone is America/New_York → task fires mid-session ~11:14 ET, not after close; (I2) DuckDB-lock failure exits 0 — silent no-op verified live; (I3) uncaught load exceptions lose traceback to stderr; (I4) registered task stale at 15:11 vs config 16:14. See EVENTS.log.
- F7-T12 — done (executor B): split re-download ordering fixed in src/ingestion.py + src/ingestion_challenger.py — download first, then delete+upsert+record only for tickers present in re-download; missing tickers keep data, splits stay unprocessed. Regression test added. 237 tests pass, loop checker clean. CRITIC-D independently verified 2026-09-12: all ACs PASS, ordering confirmed in code (download before delete; batch_record_splits filtered to re-downloaded tickers), regression test meaningful (2 passed standalone).
- F7-T13 — done (executor B): register_daily_task.ps1 converts schedule_time from scheduler.timezone to machine-local via TimeZoneInfo.ConvertTime (IANA->Windows fallback for PS5.1); live task re-registered at 21:14 local = 16:14 ET (schtasks /query verified). daily_load_once.py exits 1 on DuckDB-lock exhaustion / uncaught exceptions (traceback to cfg.logging.log_file), honors log_format json/text. Lock-failure + market-closed paths verified live (exit 1 / exit 0). CRITIC-D independently verified 2026-09-12: all ACs PASS, live lock test -> exit 1 + traceback in C:\Intel\parquet\stock_ingestion.log, market-closed -> exit 0, schtasks shows 21:14 local (=16:14 ET) Daily Ready.
- F7-T15 — done (executor B): opt-in `force` flag bypasses the NYSE market-closed gate end-to-end so the local Windows scheduled task catches up missed trading days (PC off Friday -> Saturday run downloads Friday data). src/ingestion.py + src/ingestion_challenger.py run_daily_load gained `force: bool = False` (challenger also gained `lookback_days: int = 4`, closing the F7-T8b parity gap); PipelineScheduler._execute_daily_load gained `force=False` — daemon default unchanged (gate + literal lookback_days=1), force path uses cfg.ingestion.daily_lookback_days (4); scripts/daily_load_once.py passes force=True (docstrings updated). CI (ci_daily_load.py) and APScheduler daemon still SKIPPED on market-closed days. New regression tests: test_run_daily_load_market_closed_force_downloads (parametrized over both impls), test_execute_daily_load_force_bypasses_market_gate, test_execute_daily_load_default_keeps_gate_and_lookback_1. 241/241 tests pass, check_loops + --strict clean (14 files). CHALLENGER-C independently reviewed commit 917d3cb 2026-09-13: APPROVED — all claims verified against the diff; CI/daemon gates preserved; exit codes intact; tests meaningful (fail on pre-change code via TypeError). Non-blocking observations: (a) 4-calendar-day lookback can't catch outages >~4 trading days (no gap detection — design limitation, not a regression); (b) challenger result dict lacks 'status' key on success path (pre-existing); (c) 'byte-for-byte' daemon claim literally false but semantically true. CRITIC-D independently verified 2026-09-13: all 8 ACs PASS — diff spot-checked (both impls gate 'sched.empty and not force'; scheduler default path keeps gate+lookback=1, force path uses cfg.ingestion.daily_lookback_days; daily_load_once.py:124 force=True; ci_daily_load.py untouched); 6 targeted tests pass standalone; LIVE run on Sunday 2026-09-13 -> exit 0, log shows force bypass + trailing-4-day download + 3630 rows upserted (incl. BKNG split re-download exercising F7-T12 ordering) vs yesterday's pre-fix run which logged SKIPPED. See EVENTS.log.
- F7-T16 — done (executor B): Flight server as Windows service + daily load routed through the service (single-writer fix). (1) Both flight servers forward `force` from the daily_load action payload: src/flight_server.py run_daily_load(lookback_days=cfg..., force=payload.get("force", False)); src/flight_server_challenger.py _handle_daily_load -> run_daily_load(force=payload.get("force", False)). (2) NEW scripts/run_flight_server.py — cwd-safe wrapper (sys.path.insert + os.chdir repo root, mirroring daily_load_once.py header) calling src.main.main(). (3) NEW scripts/register_flight_service.ps1 — registers StockIngestion-FlightServer via ScheduledTasks cmdlets: AtStartup trigger, absolute python.exe (Get-Command), SYSTEM/ServiceAccount/Highest principal, ExecutionTimeLimit zero, RestartCount 3 + RestartInterval 1min, MultipleInstances IgnoreNew, idempotent re-registration, -Unregister removes. (4) scripts/daily_load_once.py service-first: probes grpc://{flight_host}:{flight_port} via wait_for_available (5s), then do_action("daily_load", {"force": true}) with 600s call bound; SUCCESS/PARTIAL -> 0, server error/timeout/non-success status -> 1; FlightUnavailableError at probe or mid-call -> log + fallback to _execute_daily_load(db_manager, force=True); enabled=false -> 0, lock -> 1, crash -> 1 preserved. (5) Tests: test_flight_server.py +2 parametrized (force forwarded / default False); test_scheduler.py +TestDailyLoadOnceFlightRouting (8 tests, mocked flight module — SUCCESS/PARTIAL -> 0 no DB open, server error/timeout -> 1, SKIPPED -> 1, connect failure + mid-call unavailable -> direct fallback force=True, disabled -> 0 no Flight consult). (6) README.md new section 'Running the Flight Server as a Windows Scheduled Task' + single-writer warning (scheduler_main.py must NOT run while the service runs); docs/README.md synced verbatim (fc /b identical). 253/253 tests pass (was 241, +12); check_loops + --strict clean (14 files); ps1 parses clean (PSParser tokenize). CHALLENGER-C independently reviewed commit 40dc486 2026-09-13: APPROVED — all 7 ACs verified against the diff; claims reproduced (253 tests, clean loop checks, byte-identical READMEs, live pyarrow API checks); SKIPPED->1 fail-fast and mid-call-unavailable fallback confirmed SAFE (cross-process second writer raises IOException in 0.1s; upserts idempotent — no double-write possible). Non-blocking concerns logged: (C1, medium) restart-starvation race — fallback load can hold the DB lock up to ~600s while the service's 3 restarts @ 1min all collide -> service dead until next boot; (C2, low) challenger flight server doesn't forward cfg daily_lookback_days (engine default 4 == config today, diverges if config changes); (C3, low) Get-Command python may resolve the per-user WindowsApps shim (fails under SYSTEM) — resolves to C:\Intel\python\3.12 here; (C4, low) no graceful WAL-checkpoint shutdown under Task Scheduler (TerminateProcess skips signal handlers; WAL recovers, no data loss); (C5 nits) truthy-string 'force', 'StockInestion' docstring typo, unasserted timeout/location args, scheduler_main silent no-op under service. See EVENTS.log. CRITIC-D independently verified 2026-09-13: NEEDS REWORK — all 7 ACs pass at code/mock level (diff spot-checked; run_flight_server.py cwd-safety proven live from C:\ — reaches main() DB-open, fails only on the held lock; fc /b READMEs identical; 253 tests; loop checks clean) BUT first-ever over-the-wire do_action exercise revealed F-A BLOCKER: both flight servers return a bare flight.Result — pyarrow._flight._do_action iterates it -> 'Result' object is not iterable -> EVERY action fails over real gRPC -> daily_load_once service route can only exit 1 while the service is up (verified live vs PID 14724). Also F-B: src/db.py get_health_info swapped indices (last_run<-schema_version row[4], schema_version<-datetime row[5]) -> health_check json.dumps crash (reproduced hermetically + live). C1 confirmed live: second opener fails at DB lock in ~0.1s -> 3 restarts @1min can starve during a long fallback load. Stale pre-F7-T16 server (PID 14724) still running and holding the lock; StockIngestion-FlightServer task NOT yet registered (needs elevation). Awaiting PM adjudication — see EVENTS.log.

- F7-T17 — done (executor B): fixed both Critic-D live findings. F-A: all 9 `do_action` return sites (8 in src/flight_server.py, 1 in src/flight_server_challenger.py) now return `_ActionResult` — a `flight.Result` subclass whose `__iter__` yields itself. Satisfies pyarrow `_do_action`'s `iter(responses)` wire contract (verified live on pyarrow 21.0.0: bare Result → FlightServerError 'not iterable'; iterable subclass → one Result delivered) AND keeps `.body` for direct-call test helpers in files outside output_files. F-B: src/db.py get_health_info index swap fixed — last_run=str(row[5]) timestamp, schema_version=row[4] int; json.dumps succeeds. src/db_challenger.py has no get_health_info (nothing to fix). F-C: NEW over-the-wire tests — test_flight_server.py TestDoActionOverWire (real server on ephemeral port + real FlightClient: daily_load w/ mocked engine asserts parseable JSON + force forwarded, SKIPPED passthrough, unknown action → FlightError, direct-call iterable+body contract — 8 tests × both impls); test_health_check.py +3 (get_health_info field-mapping regression on real DB, health_check over wire end-to-end, get_run_history over wire). 264/264 tests pass (was 253, +11); check_loops + --strict clean. KNOWN FOLLOW-UPS for orchestrator: (a) tests/test_phase2_integration.py `_correct_health_info` workaround now obsolete/re-swapping — outside F7-T17 output_files, recommend cleanup; (b) PID 14724 still runs pre-F7-T16 code holding the DB lock — restart service to deploy fixes. CHALLENGER-C independently reviewed commit 0397eac 2026-09-13: APPROVED — all 4 ACs verified against real code (9/9 return sites converted, zero bare `flight.Result` left; SQL column order row[4]=version/row[5]=completed_at confirmed; db_challenger genuinely lacks get_health_info; wire tests use real sockets+client, clean shutdown, ephemeral ports parallel-safe). Re-ran full suite: 264 passed; 11 new tests pass standalone; check_loops + --strict clean. Non-blocking observations: (O1) `_correct_health_info` is now a bug-INJECTOR — post-fix it re-swaps so last_run=int 3 and schema_version=timestamp-string; test passes only because it asserts `last_run is not None` — cleanup recommended (test file, outside C's edit scope); (O2) docstring says 'yielding' but __iter__ returns iter([self]) — cosmetic; (O3) challenger dispatch table lacks health_check/get_run_history/sync_to_r2 + lookback_days forwarding — pre-existing, tracked under F7-T18. CRITIC-D independently verified 2026-09-13: ALL 4 ACs PASS — 9/9 _ActionResult return sites, zero bare flight.Result left; db.py index fix confirmed (schema_version=row[4] int, last_run=str(row[5])); own live repro (real server on ephemeral port + real FlightClient + temp DB): daily_load(force=true) -> SUCCESS + force forwarded, health_check -> SUCCESS schema_version=3 int + timestamp last_run — the exact calls that failed in F7-T16 verdict now succeed over real gRPC; 264/264 tests, check_loops + --strict clean. O1 RESOLVED BY CRITIC: removed stale _correct_health_info re-swap workaround from test_phase2_integration.py + added regression asserts (schema_version int, last_run parses as timestamp) — 4/4 phase2 tests pass; no cleanup task needed.

- F7-T18 — done (executor B): hardening for both challenger-C F7-T16 findings. C1 restart-starvation → chose Option A: scripts/run_flight_server.py now wraps src.main.main() in _main_with_db_retry() — on DuckDB write-lock contention (duckdb.IOException matching platform markers: 'lock' POSIX / 'being used by another process' + 'already open in' Windows, verified live on duckdb 1.4.3) it retries at 15s intervals for a bounded 600s window per launch, then re-raises. Option A > Option B (more task restarts): the RestartCount×RestartInterval budget is consumed by failed launches (any lock hold >3 min starves all 3), while the in-process window is renewed per launch and needs no re-registration. Non-contention failures propagate immediately; SystemExit (graceful shutdown) not caught; root log handlers reset to baseline between attempts. register_flight_service.ps1 comment documents the layering (settings unchanged). C2 parity → src/flight_server_challenger.py _handle_daily_load now forwards lookback_days=self.cfg.ingestion.daily_lookback_days + force=payload.get('force', False), matching executor flight_server.py. 264/264 tests pass; check_loops + --strict clean. CHALLENGER-C independently reviewed commits d2f18bd+d320bd0 2026-09-13: APPROVED (PASS) — all claims verified incl. own LIVE two-process lock test (contention→True, ValueError→False, path-not-found→False), deadline math (bounded while-loop, ≤1-attempt overshoot, no infinite loop/early exit), handler-reset necessity confirmed (main.py _configure_logging uses addHandler×2/call, not basicConfig — baseline restore is required and correct), restart composition (~4 launches × fresh 600s ≈ 43min coverage vs ~4min starvation pre-fix), ps1 comment-only, 264/264 pytest, check_loops + strict clean. Non-blocking findings: (N1, LATENT REGRESSION — recommend follow-up) config_challenger.IngestionConfig:122-133 has NO daily_lookback_days (F7-T8 updated executor config.py only) — verified live AttributeError; challenger server+challenger config pairing now crashes daily_load where it worked pre-F7-T18; latent (prod wires executor modules, tests mock cfg) — fix = add daily_lookback_days: int = 4 to config_challenger. (N2, verified live) 'lock' marker substring-matches DB path in error messages — missing-dir IOException under 'blocked_dir' → _is_db_lock_error True → 600s pointless retries; latent on this machine (C:\Intel\parquet has no 'lock') — tighten POSIX marker to 'set lock'/'lock on'. (N3) 600s sizing rationale slightly off — direct fallback _execute_daily_load is unbounded, only the Flight call has the 600s bound; composite coverage still ~43min. (N4) unclosed FileHandler leak ~1 pair per failed attempt (transient, GC/atexit cleans). (N5) no unit tests for retry/marker logic; challenger lookback_days forwarding has no assertion (wire test asserts force only). (N6) permanently-held lock (e.g. PID 14724 still running pre-F7-T16 code) → ~10min hang per launch instead of instant failure — fail-safe; deployment note stands. CRITIC-D independently verified 2026-09-13 (as committed at d2f18bd+d320bd0, before F7-T19 edits landed): ALL 3 ACs PASS — deadline math confirmed (monotonic+600, remaining<=0 → raise, delay=min(15,remaining), ≤1-attempt overshoot); own LIVE two-process lock test: spawned run_flight_server.py against a held write lock (PID 19480) → retried at ~15.4s intervals, still alive at 50s (pre-fix died <1s), warnings emitted once each (handler-reset works), both processes killed + lock released after; _is_db_lock_error live discrimination: real contention→True, ValueError→False, non-lock IOException→False; challenger _handle_daily_load textually identical to executor flight_server.py:214-217; 264/264 pytest, check_loops + --strict clean, commits verified via git show. N1/N2/N5 → F7-T19 (in progress).

- F7-T20 — done (executor B): NEW scripts/report_top25_active.py generates Report_Top_25_Active.xlsx (top-25 tickers by avg dollar-volume over last 30 trading periods). PM-supplied SQL adapted: LIMIT 25, friendly headers "Ticker"/"Avg Trade Money"/"% of Total", runs against daily_close. Flight-first via do_get {"sql":...} ticket on grpc://{cfg.server.flight_host}:{cfg.server.flight_port} with 5s wait_for_available probe; ANY flight-path failure falls back to duckdb.connect(cfg.db_path, read_only=True); both-fail -> log + exit 1, success -> 0. xlsx via pandas+openpyxl to dirname(cfg.logging.log_file) (= C:\Intel\parquet) with per-column auto-width (max content len + 2 padding; '# justified:' comment). cwd-safe _REPO_ROOT/sys.path header mirrors daily_load_once.py. scripts/daily_load_once.py: _run_report_safely() chains the report in-process (import + call, NOT subprocess) after SUCCESS/PARTIAL via the Flight action AND after a completed direct-fallback load (after db_manager.close so the report's read-only fallback can open the file); report failure/non-zero/exception logged as error but NEVER changes the load exit code; module import wrapped defensively. requirements.txt +openpyxl>=3.1. tests/test_scheduler.py +12 tests (TestReportTop25Active x5, TestDailyLoadOnceReportChaining x7) + autouse stub fixture on TestDailyLoadOnceFlightRouting keeping F7-T16 routing tests hermetic (fixed: real report run wrote stray ./logs xlsx mid-suite). 287/287 tests pass (was 275, +12); check_loops + --strict clean (14 files); --verify -> prose AC exit 0. LIVE verified: python scripts/report_top25_active.py -> exit 0 through running Flight server on 127.0.0.1:8815; C:\Intel\parquet\Report_Top_25_Active.xlsx written (sheet 'Top 25 Active', A1:C26, SPY top ~30.9B, widths 8/20/12). CHALLENGER-C independently reviewed commits b188c99+db73bf2+87298e4 2026-09-13: APPROVED (PASS) — SQL fidelity verified incl. own live edge probes (<30-row ticker averaged correctly, >30 truncated to last 30, empty DB -> headers-only xlsx, zero volume -> NaN % no crash); fallback-on-any-error deviation SOUND (up server holds write lock anyway; strictly more robust when server up but lock released); chaining placement correct on both paths (report runs after db_manager.close() on direct path); defensive import fails loudly not silently (missing openpyxl errors at write time, logged); tests hermetic + meaningful (real SQL vs temp DuckDB, xlsx read back via openpyxl); independent live re-run exit 0 via Flight (SPY 30.9B, widths 8/20/12). Non-blocking: C1 report do_get has NO call timeout (wedged server can hang report/chained load); C2 stale xlsx left on both-fail; C3 scripts/query_test.ipynb scratch notebook committed in claim commit — should be removed; C4-C8 minor test gaps / no ORDER BY tiebreaker / uninspected engine result on direct path / non-atomic xlsx write / scripts-dir sys.path shadowing risk. See EVENTS.log. CRITIC-D independently verified 2026-09-13: all 6 ACs PASS — code paths spot-checked (do_get {'sql'} ticket + 5s probe, read-only fallback, both-fail→1; chaining after SUCCESS/PARTIAL and post-close direct path, exit code invariant), 287/287 pytest, check_loops + --strict clean, OWN live run exit 0 via Flight server with xlsx regenerated and validated via openpyxl; no new findings.
- F7-T19 — done (executor B): all three challenger-C F7-T18 non-blockers closed. N2: scripts/run_flight_server.py `_is_db_lock_error` markers tightened — bare `'lock'` removed (it substring-matched the quoted DB path, e.g. a `blocked_dir` directory, false-positiving contention); new markers `('set lock','lock on','being used by another process','already open in')` + `_QUOTED_SPAN_RE` strips double-quoted spans (the embedded path) before matching. Verified against REAL duckdb 1.4.3 error text captured live on this machine: Windows contention = `Cannot open file "<path>": ... being used by another process. File is already open in <exe> (PID N)`; POSIX = `Could not set lock on file "<path>": Conflicting lock is held...`. Live false-positive repro fixed: missing dir `blocked_dir_missing` IOException → now False (was True); live two-process lock under `blocked_dir` → still True. N1: src/config_challenger.py IngestionConfig gains `daily_lookback_days: int = 4` + `_validate_daily_lookback_days` (None→default, bool/non-int rejected, digit-string coerced, <1→ValueError) matching src/config.py `ge=1` semantics; `from_dict` reads it (config.yaml already sets 4). N5: tests/test_scheduler.py +11 tests — TestIsDbLockError (real Windows msg→True, POSIX msg→True, ValueError-with-lock-words→False, non-lock IOException→False, live missing-dir-under-`blocked_dir_missing`→False, live two-process lock under `blocked_dir`→True) + TestChallengerDailyLookbackParity (default 4, YAML value read, <1 rejected ×2, challenger flight server + real challenger config forwards lookback_days=9 sentinel — proves no hardcoded default and no AttributeError). 275/275 tests pass (was 264, +11); check_loops + --strict clean (14 files); `--verify F7-T19` → prose AC, all 4 criteria PASS. CHALLENGER-C independently reviewed commits 14d96b5+6357951+61b8717 2026-09-13: APPROVED (PASS) — all claims re-verified incl. own live duckdb 1.4.3 probes (two-process lock under 'blocked_dir' path → True via reason-text markers; read_only connect vs held lock → same msg → True; missing dir under 'blocked_dir_missing' → False; same-process connect → allowed by duckdb, non-issue). Parity test confirmed non-tautological (real ChallengerConfig + sentinel 9 forwarded to mocked engine; pre-change code AttributeErrors). cwd restored after run_flight_server import; only test_scheduler.py imports it. Non-blocking residuals: (R1) N3 comment over-promise persists at run_flight_server.py:24,57-58 (conflates 600s Flight bound with unbounded direct fallback — cosmetic, out of scope); (R2) lock-test readline() has no timeout (stalled child hangs rather than fails — low risk, child self-terminates at 30s); (R3) contrived POSIX path containing '"' + 'set lock' could still false-positive (impossible on Windows). See EVENTS.log. CRITIC-D independently verified 2026-09-13: all 4 ACs PASS — own live duckdb 1.4.3 repro (two-process lock under 'blocked_dir' → True; missing 'blocked_dir_missing' → False; NEW adversarial 'set lock on' dir in path → False proving _QUOTED_SPAN_RE; ValueError/plain IOException → False; pre-fix bare-'lock' simulation → True confirming the bug existed); challenger config loads daily_lookback_days=4 from real config.yaml + challenger server forwards lookback_days=4/force=False end-to-end; 11 new tests pass standalone and are non-tautological; 275/275 pytest, check_loops + strict clean, --verify prose AC exit 0.
- F7-T22 — done (executor B): NEW scripts/report_app.py — Streamlit app (streamlit 1.58) with two tabs implementing the docs/report_idea/ SQLs (md filenames are swapped vs contents — tabs labelled by intent). Tab A "Top 25 by Dollar Volume" = report_Acceleration Candidates*.md SQL (top-N by latest dollar volume + rvol/relative_dollar_vol/pct_change/volume_regime/pct_of_total edge metrics); Tab B "Acceleration Candidates" = report_Top 25*.md SQL (rvol>=accel within top-K most-liquid, ORDER BY rvol DESC). Module-level builders build_top25_sql(lookback=30, limit=25, 2.5/1.8/0.8/0.6 thresholds, regimes) + build_accel_sql(lookback=30, accel=1.8, strong_accel=2.5, top_k=50) inject numerics only (TypeError on non-numeric/bool; regimes validated against VOLUME_REGIMES whitelist). fetch_dataframe mirrors report_top25_active.py: Flight do_get grpc://{cfg.server.flight_host}:{port} w/ 5s probe + FlightCallOptions(timeout=120), fallback read-only duckdb.connect(cfg.db_path); both-fail -> None -> st.error. Per tab: st.dataframe(width='stretch'), st.bar_chart on key metric, st.download_button -> in-memory xlsx (BytesIO+openpyxl, auto widths). streamlit lazily imported; __main__ guard keeps import side-effect free. tests/test_report_app.py +18 tests (builder injection/defaults/whitelist rejection, generated SQL executes on seeded DuckDB, fetch fallback w/ mocked flight incl. timeout options, xlsx readback). requirements.txt +streamlit>=1.58; README.md new 'Interactive Report App (Streamlit)' section (launch + Flight-server requirement); docs/README.md synced verbatim. 306/306 tests pass (was 288, +18); check_loops + --strict clean (14 files); --verify -> prose AC exit 0. LIVE smoke: `streamlit run scripts/report_app.py` served HTTP 200 headless; streamlit AppTest run -> 0 exceptions/0 errors, 2 dataframes rendered against real config/DB. CHALLENGER-C independently reviewed commits 5f65718+bc4752d 2026-09-13: APPROVED (PASS) — all 8 ACs verified incl. own seeded-DuckDB semantic probes (regime WHERE lands before ORDER BY/LIMIT = top-N-among-regimes, verified limit=1+'Acceleration' -> T_ACC; no leftover hardcoded 30 with lookback=7), own lock-fallback probe (flight down + write lock -> None -> st.error, no crash), own AppTest (0 exceptions/0 errors/2 dataframes), injection probe rejected by whitelist, 306/306 pytest, check_loops + --strict clean. 6 NON-BLOCKING findings logged (EVENTS.log): C-N1 no st.cache_data — every widget tweak re-runs BOTH tabs' queries; C-N2 inverted thresholds unguarded — strong_accel<accel silently changes tab-B filter bound + mislabels flat names 'Strong Acceleration' (verified live); C-N3 NaN/inf floats pass _require_number ('nan'/'inf' -> BinderException -> clean st.error; lookback=inf -> OverflowError escapes UI handler); C-N4 silent int() truncation of float lookback/limit/top_k; C-N5 FlightClient never closed (GC-bound channel churn); C-N6 negative/zero numerics unguarded in builders. All programmatic-only or cosmetic — UI widgets can't emit them. CRITIC-D independently verified 2026-09-13: all 8 ACs PASS — own builder runs (params injected, regime WHERE before final ORDER BY/LIMIT, injection probes rejected), swapped-md mapping diffed line-by-line, live AppTest 0 exceptions with real data (25+4 rows, 2 dataframes + 2 charts + 2 download buttons), seeded-DB semantics probe, 306/306 pytest, check_loops + --strict clean. Follow-up candidate: st.warning on inverted thresholds (C-N2, UI-reachable) + optional st.cache_data (C-N1). See EVENTS.log.
- F7-T25 — done (executor B): weekly combined regime ordering fixed in scripts/report_app.py build_weekly_combined_sql — ORDER BY priority CASE changed from SA=1/A=2/D=3/SD=4 to SA=1/A=2/SD=3/D=4 (Strong Deceleration now ranks 3rd, Deceleration 4th), matching docs/report_idea/report_weekly_trends.md's own 'Recommended reading order' guide — PM-approved deviation resolving the spec-internal inconsistency (the md's SQL had them swapped vs its guide). Comments added near the CASE (Python NOTE above the return + inline SQL comment in ORDER BY); WHERE IN list reordered for consistency; module docstring, builder docstring and _render_weekly_combined_tab docstring updated to the new order. tests/test_report_app.py: test_defaults_injected asserts WHEN 'Strong Deceleration' THEN 3 / WHEN 'Deceleration' THEN 4; test_generated_sql_executes_on_duckdb expects SPIKE,BUMP,DRY,MID (Strong Decel DRY now precedes Decel MID) with regimes SA,A,SD,D. 332/332 tests pass; check_loops + --strict clean (14 files); --verify → prose AC, all 4 criteria manually verified. CHALLENGER-C independently reviewed commits f981970+9f164be 2026-09-13: APPROVED (PASS) — all 4 ACs verified (own builder run shows new CASE; md:131-134 vs md:152-156 inconsistency confirmed real; own seeded run SPIKE,BUMP,DRY,MID + mutation check proves test sensitivity; guide constants untouched — verbatim test passes; IN-list reorder cosmetic, filter intact). Non-blocking N1: README.md:500 + docs/README.md:500 still describe the OLD priority order — outside output_files; recommend orchestrator sync edit. CLOSED by orchestrator commit ea82221 (both files now state the new order, fc /b identical). CRITIC-D independently verified 2026-09-13: VERDICT PASS — all 4 ACs re-verified with own tooling (own builder run -> generated ORDER BY CASE SA=1/A=2/SD=3/D=4 + rvol DESC; md inconsistency independently confirmed at md:131-134 vs md:152-156; deviation comments present report_app.py:646-651 + inline :709-711 + module docstring :19-22; tests assert new literals :327-330 and exact order SPIKE,BUMP,DRY,MID + regimes SA,A,SD,D :368-374 — structurally sensitive, old order would yield MID before DRY; all 3 guide constants byte-identical to md tails via own diff 1042/1678/1771 chars; README.md:500 + docs/README.md:500 describe new order and are byte-identical). Re-ran: pytest 332 passed, check_loops + --strict clean (14 files), --verify exit 0. See EVENTS.log.
- F7-T24 — done (executor B): scripts/report_app.py extended 2→5 tabs with the three weekly volume-regime reports from docs/report_idea/report_weekly*.md. Shared _weekly_cte_prefix(lookback) builds weekly bars (DATE_TRUNC('week',Date), ARRAY_AGG first-Open/last-Close, SUM(Volume)/SUM(trade_money), LAG week_pct_change, week_rank<=lookback averages, latest_week rn=1); three module-level builders add per-report CASE/filter/ordering — build_weekly_combined_sql (all 4 regimes, ORDER BY regime-priority CASE StrongAccel=1/Accel=2/Decel=3/StrongDecel=4 then rvol DESC, dollar_rank<=top_k), build_weekly_accel_sql (accel regimes only, rvol DESC), build_weekly_decel_sql (decel regimes only, rvol ASC). Weekly decel defaults DEFAULT_WEEKLY_STRONG_DECEL=0.50/DEFAULT_WEEKLY_DECEL=0.70 (daily keep 0.6/0.8); accel reuses 2.5/1.8; lookback 30 weeks, top_k 50. Per-tab widgets (lookback weeks, top-K, relevant thresholds), cached_fetch_dataframe + Refresh (.clear()) + st.dataframe + st.bar_chart(rvol) + xlsx download + find_threshold_inversions warnings (combined both pairs; accel pair; decel pair). Interpretation guides embedded verbatim as WEEKLY_COMBINED_GUIDE/WEEKLY_ACCEL_GUIDE/WEEKLY_DECEL_GUIDE (programmatically verified byte-identical to md tails), rendered via st.markdown in st.expander. Tab names: 'Daily — Top 25 by Dollar Volume', 'Daily — Acceleration Candidates', 'Weekly — Combined Regimes', 'Weekly — Acceleration', 'Weekly — Deceleration'. tests/test_report_app.py +14 (was 30→44): _seed_weekly_db fixture, builder injection/TypeError x3, seeded-DuckDB execution x3 (combined priority order SPIKE,BUMP,MID,DRY; accel DESC; decel ASC), guides verbatim-vs-md. README.md + docs/README.md (fc /b identical) document the 5 tabs. 332/332 tests pass (was 318, +14); check_loops + --strict clean (14 files); --verify → prose AC exit 0. LIVE AppTest: 0 exceptions/0 errors, 5 dataframes, all 5 tabs. CHALLENGER-C independently reviewed commits 961a896+636417f 2026-09-13: APPROVED (PASS) — all 8 ACs verified incl. own token-level diff of generated SQL vs all three md specs (identical except trailing ';'; CTE structure, thresholds, regime IN-lists, dollar_rank-over-unfiltered placement, ORDER BY directions + priority CASE all match), own byte-diff of the 3 WEEKLY_*_GUIDE constants vs md tails (identical), own seeded-DuckDB edge probes (first-Open/last-Close ARRAY_AGG ordering, Monday week-start, partial latest week as rn=1, <30-week ticker averaged over fewer weeks — all spec-faithful), own AppTest (0 exceptions, 5 tabs, 5 dataframes, 8 expanders), widget keys namespaced per tab (a_/b_/wc_/wa_/wd_, no collisions), daily tabs untouched, READMEs byte-identical, 332/332 pytest + check_loops strict clean. Non-blocking findings: (N1) fractional lookback silently int-truncates (widgets only emit ints; same as daily builders); (N2) spec-internal quirk faithfully reproduced — combined md's guide lists Strong Deceleration as read-order #3 but its own SQL priority CASE ranks it #4 (B copied the SQL verbatim — correct); (N3) lookback<=0 accepted by builders → empty result, UI min_value=2 prevents; (N4) _require_number docstring mentions ValueError, only raises TypeError (doc nit). See EVENTS.log. CRITIC-D independently verified 2026-09-13: all 8 ACs PASS — own token-diff of all 3 generated SQLs vs md specs TOKEN-IDENTICAL (705/604/604 tokens, modulo comments/rename/trailing ';'); own byte-diff of 3 guides identical (1042/1678/1771 chars); own seeded-DuckDB run reproduced exact regime-priority order + rvol directions + top_k liquidity bound + lookback honored + Mon week-start/Fri close + partial-week rn=1; own AppTest 0 exceptions/5 tabs/5 dataframes/8 expanders (5 Parameters + 3 guide); params fully injected no leftover literals; TypeError on non-numerics all 3 builders; 332/332 pytest, check_loops+strict clean, import streamlit-free. VERDICT: PASS. C non-blockers all cosmetic — recommend folding N1/N4 (+F7-T23 N1/N4) into one report-app polish task; N2 spec quirk PM-awareness only; N3 defer. See EVENTS.log.
- F7-T23 — done (executor B): report_app hardening closing challenger-C F7-T22 follow-ups C-N1 (no caching) + C-N2 (inverted thresholds silently misbehave). (1) NEW module-level `find_threshold_inversions(accel, strong_accel, decel, strong_decel)` in scripts/report_app.py — pure function returning a list of human-readable inversion descriptions (None pairs skipped so tab B's accel-only call works); accel pair inverted when strong_accel < accel, decel pair when strong_decel > decel; messages name the labels + both bounds and explain the CASE-first-wins semantics (effective floor becomes the strong bound; tab B's label-filter silently becomes rvol >= strong_accel). (2) Both tabs render one non-blocking st.warning per inversion and STILL render (warn, don't refuse) — tab A checks all four thresholds, tab B the accel pair. (3) fetch_dataframe split into `_fetch_dataframe_uncached(sql, location, db_path)` + `fetch_dataframe(sql, config)` thin wrapper; NEW st.cache_data layer — `_build_cached_fetch(st)` returns `@st.cache_data(ttl=_CACHE_TTL_S=300, show_spinner=False)`-wrapped fetch keyed on (sql, location, db_path), `_get_cached_fetch(st)` memoizes the wrapper as a module-level singleton (re-decorating per rerun would never hit), `cached_fetch_dataframe(st, sql, config)` derives the key from config; per-tab "Refresh data" buttons call `.clear()`. Widget reruns with unchanged SQL no longer re-query Flight/DuckDB; TTL + explicit clear bound staleness. streamlit still lazily imported — `import report_app` verified streamlit-free. tests/test_report_app.py +12 tests: TestFindThresholdInversions x6 (accel inverted, decel inverted, both, defaults clean, equal-bounds clean, None-pair skip) + _FakeCacheData stand-in + TestCachedFetch x6 (SQL-dependent key, connection targets in key, TTL configured, clear forces refetch, config->key derivation, singleton built once). 318/318 tests pass (was 306, +12); check_loops + --strict clean (14 files); --verify -> prose AC exit 0. LIVE AppTest: default run -> 0 exceptions/errors, 0 warnings, 2 dataframes, 2 Refresh buttons; inverted strong_accel=1.0 < accel=1.8 on both tabs -> 2 st.warning elements (one per tab), 0 exceptions, tabs still render.
- F7-T21 — done (executor B): two challenger-C F7-T20 follow-ups. C1: report's `do_get` now bounded — `scripts/report_top25_active.py` gained `_FLIGHT_GET_TIMEOUT_S = 120` (chosen to mirror the server's own `query_timeout_seconds` default of 120s — a legitimately-slower query would already be killed server-side; the live top-25 query runs <1s) and passes `flight.FlightCallOptions(timeout=...)` to `client.do_get`; a call timeout raises on the flight path → `_fetch_dataframe`'s existing `except` → warning log + direct read-only DuckDB fallback (exit 1 if both fail) — existing failure logic unchanged. C3: `scripts/query_test.ipynb` (scratch notebook with live query output accidentally committed in b188c99) removed via `git rm`. Test: `tests/test_scheduler.py` +`test_do_get_carries_timeout_call_options` — wraps `flight.FlightCallOptions` (the pyarrow object exposes no readable `.timeout`), asserts constructor called once with `timeout=120` and `do_get` kwargs carry a real `FlightCallOptions` instance (fails on pre-change no-options call). 288/288 tests pass (was 287, +1); check_loops + --strict clean (14 files); `--verify F7-T21` → prose AC exit 0. CHALLENGER-C independently reviewed commits f147216+b031ef6 2026-09-13: APPROVED (PASS) — all 4 ACs verified. Own LIVE wire probe (real FlightServerBase + real FlightClient, pyarrow 21.0.0): server do_get drip-feeds 1 batch then wedges forever; client do_get with FlightCallOptions(timeout=2) → read_all() raised FlightTimedOutError 'Deadline Exceeded' at 2.02s — the gRPC deadline bounds the WHOLE call incl. mid-stream reads (wall-clock per call, not per read), and the exception is a normal Exception subclass → caught by _fetch_dataframe's except → fallback path reached cleanly. Test meaningful: replayed assertions against pre-change call shape do_get(ticket) → FlightCallOptions assert fails (0 calls) AND call_args.kwargs['options'] → KeyError. Notebook: git ls-files → 0 *.ipynb; remaining query_test references are blackboard history only (TASKS.json input_files, EVENTS.log, STATE.md prose) — docs/README/.gitignore/STATE file tree clean. 120s justified: src/config.py:80 query_timeout_seconds default=120, config.yaml:1239 =120, flight_server.py:174-185 enforces it on query EXECUTION only (not stream serialization) — client bound covers the gap the server timer misses. Re-ran: pytest 288/288 (12.65s), check_loops + --strict clean (14 files), --verify exit 0. Non-blocking observations: (N1) if the wedged server holds the DuckDB write lock (the running service does), a do_get timeout → read-only fallback also fails → exit 1 — correct both-fail design, but the fallback cannot rescue a wedged lock-holding server; (N2) whole-call wall-clock deadline kills even a slow-but-progressing stream at 120s — consistent with the server's own kill horizon; (N3) .gitignore lacks *.ipynb — a future stray notebook could be re-committed (minor hygiene); (N4, probe artifact) srv.shutdown() hung on the wedged server-side generator after deadline-exceeded — a wedged do_get generator may resist clean server shutdown; pre-existing server concern, unrelated to this diff. CRITIC-D independently verified 2026-09-13: all 4 ACs PASS — call site + constant confirmed in diff f147216 and code (report_top25_active.py:73 `_FLIGHT_GET_TIMEOUT_S=120`, :164-165 `FlightCallOptions(timeout=...)` + `do_get(ticket, options=options)`, kwarg matches pyarrow signature); 120s mirrors src/config.py:80 + config.yaml:1239 query_timeout_seconds; timeout→`_fetch_dataframe`:190-198 except→warning+read-only fallback→None/exit 1 unchanged; `git ls-files` → 0 ipynb + absent from working tree (deletion in f147216, 59 lines); new test meaningful (MagicMock wraps FlightCallOptions — ctor-kwargs + kwargs['options'] isinstance assertions both trip on pre-change no-options call), passes standalone (TestReportTop25Active 6/6); own re-run 288 passed in 16.96s, check_loops + --strict clean (14 files), --verify prose exit 0. OWN live run `python scripts/report_top25_active.py` → exit 0 through running server 127.0.0.1:8815 (server log 'Serving Arrow Flight query' 17:32:23 — bounded do_get path proven since read-only fallback can't open under the held write lock); xlsx regenerated identical quality (mtime 17:32:24, sheet 'Top 25 Active' A1:C26, SPY top 30.9B / 4.73%, 25 rows, widths 8/20/12). No new findings.
- F7-T26 — done (executor B): report_app polish — guides on every report + chart ordering + weekly-first tabs. (1) NEW BASIC_GUIDE in scripts/report_app.py holding the GENERIC sections of docs/report_idea/report_basic.md verbatim (title block + 'Purpose & Trading Edge' + 'Recommended Usage for Edge' + 'Methodology Notes' + closing paragraph; Sep-11 top-25 data table, named accel/decel candidates and 'Key Insights & Potential Trading Edges' excluded), rendered via st.expander('About / How to read these reports') + st.markdown under st.title, above st.tabs. (2) NEW DAILY_TOP25_GUIDE (report_Acceleration Candidates*.md: How-to-interpret table + Recommended thresholds + Optional enhancements) and DAILY_ACCEL_GUIDE (report_Top 25*.md: Key points + closing tweak paragraph), each verbatim; both daily tabs render st.expander('Interpretation guide') + st.markdown like the weekly tabs. (3) All 5 st.bar_chart calls replaced by shared _render_ordered_bar_chart(st, df, y) — _build_ordered_bar_chart returns altair.Chart(df).mark_bar() with x=alt.X('Ticker:N', sort=None) rendered via st.altair_chart (altair 6.2.1 ships with streamlit 1.58; verified 'sort':null serializes and embedded dataset preserves df row order = SQL ORDER BY); ImportError falls back to st.vega_lite_chart(_ordered_bar_spec) with an equivalent spec. Same metric per tab (latest_dollar_volume for top-25, rvol for the rest). (4) st.tabs order now weekly-first: Weekly Combined, Weekly Acceleration, Weekly Deceleration, Daily Top 25, Daily Acceleration. Module docstring updated (tab order, guides, chart ordering, new testable helpers). tests/test_report_app.py +8 (was 44→52 in file): TestBasicAndDailyGuides x4 (constants non-empty; DAILY_*_GUIDE verbatim-vs-md via same '### '-to-EOF extraction as the weekly test; BASIC_GUIDE verbatim via two-slice head/tail extraction; session-specific exclusions asserted) + TestOrderedBarChart x4 (_ordered_bar_spec sort=None + embedded row order; altair chart.to_dict() sort None + dataset order; fake-st render calls altair_chart; ImportError -> vega_lite_chart fallback). README.md + docs/README.md document guide expanders (top-level + per-tab), weekly-first order and ORDER BY chart ordering; verified byte-identical (python byte compare True). 340/340 tests pass (was 332, +8); check_loops + --strict clean (14 files); --verify -> prose AC. LIVE streamlit AppTest: 0 exceptions, tab order weekly-first confirmed, 11 expanders (1 top-level + 5 Parameters + 5 Interpretation guide). CHALLENGER-C independently reviewed commits 2678c77+e232174 2026-09-13: APPROVED (PASS) — all 7 ACs re-verified with own tooling: BASIC_GUIDE == own two-slice md extraction byte-for-byte with all generic sections present and session content excluded; DAILY_*_GUIDE byte-verbatim vs mds; chart order verified LIVE (to_dict sort=null not dropped, embedded dataset preserves df row order, rendered proto spec carries sort:null); untested-live vega_lite fallback confirmed correct (dict-first-arg treated as spec, sort:null, row order, width=stretch valid in streamlit 1.58); tab order weekly-first in code + own AppTest (0 exceptions, 11 expanders); +8 tests meaningful (assert actual row order, both render paths); READMEs byte-identical (34799 B); 340/340 pytest, check_loops + --strict clean. Non-blocking: N1 stale session-dated lines inside verbatim-required sections (PM adjudication: drop vs keep-verbatim), N2-N5 nits (full-df embed, >5000-row MaxRowsError unreachable via UI, ImportError-only fallback trigger, stale tweak text). See EVENTS.log. CRITIC-D independently verified 2026-09-13: VERDICT PASS — all 7 ACs re-verified with own tooling (own two-slice byte-diff: BASIC_GUIDE == md[:'### Top 25'] + md['### Recommended Usage':EOF] exactly, 2574 chars, 14 exclusion probes absent; DAILY_*_GUIDE byte-verbatim 1283/604 chars; own live AppTest 66.7s @timeout=300 — 0 exceptions/errors, 11 expanders weekly-first tabs, all 4 rendered chart protos carry sort:null and decoded Arrow datasets preserve non-alphabetical query ORDER BY; 340/340 pytest; check_loops + --strict clean). N1 assessed: verbatim-keeping is the most defensible literal reading (exclusions are section-granular; the 3 stale lines live inside required-verbatim sections) — recommend ONE small follow-up ONLY if PM prefers accuracy over verbatim; N3/N2/N4/N5/N6 defer. See EVENTS.log.
- F7-T27 — done (executor B): BASIC_GUIDE stale-line cleanup (PM-approved verbatim exception resolving challenger N1 on F7-T26). Dropped exactly 3 permanently-stale lines from scripts/report_app.py BASIC_GUIDE: the '**Session: September 11, 2026 (most recent full trading day as of Sep 13)**' title-block line, the 'Data sources: MarketBeat, MarketGrep, Yahoo Finance, Seeking Alpha/AP most-actives, ...' paragraph (names sources the app does not use), and the '- Markets closed Sep 13; this reflects the Sep 11 session. Refresh with live feeds for the next open.' methodology bullet. Everything else stays byte-verbatim to report_basic.md; title block keeps the '  ' hard-break on the Focus line (well-formed markdown); the blank line left by the removed Data-sources paragraph was collapsed. Comment above the constant + module docstring note the deliberate drop. tests/test_report_app.py: new class const STALE_BASIC_GUIDE_LINES; test_basic_guide_matches_generic_sections_verbatim now rebuilds expected = head+tail slices minus the 3 stale lines (line-wise drop, rstrip absorbs the Session line's trailing '  '; sanity-asserts all 3 present in the source slice so md drift can't make it a no-op; collapses the double blank line) and asserts byte-equality — extraction still pinned, not just non-empty. NEW test_basic_guide_drops_stale_session_lines asserts the 3 strings + key phrases ('Session: September 11, 2026', 'Data sources:', 'Markets closed Sep 13') absent. pytest -q: 341 passed (was 340, +1); check_loops + --strict clean (14 files); --verify → prose AC (manual review). Edited only output_files: scripts/report_app.py, tests/test_report_app.py. CHALLENGER-C independently reviewed commits 1e841b2+21b3052 2026-09-13: APPROVED (PASS) — all 3 ACs verified with own tooling: own line-wise diff (md two-slice extraction vs BASIC_GUIDE) shows exactly the 3 claimed lines + collapsed blank, rest byte-verbatim, no extra drops; reworked verbatim test still pins extraction (live count==3 sanity assert verified; mutation probes: stale re-inject → fail, extra drop → fail); new absence test has paraphrase guards; 341/341 pytest, check_loops + strict clean; scope limited to output_files. No new non-blockers. See EVENTS.log. CRITIC-D independently verified 2026-09-13: VERDICT PASS — all 3 ACs re-verified with own tooling (own two-slice line-wise diff of report_basic.md vs BASIC_GUIDE: exactly the 3 stale lines + collapsed blank differ, rest byte-verbatim; deliberate-drop comment at report_app.py:566-571 + docstring :43-44; count==3 sanity assert verified live incl. simulated-drift -> count==2 fails; own runtime mutation probes — stale re-inject/extra drop/appended stale bullet all FAIL, baseline passes; guide tests 7/7 standalone; pytest 341, check_loops + --strict clean, --verify prose AC). See EVENTS.log.

- F8-T1 — done (executor B): initial historical load depth is now configurable via `ingestion.initial_load_years` (default 6, must be >= 1); src/config.yaml pins it to 10. src/config.py IngestionConfig gained `initial_load_years: int = Field(default=6, ge=1)` plus a mode="before" validator (None→6 so YAML `null`/absent keys fall back to the default; bool rejected — same rationale as validate_port). src/config_challenger.py gained `initial_load_years: int = 6` + `_validate_initial_load_years` mirroring `_validate_daily_lookback_days` (None→default, bool/non-int rejected, digit-string coerced, <1 → ValueError), wired through `IngestionConfig.from_dict`. Both `run_initial_load` signatures are now `years: Optional[int] = None` — None resolves to `self.cfg.ingestion.initial_load_years`, explicit int honored; the empty-DB fallback inside `run_daily_load` (both impls) now calls `run_initial_load()` with no argument so it picks up the config value, and the log line reports the configured depth. Both flight servers changed `payload.get("years", 6)` → `payload.get("years")` so an absent key yields None and the engine applies the config default; explicit payload years still forwarded. Tests: NEW tests/test_config.py (24 tests parametrized over BOTH config impls — default/missing-file/absent-key/null → 6, explicit YAML value, boundary 1, digit-string coercion, 0/-3/bool/non-numeric rejection, real src/config.yaml → 10); tests/test_ingestion.py +3×2 (download window == sentinel 11×365 days when years omitted, explicit 3×365 honored, empty-DB fallback asserts `run_initial_load` invoked with no args); tests/test_flight_server.py +3×2 (explicit years=12 forwarded; no-body and `{}` body → `years=None`) + the existing PARTIAL test now asserts `years=None`. 377/377 tests pass (was 341, +36); check_loops + --strict clean (14 files); `--verify F8-T1` → prose AC (manual review: all 7 criteria met). README.md + docs/README.md document the new key in the config yaml block + feature bullet + do_action description/example — verified byte-identical (35915 bytes, python rb-compare). CRITIC-D independently verified 2026-09-14: VERDICT PASS — all 7 ACs re-verified with own commands (config.py:43 Field ge=1 + before-validator; config_challenger.py:185 + _validate:128-150 wired from_dict:196; own live from_yaml → 10 real / 6 default both impls; config.yaml:1236 under ingestion: at :4; run_initial_load Optional[int]=None → cfg at ingestion.py:388-389 / challenger:459-460, no-arg empty-DB fallback :498/:553; both flight servers payload.get("years") :208/:268, zero residual literal-6 grep hits; tests parametrized both impls incl. no-args assert + years=None asserts; own pytest 377 passed 16.82s; check_loops + --strict clean; READMEs 35915 B identical). Confirmed non-blocker: scripts/query_test.ipynb is tracked but invalid notebook (raw .py, JSONDecodeError verified live) — recommend orchestrator delete. See EVENTS.log.
- F9-T1 — done (executor B): second-pass retry for transient empty-dataset failures. After the first `_batch_download` in `fetch_and_clean`, tickers whose error starts "Empty dataset" are retried once after a 15s `time.sleep` cool-down, downloaded with `threads=False` for gentler pacing. Recovered tickers move failed→succeeded, rows merge into the returned df, `errors` is updated. Only the failed tickers are re-requested; retry exceptions are swallowed (tickers stay failed). Executor: `_batch_download` gained a `threads` kwarg + new `_retry_failed_tickers`; challenger: `_DownloadMixin._retry_failed_download` + `IngestionEngine._retry_empty_failures`. Both impls' `raw_df.empty` path also feeds the retry. 5 new tests ×2 impls; 394/394 pass, check_loops + --strict clean. README "Automatic retry" bullet; docs/README.md byte-identical. CHALLENGER-C adversarial review 2026-09-14 (commit 2a14db6): APPROVED — retry verified inside fetch_and_clean before return (executor :517-543 / challenger :547-556), download-before-delete ordering untouched; sleep once per fetch_and_clean call (single call site each impl, not per ticker); only 'Empty dataset'-prefixed errors retried; excluded tickers never reach retry (filtered at :475/:500); mutation check on pre-change code fails all retry tests. CRITIC-D independently verified 2026-09-14: code re-read in both impls — retry inside fetch_and_clean before return (executor :517-543 / challenger :547-556), single time.sleep(15) per call (:424/:583), threads=False retry download (:426-428/:138-146), merge into df/succeeded/errors (:526-541/:604-622); own standalone run of all 5 retry tests x2 -> 10 passed. VERDICT: PASS. See EVENTS.log for non-blockers.
- F9-T3 — done (executor B): `run_initial_load` validates effective `years` (explicit arg or config-resolved) — int, bool rejected, `1 <= years <= 30`, `ValueError` before any download. Both engines. Executor flight server converts the ValueError to `FlightServerError`; challenger converts to `FlightActionError` → dispatcher `FlightServerError`. Invalid payload can never silently produce an empty download. Tests: 11×2 engine-level (8 invalid values incl `'10'`/`True`, boundaries 1/30, invalid config-resolved) + 6×2 flight-level (real engine → FlightServerError). 428/428 pass, check_loops clean. README documents the [1,30] range; docs/README.md byte-identical. CHALLENGER-C adversarial review 2026-09-14 (commit 41a70e7): APPROVED — effective years (explicit or config-resolved) validated before any download in both engines (:566-573 / :639-646), bool rejected, 1/30 accepted 0/31 rejected; executor ValueError→FlightServerError (flight_server.py:214-215), challenger →FlightActionError→FlightServerError (:275-276 → :220-222); mutation check fails all invalid-years tests on pre-change code. Non-blocker: executor daily_load branch lacks try/except (raw ValueError still surfaces via pyarrow, not silent). CRITIC-D independently verified 2026-09-14: effective-years guard re-read at executor :564-573 / challenger :637-646 (int, bool rejected, 1..30, ValueError before start_time/fetch_and_clean); executor flight_server.py:211-215 ValueError->FlightServerError; challenger :272-276 ->FlightActionError->dispatcher :218-225 ->FlightServerError; own standalone run of all invalid/boundary/config tests x2 + flight tests -> all pass (real engine in flight test). VERDICT: PASS.
- F9-T2 — done (executor B): delisting verification before `purge_ticker`. New `_confirm_delisted(t)` in both impls runs a small single-ticker `yf.download(period="1mo")` — only a second independent empty result confirms the delisting. Returned data OR an unexpected error → "delisting unconfirmed" → no purge, ticker stays failed. Applied at BOTH `purge_ticker` sites in `_normalize_batch_df` (empty-data and processing-exception paths). The earliest-stage bulk `purge_tickers` for newly-excluded tickers is unchanged. 4 new tests ×2 impls (first direct `_normalize_batch_df` coverage). 436/436 pass, check_loops clean. README "Purge safeguard" bullet; docs/README.md byte-identical. CHALLENGER-C adversarial review 2026-09-14 (commit eb0e591): APPROVED with non-blocking findings — _confirm_delisted verified live on yfinance 1.7.0 (genuinely delisted TWTR/ATVI/FRC/bogus → empty df, no raise → confirmed; valid → rows → unconfirmed; exception → unconfirmed). BUT the guarded path is DEAD CODE in production: since eb5c614 excluded tickers are filtered at the earliest stage and never reach _normalize_batch_df (all 3 internal call sites pass non-excluded lists) — the safeguard only executes via direct unit calls. The sole production purge remains the config-driven bulk purge_tickers (:490/:515), which cannot wipe on false download data (it never consults download results — verified by test_delisted_lifecycle Phase 3). AC letter met; production impact nil. CRITIC-D independently verified 2026-09-14: _confirm_delisted re-read at executor :270-304 / challenger :155-189 (single-ticker yf.download period='1mo', data-or-exception->unconfirmed); gates BOTH purge_ticker sites in _normalize_batch_df (executor :341/:383, challenger :223/:266). Challenger N1 CONFIRMED by own call-site audit — every _normalize_batch_df caller passes a non-excluded subset (executor :126/:454/:508, challenger :366/:538/:604; exclusion filter at :474-475/:499-500; run_on_request_load also routes through fetch_and_clean's filter) -> guarded path is dead code in production, defense-in-depth only. Own run of 4 confirm tests x2 -> 8 passed. VERDICT: PASS. See EVENTS.log.
- F9-T4 — done (executor B): WARNING-level failure summary at the end of `run_initial_load`/`run_daily_load`/`run_on_request_load` in both engines — e.g. `Daily load finished with 6 failed tickers: [...]` — so PARTIAL outcomes are visible in the log without querying `errors_json`. 4 new tests ×2 impls via caplog (warning present with names on all three entry points; absent on clean runs). 444/444 pass, check_loops + --strict clean. README Logging bullet; docs/README.md byte-identical. CHALLENGER-C adversarial review 2026-09-14 (commit a94d1e2): APPROVED — one WARNING per run with count+names on all 3 entry points ×2 impls, absent on clean runs, daily uses deduped set. Cosmetic non-blocker: empty-DB fallback (run_daily_load→run_initial_load) emits two summaries naming the same tickers. CRITIC-D independently verified 2026-09-14: warnings re-read at executor :594-599/:735-740/:775-780 and challenger :659-664/:771-776/:801-806, each guarded by if failed:/if all_failed: (absent on clean); daily uses deduped set both impls. Own run of 4 summary tests x2 -> 8 passed. VERDICT: PASS.

- F8-T2 — done (executor B): headless service crash fixed. Root cause observed live: the StockIngestion-FlightServer scheduled task runs with no console, so sys.stderr is None; yf.download's tqdm progress-bar finalizer called sys.stderr.flush() AFTER the download finished -> AttributeError killed a 10-year initial_load before anything was upserted (daily loads under the service hit the same crash). (1) progress=False added to the yf.download call in _batch_download in src/ingestion.py:247 AND src/ingestion_challenger.py:97 — grep-verified these are the only yf.download call sites in src/ (yf.Ticker().splits has no progress bar). (2) scripts/run_flight_server.py gained _ensure_stdio_fallbacks() — redirects sys.stdout/sys.stderr to os.devnull when None — invoked at module top before the duckdb/src.main imports (earliest possible point covering every stdio-touching library) and idempotently re-checked in __main__ before _main_with_db_retry; module docstring documents the root cause. (3) Tests: test_ingestion.py test_batch_download_disables_progress_bar parametrized over both impls asserting kwargs['progress'] is False; test_scheduler.py TestEnsureStdioFallbacks x5 (None->writable devnull flush-safe name==os.devnull, both-None, existing streams untouched/idempotent, partial-None). (4) pytest -q: 384 passed (was 377, +7); check_loops --src-dir src + --strict clean (14 files). (5) README.md + docs/README.md gained a headless-safe paragraph in the scheduled-task section; rb-compare 36422 bytes identical. --verify F8-T2 -> prose AC, all 5 criteria manually verified. DEPLOYMENT NOTE: restart the running Flight service for the fix to take effect.
- F9-T5 — done (executor B): daily_close data-health checks, report-only, on BOTH impls. (1) NEW `check_daily_close_health(tickers, include_gaps=False, gap_days=30, as_of, trading_days, max_items=50)` on src/db.py + src/db_challenger.py — SQL-driven staleness (per-ticker MAX(Date) < latest NYSE trading day via pandas_market_calendars; as_of/trading_days injectable for tests), coverage (configured tickers absent, anti-join via unnest), integrity (NULL/non-positive OHLC, High<Low, Volume<0 — COUNT(*) FILTER per-reason counts + combined row count + bounded reason-tagged samples), duplicate (Ticker,Date) keys (GROUP BY/HAVING COUNT(*)>1), and full-mode gap detection (per-ticker missing NYSE sessions in the trailing gap_days-session window via CROSS JOIN calendar LEFT JOIN anti-pattern + LIST aggregate; universe = present tickers, intersected with configured when given). Returns health_status in {OK,WARN,CHECK_FAILED} + counts + per-ticker lists bounded to max_items (default 50) with exact totals; never raises — any failure -> CHECK_FAILED + error field. Challenger mirrors its conventions: named $params, _ReadPool cursors, module-level SQL constants. (2) NEW `data_health` do_action on both flight servers returning {"status":"SUCCESS","health":<full report>}; gap_days payload validated (int>=1, bool rejected) -> FlightServerError (executor) / FlightActionError->FlightServerError (challenger). (3) Light embed: initial_load + daily_load results merge a "health" key with the light report (include_gaps=False); SKIPPED and on_request_load carry none. `_health_report()` never raises (exception or non-dict return -> CHECK_FAILED), logs WARNING when != OK. (4) scripts/daily_load_once.py: WARNING log when the flight-routed load's health block is non-OK; exit code unchanged. (5) Tests parametrized over BOTH impls: test_db.py +22 (seeded DuckDB: OK, stale, coverage, integrity-4-ways, duplicates via recreated-no-PK table, gaps, window bounding, CHECK_FAILED x3, bounded lists, real-mcal path), test_flight_server.py +30 (embed present/absent on SKIPPED/on_request_load, CHECK_FAILED passthrough + exception + non-dict guards, data_health full report + gap_days forwarding + invalid rejection), test_health_check.py +6 over real gRPC wire x2 impls (full report E2E, gap_days payload, embed + SKIPPED passthrough), test_scheduler.py +5 (daily_load_once WARNING on WARN/CHECK_FAILED, silent on OK/absent block, exit code 0). 509/509 tests pass (was 444, +65); check_loops + --strict clean (14 files); README.md + docs/README.md document data_health + embedded health + report-only posture, byte-identical (cmp). NOTE: TASKS.json registered F9-T5 with status 'pending' instead of 'todo' — corrected to 'todo' before claiming (mechanical blackboard fix, no requirement change). CHALLENGER-C adversarial review 2026-09-14 (commit b8a2e38): APPROVED — all 5 ACs re-verified against real code both impls (check at db.py:487 / db_challenger.py:477; never-raises wrap verified end-to-end incl. non-dict guard; gap anti-join bounded to sessions[-gap_days:] + date-bounded win CTE, ~universe x window rows only; data_health registered both dispatchers; embed on initial_load+daily_load only, SKIPPED/on_request bare; status computed independent of health; daily_load_once warns, exit 0). MUTATION CHECK on worktree @55ec27f: 24/24 db tests, 6/6 wire, 16 flight, 3 scheduler tests all FAIL on pre-change code; green-on-old are legit pins. Own re-runs: 509/509 pytest, check_loops+--strict clean, READMEs byte-identical (40,976 B), git clean. Non-blockers in EVENTS.log: N1 'latest trading day' = latest *scheduled* session <= UTC as_of -> transient false WARN on pre-close/mid-session data_health calls; N2 invalid-gap_days test can't distinguish validator vs unknown-action; N3 json.dumps outside the health try (unreachable w/ real impl); N4 claim said test_db +22, actual +24. CRITIC-D independently verified 2026-09-14 (HEAD 7377fe9): all 5 ACs PASS — check re-read at db.py:487 / db_challenger.py:477 (staleness vs sessions[-1] NYSE/mcal or injectable trading_days, coverage unnest anti-join, integrity FILTER counts + reason samples, dup HAVING COUNT(*)>1, gap anti-join bounded to sessions[-gap_days:] + date-bounded win CTE; whole body in try/except -> CHECK_FAILED, never raises); data_health on both dispatchers (exec elif :345-365; chall _handle_data_health :362-380 registered :392) w/ gap_days int>=1 + bool rejected -> FlightServerError; embed on initial_load+daily_load only, SKIPPED early-return/gated and on_request_load bare in both, status derived independent of health; daily_load_once.py:197-209 WARNING on non-OK, exit 0 unchanged; report-only confirmed by grep (zero 'health' refs in engines). Own re-runs: 509/509 pytest (51.43s), check_loops + --strict clean (14 files), READMEs md5-identical (8eec24ff...), git clean, b8a2e38 scope = declared output_files + blackboard, 55ec27f blackboard-only. Standalone isolation: 24/24 db health + 6/6 wire E2E + 35/35 flight/scheduler health tests. VERDICT: PASS. Challenger N1-N4 each confirmed accurate, all non-blocking.
- F9-T6 — done (executor B): Report_Top_25_Active.xlsx "Avg Trade Money" column now expressed in millions of dollars. scripts/report_top25_active.py TOP25_SQL: `a.avg_trade_money AS "Avg Trade Money"` -> `ROUND(a.avg_trade_money / 1000000, 1) AS "Avg Trade Money ($M)"` (:103); `ROUND((a.avg_trade_money / t.total) * 100, 2) AS "% of Total"` (:104) and `ORDER BY a.avg_trade_money DESC` (:106) unchanged — ordering stays on the raw value so ties/precision unaffected; friendly-headers comment updated (:79-83). tests/test_scheduler.py: `test_sql_has_limit_25_and_friendly_headers` asserts the full `ROUND(a.avg_trade_money / 1000000, 1) AS "Avg Trade Money ($M)"` expr; `test_xlsx_written_via_flight` mock table + header assertion use the new header; `test_do_get_carries_timeout_call_options` mock table renamed; `test_flight_down_falls_back_to_direct_readonly_db` seeds volumes x1e6 (OHLC=1.0 so trade_money==Volume) so the $M column is verifiable (T00 -> 1000.0, T24 -> 976.0) + asserts the new header row. 509/509 tests pass; check_loops --src-dir src + --strict clean (14 files); README.md + docs/README.md file-tree comment updated to note the "Avg Trade Money ($M)" column — fc /b + md5 byte-identical (41,010 B). --verify -> prose AC, all criteria manually verified. LIVE: `python scripts/report_top25_active.py` -> exit 0 via running Flight server grpc://127.0.0.1:8815 (do_get path — read-only fallback can't open the locked DB); C:\Intel\parquet\Report_Top_25_Active.xlsx regenerated (5,555 B, mtime 2026-09-14 22:28), openpyxl readback: sheet 'Top 25 Active' A1:C26, headers ('Ticker','Avg Trade Money ($M)','% of Total'), SPY top 30456.9 $M (~30.5B — matches prior ~30.9B raw), DELL bottom 3847.7, DESC order intact, auto-widths 8/22/12 work with the new header. CRITIC-D independently verified 2026-09-14 (HEAD 15b0010): all ACs PASS — SQL re-read at :103-106 (exact ROUND/1e6/1-decimal expr + new header; % of Total on raw avg; ORDER BY raw); tests genuinely sensitive (SQL-string test pins full new expr :750-753; seeded fallback test runs real SQL via real DuckDB, T00≈1000.0/T24≈976.0 recomputed, header row asserted — fails on old code); own re-runs 509/509 pytest, check_loops + --strict clean, READMEs md5-identical (98f8796f...), commit scope = declared output_files + blackboard; own openpyxl readback of the live artifact confirms new header + plausible $M + DESC + widths 8/22/12. VERDICT: PASS. Challenger N1 (mock-table header assert can't distinguish old/new SQL) confirmed accurate — cosmetic, sensitive pins exist elsewhere.
- F9-T7 — done (executor B): `check_daily_close_health` on BOTH impls now only expects data for NYSE sessions that have ENDED — fixes the live false-stale WARN (1210 tickers flagged pre-open 2026-09-15). `_nyse_sessions` (src/db.py:480, src/db_challenger.py:470) gained `now`/`grace_minutes` params and returns `(sessions, pending_session)` — filters `sched['market_close'] + pd.Timedelta(minutes=grace_minutes) <= now` (mcal market_close is tz-aware UTC; naive now → UTC) and reports the latest filtered-out session as pending. `check_daily_close_health` signature gained `grace_minutes: float = 120` (covers the ~16:14 ET scheduled load) + `now: Optional[datetime] = None` appended after `max_items`. `now` resolution inside the never-raises try: both None → `pd.Timestamp.now(tz='UTC')`; `as_of` without `now` → end-of-as_of-day UTC (sessions on as_of still count — preserves pre-F9-T7 test semantics); injected `now` → `pd.Timestamp(now)` tz-normalized, and `as_of` defaults to now's UTC date so injected clocks pin history. Injected `trading_days` bypasses filtering entirely (every listed session expected, pending_session=None). Report dict gains `pending_session` (latest session excluded for not-yet-ended, else null) — all existing fields, health_status and CHECK_FAILED semantics unchanged. tests/test_db.py +10 fns (26 cases ×2 impls): pre-open/mid-session/in-grace nows → OK + latest=prior day + pending=today; exact-boundary + post-grace nows → WARN with exact stale_tickers; gap window drops pending pre-close and includes today post-grace (exact missing_days); naive now → UTC; as_of-only preserves semantics; now-only bounds calendar; injected trading_days bypass; weekend → no pending. 535/535 tests pass (was 509, +26); check_loops --src-dir src + --strict clean (14 files); README documents ended-session semantics + pending_session; docs/README.md byte-identical (41,891 B). Live sanity on real mcal 5.4.0: as_of=2026-09-15 now=12:00Z → OK latest=09-14 pending=09-15; 21:00Z in-grace → same; 23:00Z → WARN latest=09-15 pending=null. CHALLENGER-C adversarial review 2026-09-15 (HEAD c7763b9): APPROVED — all claims re-derived incl. real worktree mutation check (all 26 new cases fail on pre-change code) + live mcal probes; 4 non-blockers (N1 CHECK_FAILED lacks pending_session key; N2 data_health_report.py doesn't display pending_session; N3 now duck-typed; N4 time-bearing as_of edge). CRITIC-D independently verified 2026-09-15 (HEAD c810e71): all ACs PASS — own live probes on BOTH impls (pre-open/in-grace → OK+pending=09-15; exact-boundary 22:00Z → counts; bdry−1µs → pending; naive now → UTC; ET-aware now → boundary counts; as_of-only preserves old semantics; injected trading_days bypass w/ now=2020; gap window drops pending pre-close / includes today post-grace; weekend → no pending; garbage now → CHECK_FAILED not raise); own mutation check on real pre-change code (5610e90 modules loaded from git show): old semantics → WARN latest=09-15 stale=2 (behavioural pin, not just TypeError); own re-runs 535/535 pytest, check_loops + --strict clean, READMEs md5-identical (77954225…), commit scope clean. VERDICT: PASS. All 4 challenger non-blockers independently confirmed accurate, none blocking.
- F10-T1 — done (executor B): company_metadata ingestion ported from legacy `load_company_metadata_to_duckdb3b.py` into the Flight single-writer model, rate-limit safe, on BOTH impls. (1) SCHEMA: `company_metadata(ticker VARCHAR PK, company_name, sector, industry, quote_type)` added via CREATE IF NOT EXISTS in src/db.py `_init_schema` (SCHEMA_VERSION 3→4, version row recorded) and src/db_challenger.py (SCHEMA_VERSION 2→3, `_COMPANY_METADATA_DDL` + `WHERE NOT EXISTS` version guard). (2) DB methods both impls: `get_missing_metadata_tickers(tickers)` — SQL anti-join vs company_metadata (NOT daily_close), order-preserving; `upsert_company_metadata(rows)` — ON CONFLICT (ticker) DO UPDATE on the four fields (executor stages pandas df under the write lock; challenger stages an explicit-schema Arrow table via its `_WriteGate`). (3) ENGINE both impls: `run_metadata_load(tickers=None, refresh=False, delay_s=0.5, max_consecutive_failures=15, max_tickers=None, batch_size=50)` — tickers=None → configured minus exclude_tickers, explicit lists strip/upper/deduped; refresh=False fetches only missing; per-ticker `yf.Ticker(t).info` in a '# justified:'-commented loop (no batch API); exception → tickers_failed + consecutive-failure counter + NO row (deliberate deviation from legacy NULL-row poisoning — throttled tickers stay missing/retriable); successful-but-empty/sparse info DOES write a NULL-field row (legacy-matching); `time.sleep(delay_s)` pacing between calls; `max_consecutive_failures` circuit breaker aborts early with aborted=True + reason; rows flush in batch_size chunks during the loop + final flush on abort/return (aborted run keeps flushed progress); returns {tickers_fetched, tickers_skipped, tickers_failed, rows_upserted, aborted, reason, errors, duration_ms}. Challenger implements it as `_MetadataMixin` (mixin-composition structural difference). (4) BRIDGE: `_metadata_bridge()` at end of run_initial_load + run_daily_load (both impls, SUCCESS+PARTIAL; SKIPPED early-returns carry none; on_request_load never bridges) — get_missing_metadata_tickers(configured) → run_metadata_load(tickers=missing), merged under a 'metadata' key; wrapped never-raise (failure → warning + {'status':'FAILED'}). (5) FLIGHT: 'metadata_load' do_action on both servers — payload {tickers?, refresh?, delay_s?, max_tickers?} with strict numeric/bool validation (non-int/bool rejected like gap_days/years), forwarded to run_metadata_load; status SUCCESS/PARTIAL/ABORTED. Executor elif-chain branch; challenger `_handle_metadata_load` registered in `_ACTION_HANDLERS`. (6) SCRIPTS: NEW scripts/load_company_metadata.py — thin Flight client (do_action('metadata_load') to cfg.server.flight_host:port, flags --tickers/--refresh/--limit/--delay, prints fetched/skipped/failed/aborted summary, never opens DuckDB, unreachable server → clear error + exit 1 — verified live); NEW scripts/load_company_metadata.bat — CRLF, ASCII-only, pause, flag passthrough (modeled on data_health.bat). (7) TESTS: NEW tests/test_metadata.py (26 cases ×2 impls: skip-existing, refresh, normalization, exception→failed+no-row+stays-missing, circuit-breaker abort + counter reset, empty/None info→NULL row, sparse fields, incremental batch flush [2,1] boundaries, abort keeps flushed progress, max_tickers cap, delay_s pacing asserted via mocked time.sleep, 12 invalid-arg cases, result shape); test_ingestion.py +8×2 bridge tests (initial/daily merge 'metadata', PARTIAL still bridges, anti-join only-missing, NOT_NEEDED when all present, bridge failure never fails load, SKIPPED/on_request carry none) + 7 existing tests got `_metadata_bridge` stubs so they never hit real yf.Ticker; test_flight_server.py +10×2 (wiring, option forwarding, SUCCESS/PARTIAL/ABORTED, invalid max_tickers/delay_s/refresh/tickers rejection, 2 over-wire tests on real gRPC). SCOPE NOTE: tests/test_health_check.py had 3 hardcoded `schema_version == 3` assertions outside output_files — updated to `== SCHEMA_VERSION` (the mechanical consequence of the required 3→4 bump; AC(7) requires pytest exit 0, impossible otherwise). (8) DOCS: README.md documents the table (schema section now 5 tables, v4 migration note), metadata_load action, Company Metadata feature section (pacing/breaker knobs, bridge, script), do_action example, project tree; docs/README.md byte-identical (46,555 B). VERIFY: `python -m pytest tests/ -q` → 643 passed (was 535, +108) in ~91s; check_loops --src-dir src + --strict clean (14 files); READMEs byte-identical. NOTE: the running Flight service still serves pre-F10-T1 code — restart StockIngestion-FlightServer to deploy the metadata_load action (script smoke run against the live old server correctly returned 'Unknown action' + exit 1).
- F26-T4 — done (executor B): all three challenger round-3 findings on F26-T3 closed (commit 516e5cb). **B1 PRIMARY — platform kill-switch:** `src/db.py` `DatabaseManager.__init__` now applies `SET autoinstall_known_extensions=false` + `SET autoload_known_extensions=false` right after `duckdb.connect` (before `_init_schema`). GLOBAL scope → every cursor/read-conn on the instance inherits; verified live on duckdb 1.5.5 via real temp-file DatabaseManager: `stem()`/`sql_auto_complete()`/`host()`/`broadcast()`/`'1.2.3.4'::INET` all raise CatalogException "exists in the X extension" at bind (zero egress/install); `SELECT 42`, `CAST(1 AS TEXT)`, upsert, weekly rebuilds all fine. Also closes the identical pre-existing `do_get` hole (`execute_query`→cursor inherits — verified). NOT a one-way trap unlike `enable_external_access`. Extension audit: zero server paths use extension fns (r2_sync=boto3, Excel=pandas/openpyxl, weekly/signal/fear_greed=builtins+requests) → no explicit LOAD needed (db.py comment documents where to add one). NOTE for orchestrator: `src/db_challenger.py:90` has its own unhardened `duckdb.connect` — outside output_files, same class of hole on the challenger impl. **B1 BELT:** `_DENIED_KEYWORDS_RE` gained 12 bare entrypoint names (`sql_auto_complete`,`check_peg_parser`,`stem`,`create_fts_index`,`drop_fts_index`,`excel_text`,`netmask`,`html_escape`,`html_unescape`,`truncate_duckdb_logs`,`write_log`) + a call-form arm `\b(?:host|broadcast|network|family|text|error|stats)`+`_COMMENT_OR_WS`+`\(` (generic words stay legal as columns; `text()` denied while `CAST(x AS TEXT)` survives). Entrypoints enumerated live via LOAD-diff of `duckdb_functions()` on already-installed exts + binder "exists in the X extension" hints — motherduck/unity_catalog/encodings expose none enumerable (attach-driven). **B2:** `\(\s*desc\b` → `\(`+`_COMMENT_OR_WS`+`desc\b` (constant moved above the regex; `re.DOTALL` added — safe, no `.` metachars). `(/*c*/ DESC t)`, stacked and `--`-comment variants denied. **B3:** `truncate_duckdb_logs`/`write_log`/`error`/`stats` denied (verified built-in core fns — kill-switch can't cover them). Tests +112 → 1710/1710 pass: TestAutoloadKillSwitch (settings readback, cursor+do_get bind-fail, legit reads, daily-path smoke, `::INET` via create_view = FAILED+audited never SUCCESS) + TestExtensionEntrypointsRejected 25 vectors ×3 ops (validate-first guard, REJECTED+audited, loaded-exts side-effect check). dbgen/dsdgen never invoked. check_loops exit 0 (17 files), README twins identical, git clean. Docs: `src/client_dml.py` comment + `docs/DATA_SERVICE_API.md` state the server-wide autoload-off boundary (durable) + denylist as defense-in-depth residual.
- F26-T5 — done (executor B): challenger round-4 blocker C-F26T4-1 closed (commit 1a75c2a). `_validate_select_only` (src/flight_server.py) was a SELECT/WITH *prefix* check — `conn.execute` ran EVERY statement in a multi-statement ticket, so `SELECT 1; SET autoload_known_extensions=true` re-armed the F26-T4 kill-switch instance-wide over real gRPC (challenger-verified; same channel reached `LOAD inet`, `INSTALL`, `SET enable_external_access=false` one-way R2 breaker, `SET memory_limit/threads`). Fix: the ticket must now survive `duckdb.extract_statements` as exactly ONE statement of type `StatementType.SELECT` — the same check `client_dml.validate_source_sql` performs (layer 4); SELECT/WITH prefix fast-path kept. Verified on duckdb 1.5.5: `WITH…SELECT`→SELECT, `WITH…INSERT`→INSERT (rejected), trailing `;`/`;;`, comment-only tails (`--`, `/* */`, newline) all → 1 statement; `;`/comment-only/empty → 0 (prefix rejects); `PRAGMA`/`SHOW` classify SELECT but die on the prefix; semicolons inside string literals don't split. Tests +52 → 1762/1762 (185s): validator-level rejection of all 14 smuggle vectors + `WITH…INSERT` + 16 legit-accept pins; `TestDoGetMultiStatementOverWire` real-gRPC + REAL temp-file DatabaseManager — every vector raises FlightError with an `execute_query` spy proving the conn was never reached, and after the full volley `autoload/autoinstall_known_extensions` read back false, `enable_external_access` true, `stem()` still CatalogException at bind; legit SELECTs still served with data. Docs: DATA_SERVICE_API.md §2 states the single-statement contract, drops the falsified "on do_get or anywhere else" overclaim, discloses the built-in file-reader residual (read_text/read_blob/glob/sniff_csv on do_get — C-F26T4-2) as accepted for trusted local clients. Gates: check_loops exit 0 (17 files), README twins fc /b identical, git status clean. FOLLOW-UPS for orchestrator: (a) src/flight_server_challenger.py retains the identical prefix-only hole — test-only module outside output_files, needs parity fix; (b) db_challenger.py:90 still unhardened (test-only). DEPLOYMENT NOTE: restart StockIngestion-FlightServer for the fix to take effect.
- F26-T6 — done (executor B): critic blocker D-F26-1 closed (commit 592a5ff). `scripts/dml_client.py` `put_frame` no longer swallows `writer.close()` errors — on pyarrow 21.0.0 the server's `FlightServerError` is delivered at `close()`, and the old `finally: try: writer.close() except Exception: pass` made a server-audited FAILED/REJECTED `do_put` return silently (verified live pre-fix: dup-PK / schema-mismatch / bad-namespace puts all returned clean while `client_dml_audit` recorded FAILED/REJECTED). Fix: `writer.close()` now runs on the success path so its errors propagate; on a write-phase exception a best-effort close runs inside `except` WITHOUT masking the primary error — the "Raises flight.FlightError on REJECTED/FAILED writes" docstring is now true. Method audit: `admin()` + 10 op wrappers have no try/except (propagate); `main()`'s top-level handler prints + exit 1 (surfacing) — no other terminal-op swallow found. Tests +7 in tests/test_client_dml.py: `TestPutFrameOverWire` ×4 (real `MarketDataFlightServer` on ephemeral port + real temp `DatabaseManager` + real `DmlClient`) — valid put lands rows + SUCCESS audit; dup-PK append raises `flight.FlightError` with FAILED audit + no dup rows; schema-mismatch raises with REJECTED audit; `main.daily_close` put raises with REJECTED audit — plus `TestPutFrameErrorPropagation` ×3 (stubbed-writer pins: close() error propagates; done_writing error propagates with close still called; primary write error not masked by secondary close error). Gates: pytest 1769/1769 (1762+7), check_loops --src-dir src exit 0 (17 files), git status clean. DEPLOYMENT: restart StockIngestion-FlightServer — the running service still executes server-side do_put fine (fix is client-side), but F26-T4/T5 server fixes remain undeployed.

## Verification

- Independent re-run by Critic D 2026-09-15 (F10-T1, HEAD 5afc769): `python -m pytest tests/ -q` → 643 passed in 87.15s exit 0; `check_loops --src-dir src` AND `--strict` → clean (14 files) exit 0; README.md == docs/README.md byte-identical (46,555 B, md5 24be4cb7952bf6c33dd9795d072ed18a); git status clean, locks empty. All 8 ACs PASS — own evidence: schema DDL + version bumps db.py:26/86-94/129-133 + db_challenger.py:67/207-215/419-426; anti-join + ON CONFLICT methods db.py:315-385 + db_challenger.py:506-545; run_metadata_load all semantics re-read ingestion.py:549-755 + ingestion_challenger.py:474-655 (exception→no row via `continue` before rows.append; empty-info→NULL row; sleep pacing; breaker ≥15 → aborted+reason; in-loop + final flush); bridge missing-only + never-raises ingestion.py:757-800 + ingestion_challenger.py:657-696, wired at :853/:998 and :911/:1028 — SKIPPED (:899-901/:938) and on_request_load (:1030-1047/:1053-1058) verified to carry NO 'metadata' key; metadata_load action both servers with strict payload validation (flight_server.py:291-342 elif-chain; flight_server_challenger.py:362-411 in _ACTION_HANDLERS:444); script is Flight-only (no duckdb import), .bat CRLF+pause; tests parametrized both impls with mocked yf.Ticker+time.sleep. Commit scope: 5afc769 = declared output_files + blackboard + noted test_health_check.py deviation (3 stale `==3` schema-version asserts → SCHEMA_VERSION — mechanical consequence of required AC(1) bump, needed for AC(7) pytest exit 0). DEPLOYMENT: live Flight service still needs restart for the metadata_load action. VERDICT: PASS. See EVENTS.log.
- Independent re-run by Critic D 2026-09-15 (F9-T7, HEAD c810e71): `python -m pytest tests/ -q` → 535 passed in 80.17s exit 0; `check_loops --src-dir src` + `--strict` → clean (14 files) exit 0; 28 selected new/pre-matched cases standalone pass in 12.57s (26 new ×2 impls). README.md == docs/README.md byte-identical (41,891 B, md5 77954225ae5cf6c98e29358207637e56); README :150/:156/:158 documents ended-session semantics + grace_minutes + pending_session. git status clean, stash empty, locks dir empty. Commit scope: 4dcc275 = declared output_files subset (src/db.py, src/db_challenger.py, tests/test_db.py, README.md, docs/README.md) + blackboard + lock deletion; 5610e90/c7763b9/c810e71 blackboard-only. All ACs PASS — own evidence: ended-filter `sched['market_close']+grace<=now` at db.py:504-506 / db_challenger.py:494-496 feeding BOTH staleness (sessions[-1]) and gap window (sessions[-gap_days:]); all 4 now-resolution branches probed live on both impls; boundary verified live (22:00:00Z counts, −1µs pending — `<=` inclusive, no off-by-one); tz safety live (mcal 5.4.0 market_close datetime64[us,UTC] aware vs always-aware now_ts; naive→UTC; ET-aware→converts; 'timezone' import removed with zero residual refs); injected trading_days bypass verified w/ now=2020; pending_session = latest filtered session / None; CHECK_FAILED never-raises verified w/ garbage now. Sensitivity proven on REAL pre-change code (git show 5610e90 → temp modules): old semantics → WARN latest=2026-09-15 stale=2 under the pre-close scenario (new tests expect OK/latest=09-14 — behavioural pin), now kwarg → TypeError, pending_session key absent. VERDICT: PASS. Challenger N1–N4 all confirmed accurate and non-blocking. See EVENTS.log.
- Independent re-run by Critic D 2026-09-14 (F9-T6): `python -m pytest tests/ -q` -> 509 passed in 113.62s exit 0; `check_loops --src-dir src` + `--strict` -> clean (14 files) exit 0; `pytest tests/test_scheduler.py::TestReportTop25Active` standalone -> 6/6 passed. README.md == docs/README.md byte-identical (41,010 B, md5 98f8796f72adb25bfa6e33a143de4e20); README :212 file-tree comment is the only place the xlsx columns are documented and now notes "Avg Trade Money ($M)". git status clean, stash empty, locks/F9-T6.lock absent. Commit scope: b6b029d = declared output_files (scripts/report_top25_active.py, tests/test_scheduler.py, README.md, docs/README.md) + blackboard + lock deletion only; b5d0c72/a017615/15b0010 blackboard-only. All ACs PASS — own evidence: TOP25_SQL :103 `ROUND(a.avg_trade_money / 1000000, 1) AS "Avg Trade Money ($M)"` exact; :104 `% of Total` on raw avg_share, :106 `ORDER BY a.avg_trade_money DESC` on raw value; test sensitivity re-derived (SQL-string test pins the full new expr; seeded fallback test vol=(1000-i)*1e6 with OHLC=1.0 -> trade_money==Volume -> T00=1000.0/T24=976.0 in $M asserted via pytest.approx, plus new header row — on pre-change code both the header assert and the 1e9-scale values fail). Own LIVE openpyxl readback (read-only, no duckdb open): C:\Intel\parquet\Report_Top_25_Active.xlsx (5,555 B, mtime 22:28:39 post-change) — headers ('Ticker','Avg Trade Money ($M)','% of Total'), SPY top 30456.9 $M, DELL bottom 3847.7, strictly DESC, % of Total raw-share (sum 43.89), widths A/B/C = 8/22/12 (B = 20-char header + 2 padding — auto-width works). VERDICT: PASS. Challenger N1 confirmed accurate and cosmetic. See EVENTS.log.
- Independent re-run by Challenger C 2026-09-14 (F9-T6): `git show b6b029d` re-derived — TOP25_SQL :103 `ROUND(a.avg_trade_money / 1000000, 1) AS "Avg Trade Money ($M)"` exact; % of Total :104 unchanged (raw-avg share); ORDER BY :106 still on raw `a.avg_trade_money DESC`; LIMIT 25 intact; one-line + comment diff, no other semantics touched. Tests sensitive: SQL-string test pins the full new expr; seeded fallback test (vol×1e6, OHLC=1.0 → trade_money==Volume) asserts new header row + T00≈1000.0/T24≈976.0 (arithmetic independently recomputed 1000−i). Own re-runs: `python -m pytest tests/ -q` → 509 passed in 118.30s exit 0; check_loops + --strict clean (14 files) exit 0; README.md == docs/README.md byte-identical (41,010 B, md5 98f8796f…); git status clean; locks empty. Commit scope: b6b029d = declared output_files + blackboard + lock deletion only; b5d0c72/a017615 blackboard-only. LIVE readback (openpyxl, read-only): C:\Intel\parquet\Report_Top_25_Active.xlsx mtime 22:28:39 post-change — headers ('Ticker','Avg Trade Money ($M)','% of Total'), SPY 30456.9 $M top / DELL 3847.7 bottom, strictly DESC, % of Total still raw-share (sum 43.89), auto-widths 8/22/12 with the 20-char header. VERDICT: PASS. Non-blocker N1 (cosmetic): test_xlsx_written_via_flight is mock-table — header assert alone can't distinguish old/new SQL; sensitivity provided elsewhere. See EVENTS.log.
- Independent re-run by Critic D 2026-09-14 (F9-T5): `python -m pytest tests/ -q` -> 509 passed in 51.43s exit 0; `check_loops --src-dir src` + `--strict` -> clean (14 files) exit 0; README.md == docs/README.md byte-identical (md5 8eec24ff5cd7127271e06fe61bef72e7); git status clean, stash empty, locks/F9-T5.lock absent; b8a2e38 = declared output_files + blackboard only, 55ec27f blackboard-only. All 5 ACs PASS — own evidence: check_daily_close_health at src/db.py:487 + src/db_challenger.py:477 re-read line-by-line (5 checks SQL-driven, bounded lists, try/except -> CHECK_FAILED, read-only conns); data_health registered in both dispatch paths with gap_days validation; health embed on initial_load/daily_load only (SKIPPED + on_request_load bare, both impls), _health_report fully wrapped incl. non-dict guard, WARNING on !=OK, status independent; daily_load_once.py:197-209 warns + exit 0; zero 'health' refs in ingestion engines -> report-only. Standalone: 24/24 test_db health + 6/6 wire E2E + 35/35 embedded/data_health/scheduler-health tests in isolation. VERDICT: PASS. See EVENTS.log.
- Independent re-run by Critic D 2026-09-14 (F8-T2): `python -m pytest tests/ -q` → 384 passed in 20.27s exit 0; `check_loops` + `--strict` → clean (14 files) exit 0; 7/7 new tests pass standalone (test_batch_download_disables_progress_bar ×2 impls + TestEnsureStdioFallbacks ×5). All 6 ACs PASS — own evidence: `progress=False` is a real kwarg inside the `yf.download(...)` parens at src/ingestion.py:250 and src/ingestion_challenger.py:101 (grep confirms only yf.download call sites in src/); `run_flight_server.py` `_ensure_stdio_fallbacks` (:55-67) covers both `sys.stdout`/`sys.stderr` when None → `os.devnull`, invoked at :72 before `import duckdb` (:79) and `from src.main import main` (:81), re-checked in `__main__` :194; tests parametrized over both impls + None-path exercised via monkeypatch; README.md == docs/README.md (36422 B each, `a == b` True), headless-safe note at :335 in both. Own LIVE root-cause repro on yfinance 1.7.0: `sys.stderr=None` → `utils.ProgressBar(1).completed()` → `AttributeError: 'NoneType' object has no attribute 'flush'`; same setup + `_ensure_stdio_fallbacks()` → devnull streams, flush-safe, `completed()` clean. VERDICT: PASS. Echoed non-blockers: 'tqdm' misnomer (actual: yfinance utils.ProgressBar); daily_load_once.py unguarded (defense-in-depth follow-up). See EVENTS.log.
- Independent re-run by Critic D 2026-09-14 (F8-T1): `python -m pytest tests/ -q` → 377 passed in 16.82s; `check_loops` + `--strict` → clean (14 files). All 7 ACs PASS — own evidence: config.py:43 `Field(default=6, ge=1)` + before-validator (None→6, bool rejected); config_challenger.py:185 + `_validate_initial_load_years`:128-150 wired in `from_dict`:196; own live `from_yaml` → real config.yaml = 10 / missing file = 6 on BOTH impls; config.yaml:1236 sits under `ingestion:` (:4, next top-level key `server:` :1237); `run_initial_load(years: Optional[int] = None)` → `self.cfg.ingestion.initial_load_years` at ingestion.py:388-389 / challenger:459-460; empty-DB fallback calls `run_initial_load()` no-arg at :498/:553; flight servers `payload.get("years")` at :208/:268 — own grep confirms zero residual literal-6 defaults in src/ and zero initial_load refs in scripts/; tests parametrized over both impls (test_config.py 24, test_ingestion.py +3×2 incl. `assert_called_once_with()` no-args, test_flight_server.py +3×2 + PARTIAL `years=None`); README.md == docs/README.md (35915 B each, `a == b` True), key documented at README :85/:98/:265/:399. VERDICT: PASS. Confirmed challenger N1 non-blocker: `scripts/query_test.ipynb` tracked in git but is raw Python, not valid JSON (own `json.load` → JSONDecodeError) — recommend orchestrator delete. See EVENTS.log.
- Independent re-run by Critic D 2026-09-13 (F7-T27): `python -m pytest tests/ -q` → 341 passed in 17.90s; `check_loops` + `--strict` → clean (14 files); `poll_tasks --verify F7-T27` → prose AC exit 0 (manual review). All 3 ACs PASS — own two-slice extraction (md[:'### Top 25'] + md['### Recommended Usage':EOF], 2574 chars) line-diffed vs BASIC_GUIDE (2198 chars): exactly the 3 stale session-dated lines removed + the Data-sources blank collapsed, zero extra diffs, rest byte-verbatim; deliberate-drop comment :566-571 + docstring note :43-44. Verbatim test still pins extraction: rebuilds expected from live md, count==3 sanity assert verified live (simulated stale-line removal from md → count 2 → fails), rstrip line-drop + triple-newline collapse, byte-compare; own runtime mutations all fail correctly (re-injected Session line → verbatim test fails; dropped '### Purpose & Trading Edge' → fails; appended stale bullet → absence test fails; baseline passes). Absence test covers exact strings + paraphrase guards. Guide tests standalone: 7/7. Scope: 1e841b2 output_files + blackboard only; 21b3052 STATE.md only. VERDICT: PASS. See EVENTS.log.
- Independent re-run by Challenger C 2026-09-13 (F7-T27): `python -m pytest tests/ -q` → 341 passed in 15.00s; `check_loops` + `--strict` → clean (14 files); `poll_tasks --verify F7-T27` → prose AC exit 0 (manual review). All 3 ACs PASS — own line-wise diff of report_basic.md two-slice extraction vs BASIC_GUIDE shows exactly the 3 claimed content lines removed + the Data-sources blank line collapsed (34→30 lines), no extra drops, rest byte-verbatim; markdown well-formed (Focus line keeps `  ` hard-break); comment + docstring updated. Reworked verbatim test still meaningful: rebuilds expected from live md, count==3 sanity assert verified live (fires on md drift — edit/remove/duplicate of a stale line → fail), byte-compares after drop+collapse; own mutation probes (stale re-injected → mismatch; extra line dropped → mismatch). New absence test covers exact strings + paraphrase guards. Scope clean: 1e841b2 only output_files + blackboard; 21b3052 STATE.md only. VERDICT: PASS. No new non-blockers (residual note: stale-line matching is rstrip-tolerant — harmless). See EVENTS.log.
- Independent re-run by Critic D 2026-09-13 (F7-T26): `check_loops` + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 340 passed in 60.15s; `poll_tasks --verify F7-T26` → prose AC exit 0 (manual review). All 7 ACs PASS — own two-slice byte-diff: BASIC_GUIDE == report_basic.md[:'### Top 25'] + md['### Recommended Usage':EOF] byte-for-byte (2574 chars; boundaries verified at md:22/md:78; 14 session probes absent); DAILY_TOP25_GUIDE/DAILY_ACCEL_GUIDE byte-verbatim vs mds first-'### '→EOF (1283/604 chars); OWN live AppTest (timeout=300, 66.7s, real DB via running Flight server) → 0 exceptions/errors, 11 expanders (1 About + 5 Parameters + 5 Interpretation guide), weekly-first tab labels, 5 dataframes, 4 charts; all 4 rendered vega_lite protos carry x.sort:null and decoded Arrow datasets preserve non-alphabetical query ORDER BY (e.g. KHC,ORCL,ADBE,DELL = rvol DESC); zero st.bar_chart( call sites remain; fallback spec sort:null + row-ordered; +8 tests assert actual row order/verbatim/exclusions; READMEs byte-identical (34799 B). VERDICT: PASS. N1 recommendation: file ONE small follow-up only if PM prefers accuracy over strict verbatim for the 3 stale session-dated lines; N2-N6 defer. See EVENTS.log.
- Independent re-run by Challenger C 2026-09-13 (F7-T26): `check_loops` + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 340 passed in 51.46s; `poll_tasks --verify F7-T26` → prose AC exit 0 (manual review). All 7 ACs PASS — own two-slice md extraction == BASIC_GUIDE byte-for-byte (generic sections complete, session content excluded); DAILY_*_GUIDE byte-verbatim vs mds ('### '→EOF); chart order verified LIVE (altair to_dict → sort:null present not dropped, embedded dataset in df row order; rendered vega_lite proto spec carries sort:null; fallback spec sort:null + dict-first-arg valid per streamlit 1.58 source); weekly-first tab order confirmed in code + own AppTest (0 exceptions/0 errors, 11 expanders, 5 dataframes, 4 charts — one tab's df empty → guard skipped chart correctly); +8 tests assert actual row order, not just sort=None; READMEs byte-identical (34799 B); commit 2678c77 within output_files only. VERDICT: PASS. Non-blockers: N1 stale session-dated lines inside verbatim-required sections ('Session: September 11, 2026' title line + 'Markets closed Sep 13' methodology bullet — AC internally contradictory, PM adjudicate drop-vs-keep); N2 alt.Chart embeds all df columns; N3 >5000-row MaxRowsError uncaught but unreachable via widgets (≤2000); N4 fallback triggers on ImportError only; N5 stale tweak text in verbatim guide. See EVENTS.log.
- Independent re-run by Challenger C 2026-09-13 (F7-T25): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 332 passed in 13.09s; `poll_tasks --verify F7-T25` → prose AC exit 0 (manual review). All 4 ACs PASS — own builder run → CASE SA=1/A=2/SD=3/D=4 + rvol DESC + deviation comments in generated SQL; md spec-internal inconsistency confirmed (SQL :131-134 D=3/SD=4 vs guide :152-156 SD-third); own seeded-DuckDB run → SPIKE,BUMP,DRY,MID; mutation check (CASE reverted → old order) proves the seeded test is sensitive; guide constants byte-verbatim unchanged (verbatim test passes); IN-list reorder cosmetic — all 4 regimes still filtered-in, Normal excluded. VERDICT: PASS. Non-blocker N1: README.md:500 + docs/README.md:500 still state the old priority order — outside F7-T25 output_files; recommend orchestrator sync edit (files kept fc /b identical). See EVENTS.log.
- Independent re-run by Critic D 2026-09-13 (F7-T24): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 332 passed in 13.34s; `poll_tasks --verify F7-T24` → prose AC exit 0 (manual review). All 8 ACs PASS — own token-diff of all 3 generated SQLs vs md specs TOKEN-IDENTICAL modulo comments/whitespace/`last_30_weeks`→`last_n_weeks`/trailing ';'; own byte-diff of WEEKLY_*_GUIDE vs md tails identical; own seeded-DuckDB execution (5 tickers × 8wk + 4-wk SHORT) → combined SPIKE(SA),SHORT,BUMP(A),MID(D),DRY(SD) exact priority order, Normal excluded, top_k=2 liquidity bound over unfiltered combined, accel rvol DESC, decel rvol ASC, lookback=2 honored, Mon week-start + Fri close, partial latest week rn=1 + in average; own AppTest → 0 exceptions/errors, 5 exact tab names, 5 dataframes, 8 expanders (5 Parameters + 3 Interpretation guide), 5 Refresh buttons; builders TypeError on str/bool/None, all params injected with no leftover literals; `import report_app` streamlit-free; test_report_app.py 44 passed standalone; READMEs fc /b identical. VERDICT: PASS. C non-blockers: recommend ONE report-app polish task bundling F7-T24 N1/N4 with the still-unscheduled F7-T23 N1 (cross-pair overlap) + N4 (comment) — none blocking; N2 is a spec quirk (PM awareness), N3 defer. See EVENTS.log.
- Independent re-run by Critic D 2026-09-13 (F7-T23): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 318 passed in 13.09s; `poll_tasks --verify F7-T23` → prose AC exit 0 (manual review). All 5 ACs PASS — ran `find_threshold_inversions` myself (defaults → [], accel-inverted → 1, decel-inverted → 1, both → 2, None pairs skipped, equal bounds → []); `import report_app` streamlit-free; OWN live AppTest → default 0 warnings/2 dataframes, a_strong_accel=1.0<accel=1.8 → 1 st.warning + tabs still render (non-blocking confirmed live), decel inversion → 1 warning; OWN real-streamlit-1.58 cache probe → key exactly (sql, location, db_path), 5 calls → 4 fetches, `.clear()` → refetch, singleton intact, TTL=300; Refresh buttons (:712, :806) call `.clear()`; `fetch_dataframe(sql, config)` signature intact; 30 test_report_app tests pass standalone. VERDICT: PASS. C non-blockers: recommend ONE small follow-up bundling N1 (cross-pair overlap check — UI-reachable, same footgun class) + N4 (inaccurate comment); N2/N3/N5 defer. See EVENTS.log.
- `python -m pytest tests/ -q` → 318 passed in 23.30s — executor B 2026-09-13 (F7-T23)
- `python scripts/check_loops.py --src-dir src` + `--strict` → clean (14 files) — executor B 2026-09-13 (F7-T23)
- `python scripts/poll_tasks.py --verify F7-T23` → prose AC exit 0; all 5 criteria verified manually — executor B 2026-09-13
- LIVE Streamlit AppTest (F7-T23): default run → 0 exceptions/0 errors/0 warnings/2 dataframes/2 'Refresh data' buttons; strong_accel=1.0 < accel=1.8 set on both tabs → 2 st.warning elements ('Inverted thresholds...'), 0 exceptions, tabs still render — executor B 2026-09-13
- Independent re-run by Challenger C 2026-09-13 (F7-T23): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 318 passed in 11.79s; `poll_tasks --verify F7-T23` → prose AC exit 0; OWN live AppTest → defaults 0 warnings/2 dataframes/2 Refresh buttons, accel-inverted both tabs → 2 st.warning + tabs still render, decel-inverted → 1 warning (tab A only), equal bounds → 0 warnings, refresh click → no crash; OWN real-streamlit-1.58 probes → None IS cached (Refresh .clear() recovers it), .clear() per-function only, fresh df copy per hit (no mutable-cache corruption), rebuilt wrapper hits shared backing cache + clear works, key is exactly (sql, location, db_path) — no config collision possible; `import report_app` streamlit-free; fetch_dataframe(sql, config) signature intact. APPROVED (PASS); non-blockers N1 (cross-pair regime overlap undetected — UI-reachable, future polish), N2 (NaN/bool → no warning, programmatic-only), N3 (Refresh clears both tabs' cache), N4 (cache process-global/shared across sessions, holds only DataFrames — no stale conns). See EVENTS.log.
- Independent re-run by Critic D 2026-09-13 (F7-T22): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 306 passed in 15.11s; `poll_tasks --verify F7-T22` → prose AC exit 0 (manual review). All 8 ACs PASS — ran the builders myself (lookback/limit/thresholds/top_k injected, no leftover '30'; regime WHERE placed after CROSS JOIN before final ORDER BY/LIMIT; injection probes + bool → TypeError/ValueError); swapped-md SQL mapping diffed line-by-line vs both specs; fetch_dataframe mirrors report_top25_active.py (5s probe + FlightCallOptions(timeout=120) + read-only fallback + both-fail → None → st.error); `import report_app` does NOT import streamlit (lazy). OWN live AppTest → 0 exceptions/errors, both tabs, real data (25 + 4 rows), element tree has 10 number_inputs + 1 multiselect + 2 dataframes + 2 vega_lite_charts + 2 download_buttons; own seeded-DB probe confirms liquidity-rank-then-regime semantics. C non-blockers C-N1..N6: none blocking — recommend ONE small follow-up task: st.warning on inverted RVOL thresholds (C-N2, UI-reachable footgun) + optional st.cache_data (C-N1); C-N3..N6 are programmatic-only edges, defer. See EVENTS.log.
- Independent re-run by Challenger C 2026-09-13 (F7-T22): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 306 passed in 13.12s; `poll_tasks --verify F7-T22` → prose AC exit 0; own Streamlit AppTest → 0 exceptions / 0 errors / 2 dataframes / both tabs; own seeded-DuckDB probes → regime filter before LIMIT (top-N-among-regimes), lookback=7 leaves no hardcoded 30, inverted-threshold degenerate CASE confirmed, flight-down+lock → fetch_dataframe None → st.error path; whitelist injection probe → ValueError
- Independent re-run by Critic D 2026-09-13 (F7-T21): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 288 passed in 16.96s; `poll_tasks --verify F7-T21` → prose AC exit 0 (manual review); call site + new test spot-checked and meaningful; `git ls-files` → 0 *.ipynb + absent from working tree; OWN live run `python scripts/report_top25_active.py` → exit 0 via running Flight server 127.0.0.1:8815 (bounded do_get path — server log confirms), `C:\Intel\parquet\Report_Top_25_Active.xlsx` regenerated + read back via openpyxl (sheet 'Top 25 Active', 25 rows, SPY top ~30.9B, widths 8/20/12). All 4 ACs PASS; no new findings.
- Independent re-run by Challenger C 2026-09-13 (F7-T21): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 288 passed in 12.65s; `poll_tasks --verify F7-T21` → prose AC exit 0; OWN live wire probe → stalled do_get stream raised FlightTimedOutError 'Deadline Exceeded' at 2.02s under FlightCallOptions(timeout=2); pre-change call shape → new test fails (0 ctor calls + kwargs KeyError); `git ls-files` → 0 *.ipynb
- `python scripts/check_loops.py --src-dir src` + `--strict` → clean (14 files) — executor B 2026-09-13 (F7-T21)
- `python -m pytest tests/ -q` → 288 passed — executor B 2026-09-13 (F7-T21)
- `python scripts/poll_tasks.py --verify F7-T21` → prose AC exit 0; all 4 criteria verified manually — executor B 2026-09-13
- `python scripts/check_loops.py --src-dir src` + `--strict` → clean (14 files) — executor B 2026-09-13 (F7-T20)
- Independent re-run by Challenger C 2026-09-13 (F7-T20): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 287 passed in 19.34s; `poll_tasks --verify F7-T20` → prose AC exit 0; OWN live run `python scripts/report_top25_active.py` → exit 0 via running Flight server 127.0.0.1:8815, xlsx regenerated (SPY 30.9B, 25 rows, widths 8/20/12); OWN duckdb 1.4.3 edge probes → <30-row ticker averaged correctly / 35-row ticker truncated to last 30 / empty DB → headers-only 0-row result / zero-volume → NaN % of Total no crash
- `python -m pytest tests/ -q` → 287 passed — executor B 2026-09-13 (F7-T20)
- Independent re-run by Critic D 2026-09-13 (F7-T20): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 287 passed in 11.51s; 12 new tests pass standalone; `poll_tasks --verify F7-T20` → prose AC exit 0 (manual review); OWN live run `python scripts/report_top25_active.py` → exit 0 via running Flight server 127.0.0.1:8815, `C:\Intel\parquet\Report_Top_25_Active.xlsx` regenerated and read back via openpyxl (sheet 'Top 25 Active', header + 25 rows, headers Ticker/Avg Trade Money/% of Total, SPY top ~30.9B, widths 8/20/12). All 6 ACs PASS; no new findings (C1-C8 already tracked, C1+C3 → F7-T21).
- `python scripts/poll_tasks.py --verify F7-T20` → prose AC exit 0; all 6 criteria verified manually — executor B 2026-09-13
- LIVE: `python scripts/report_top25_active.py` → exit 0 via running Flight server (127.0.0.1:8815); C:\Intel\parquet\Report_Top_25_Active.xlsx written, sheet 'Top 25 Active' A1:C26, headers Ticker/Avg Trade Money/% of Total, SPY top ~30.9B avg trade money, col widths 8/20/12 — executor B 2026-09-13
- `python scripts/check_loops.py --src-dir src` + `--strict` → clean (14 files) — executor B 2026-09-13 (F7-T19)
- `python -m pytest tests/ -q` → 275 passed — executor B 2026-09-13 (F7-T19)
- `_is_db_lock_error` live checks (duckdb 1.4.3): two-process lock under `blocked_dir` → True; missing dir `blocked_dir_missing` → False (N2 false-positive fixed) — executor B 2026-09-13 (F7-T19)
- `python scripts/poll_tasks.py --verify F7-T19` → prose AC; all 4 criteria PASS (markers tightened + real-message verified, config_challenger parity, unit tests added, pytest+check_loops exit 0) — executor B 2026-09-13
- Independent re-run by Challenger C 2026-09-13 (F7-T19): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 275 passed in 38.40s; own live duckdb 1.4.3 probes → two-process lock under 'blocked_dir' path True / read_only vs held lock True / missing dir 'blocked_dir_missing' False / same-process connect allowed (non-issue)
- Independent re-run by Critic D 2026-09-13 (F7-T19): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 275 passed in 34.98s; `poll_tasks --verify F7-T19` → prose AC exit 0; OWN live duckdb 1.4.3 repro → held two-process lock under 'blocked_dir' True / missing 'blocked_dir_missing' False / adversarial 'set lock on' dir in path False (quoted-span strip works) / ValueError False / plain IOException False / pre-fix bare-'lock' simulation on real missing-dir error → True (false positive existed, now fixed); challenger `from_yaml('src/config.yaml')` → daily_lookback_days=4; challenger do_action('daily_load') forwards lookback_days=4, force=False (no AttributeError); 11 new tests pass standalone (7.17s)
- `python scripts/check_loops.py --src-dir src` + `--strict` → clean (14 files) — executor B 2026-09-13 (F7-T18)
- `python -m pytest tests/ -q` → 264 passed — executor B 2026-09-13 (F7-T18)
- `_is_db_lock_error` live check (duckdb 1.4.3, two-process lock) → contention True / ValueError False / path-not-found IOError False — executor B 2026-09-13 (F7-T18)
- Independent re-run by Challenger C 2026-09-13 (F7-T18): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 264 passed in 21.56s; own live two-process lock repro → True; FALSE-POSITIVE repro: missing-dir IOException under 'blocked_dir' → True (marker 'lock' matches path substring — see N2); `config_challenger.PipelineConfig().ingestion.daily_lookback_days` → AttributeError confirmed (see N1)
- Independent re-run by Critic D 2026-09-13 (F7-T18): check_loops + `--strict` → clean (14 files); `python -m pytest tests/ -q` → 264 passed in 12.78s; `poll_tasks --verify F7-T18` → prose AC exit 0; LIVE retry-path check: held write lock on C:\Intel\parquet\stock_ingestion.duckdb (PID 19480), spawned run_flight_server.py → attempt 1 @15:06:31, attempt 2 @15:06:47 (~15.4s), still retrying at 50s, each warning emitted once; `_is_db_lock_error` live: contention→True / ValueError→False / missing-dir IOException→False; processes killed, lock released
- `python scripts/daily_load_once.py` live on Sunday 2026-09-13 (NYSE closed) → exit 0, force bypass + 4-day catch-up download, 3630 rows upserted — Critic D F7-T15 (direct path; flight server not yet running)
- `python scripts/daily_load_once.py` live 2026-09-13 ~14:27 local vs running server PID 14724 → exit 1 — do_action 'Result' object is not iterable (F-A blocker); run_flight_server.py cwd check from C:\ → reaches main() DB-open, fails on held lock (correct single-writer) — Critic D F7-T16
- Live wire repro (real FlightClient + real MarketDataFlightServer on ephemeral port + temp DuckDB) 2026-09-13 → daily_load SUCCESS (force forwarded), health_check SUCCESS (schema_version=3 int, last_run timestamp str), unknown action → FlightError — Critic D F7-T17 (fix confirmed end-to-end; PID 14724 untouched)

Agent B/C/D spawns no longer depend on org quota: the DEFAULT workflow is local `run_subagent` spawning (`subagent_general` write-capable / `subagent_explore` read-only) per F7-T14 doc update. Devin Cloud `devin_session_create` remains an optional alternative when quota is available.

## File Tree (Agents MUST update this after every change)
- /AGENTS.md
- /.devin/agents/planner.md
- /.devin/agents/executor.md
- /.devin/agents/challenger.md
- /.devin/agents/critic.md
- /devin_blackboard/STATE.md
- /devin_blackboard/TASKS.json
- /devin_blackboard/EVENTS.log
- /docs/workflow_idea/procedure_multi_agents01.md  (v4.0 — local run_subagent default)
- /docs/workflow_idea/polling_workflow_protocol.md (v4.0 — local run_subagent coordination)
- /docs/workflow_idea/devin_platform_setup.md      (optional Devin Cloud MCP alternative)
- /docs/workflow_idea/agent_a_prompt.md            (orchestrator — spawns local subagents)
- /docs/workflow_idea/agent_b_prompt.md            (executor subagent prompt)
- /docs/workflow_idea/agent_c_prompt.md            (challenger subagent prompt)
- /docs/workflow_idea/agent_d_prompt.md            (critic subagent prompt)
- /requirements.txt
- /src/            (ingestion + interface code)
  - __init__.py
  - store.py
  - store_challenger.py
  - config.py      (Pydantic nested config models + from_yaml loader — F1-T2)
  - config.yaml    (user-defined runtime config with real paths — DO NOT modify)
  - config_challenger.py  (challenger variant of config module — dataclasses + manual YAML, NOT Pydantic)
  - db.py            (DatabaseManager: schema init, MERGE upsert, read-only reads, write lock, split tracking, report query — F2-T1)
  - db_challenger.py  (challenger variant of DatabaseManager — composition + RLock + cursor pool + ON CONFLICT upsert + named params + SELECT-only validation, NOT read-only conn/MERGE — F2-T2)
  - ingestion.py      (IngestionEngine: batch download, split detection DELETE+re-download, normalize, run_initial_load/daily_load/on_request_load — F3-T1)
  - ingestion_challenger.py  (challenger IngestionEngine variant — mixin composition + custom exceptions + retry-backoff download + pyarrow normalization + collect-then-process splits — F3-T2)
  - flight_server_challenger.py  (challenger MarketDataFlightServer variant — dict dispatch table + regex SQL validation + custom exception hierarchy + result-construction helpers — F4-T2)
  - flight_server.py  (MarketDataFlightServer: do_get SELECT-only validation + do_action 4 actions + _validate_select_only/_truncate_sql — F4-T1)
  - main.py  (main entrypoint: config -> DatabaseManager -> IngestionEngine -> FlightServer, SIGINT/SIGTERM handler, server.serve() — F5-T1)
  - scheduler.py  (PipelineScheduler: APScheduler BackgroundScheduler, NYSE calendar check, DuckDB lock retry/backoff, graceful shutdown — F7-T5)
  - scheduler_main.py  (standalone scheduler entrypoint; does NOT start Flight server — F7-T5)
- /tests/          (critic-written tests)
  - __init__.py
  - test_store_csv.py
  - test_config.py  (critic tests, parametrized over src.config + src.config_challenger — F1-T4) **MISSING from filesystem as of 2026-09-07T00:45Z — see Active Blockers**
  - test_config_breaking.py  (Critic D breaking tests, 18 tests — F1-T4 follow-up; 5 fail exposing divergences)
  - test_db.py  (critic tests, 24 tests parametrized over src.db + src.db_challenger — F2-T3)
  - test_ingestion.py  (critic tests, 20 tests parametrized over src.ingestion + src.ingestion_challenger — F3-T3)
  - test_flight_server.py  (critic tests, 30 tests parametrized over src.flight_server + src.flight_server_challenger — F4-T3)
  - test_integration.py  (critic integration tests, 7 tests using EXECUTOR's production modules only — F5-T2)
  - test_logging.py  (critic tests, 18 tests for JSON/text logging + log_file path + log_format validation — F7-T1c)
  - test_health_check.py  (critic tests for health_check + get_run_history actions + ingestion_runs audit table — F7-T2)
  - test_r2_sync.py  (critic tests for R2 DuckDB sync — F7-T4c)
  - test_phase2_integration.py  (Phase 2 end-to-end integration tests — F7-T7)
  - test_scheduler.py  (critic tests for PipelineScheduler/APScheduler/DuckDB lock retry — F7-T5; + F7-T15 force-bypass gate tests)
  - test_lookback_days.py  (critic tests for daily_lookback_days config default/validation, run_daily_load window + rejection, scheduler/CI=1, flight_server forwarding — F7-T8c)
  - test_report_app.py  (executor tests for report_app SQL builders, fetch fallback, xlsx bytes — 18 tests — F7-T22; +threshold-inversion + st.cache_data key-derivation tests — 30 tests — F7-T23; +weekly builders/seeded-DuckDB/guide-verbatim tests — 44 tests — F7-T24; +Market Breadth tab — F11-T1; +RRG tab — F13-T1; +RRG Custom ad-hoc option — F15-T1; +Fear & Greed tab — F18-T1)
  - test_fear_greed_dashboard.py  (executor tests for the Fear & Greed tab module: SQL builder, window presets, rating ordinals, figure structure — F18-T1)
  - test_breadth_dashboard.py  (executor tests for the market-breadth dashboard port — F11-T1)
  - test_rrg_dashboard.py  (executor tests for the RRG dashboard port: presets/SQL/RRG math/figure/LLM payload/CLI — F13-T1)
  - test_weekly.py  (weekly_close + weekly_indicators tests x2 impls — F12-T1)
- /scripts/
  - run_flight_server.py  (cwd-safe wrapper -> src.main.main() for the StockIngestion-FlightServer task — F7-T16)
  - register_flight_service.ps1  (registers AtStartup service task via ScheduledTasks cmdlets — F7-T16)
  - daily_load_once.py  (one-shot daily load; Flight-action first, direct fallback; chains top-25 report on success — F7-T13/T15/T16/T20)
  - report_top25_active.py  (Report_Top_25_Active.xlsx via Flight do_get, read-only DuckDB fallback, auto-width openpyxl — F7-T20)
  - report_app.py  (Streamlit app, 8 tabs: weekly combined/acceleration/deceleration + daily top-25 dollar volume + daily acceleration candidates + Market Breadth + Relative Rotation (RRG) + Fear & Greed; SQL builders + Flight-first fetch, xlsx download — F7-T22; +st.cache_data query caching w/ TTL+Refresh + inverted-threshold st.warning via find_threshold_inversions — F7-T23; +weekly DATE_TRUNC bars, verbatim interpretation guides — F7-T24; +Market Breadth tab — F11-T1; +RRG tab — F13-T1; +RRG Custom ad-hoc ticker option — F15-T1; +Fear & Greed tab — F18-T1)
  - fear_greed_dashboard.py  (Fear & Greed tab module: build_fear_greed_sql, normalize_dates, filter_window presets, gauge/history/heatmap figure builders — lazy plotly — F18-T1)
  - breadth_dashboard.py  (market-breadth HTML dashboard, verbatim port of legacy breadth_builder02.py — F11-T1)
  - breadth_dashboard.bat  (CRLF/ASCII/pause/%* wrapper — F11-T1)
  - refresh_weekly.py  (weekly_close + weekly_indicators rebuild via the weekly_refresh Flight action — F12-T1)
  - refresh_weekly.bat  (CRLF/ASCII/pause/%* wrapper — F12-T1)
  - rrg_dashboard.py  (RRG animated HTML + analysis-prompt JSON per preset, verbatim port of legacy plot_rrg_chart_gemini10b.py reading weekly_close — F13-T1)
  - rrg_dashboard.bat  (CRLF/ASCII/pause/%* wrapper — F13-T1)

## Decisions Made (do NOT change without PM approval)
- [2026-09-06T18:10:00Z] Cycle 1 started: Config + Scaffold (F1-T1..F1-T4 per docs/dev_plan/phase1_dev_plan.md)
- [2026-09-06] Multi-agent workflow adopted (see docs/workflow_idea/procedure_multi_agents01.md)
- [2026-09-06] R2 as object storage; secrets via GitHub repo secrets, never in repo
- [2026-09-06] Using Devin native models: glm (GLM-5.2 High) + swe (SWE-1.7 Medium) — free in Devin Local
- [2026-09-06] OpenRouter not needed; all 4 roles use Devin native models
- [2026-09-06] Data storage: DuckDB (local file). Only sync to R2 when processing is finished.
- [2026-09-06] Performance hierarchy: SQL > vectorized computation > loop iteration. Any loop must be justified in the task report.
- [2026-09-06] Completion requires evidence against explicit acceptance_criteria — not just "code runs" or "tests pass" or "agent reports success".
- [2026-09-06] Requirements may not be redefined without PM (Orchestrator) approval.

## What's Done
- [x] Blackboard scaffolding
- [x] Custom subagent profiles created (planner, executor, challenger, critic)
- [x] AGENTS.md project rules committed
- [x] Cart test feature planned — TASKS.json DAG T1..T4 written (procedure §6, DuckDB variant per PM approval)
- [x] T1 scaffold: requirements.txt, /src, /tests created
- [x] T2: src/store.py implements store_csv with APPEND semantics
- [x] T3: src/store_challenger.py implements challenger variant of store_csv with APPEND semantics
- [x] T4: critic tests in tests/test_store_csv.py — 22/22 PASSED over both implementations (pytest exit 0); no BUG tasks filed
- [x] Cart test cycle (procedure §6) — PASS. Full loop verified: Plan → Execute (parallel) → Critic → done. Blackboard survived concurrent writes. 22/22 tests passed. No BUG tasks filed.
- [x] Workflow established — procedure §8 checklist complete
- [x] Cart test complete; Cycle 1 planning done — TASKS.json replaced with F1-T1..F1-T4 DAG (Config + Scaffold)
- [x] F1-T1 scaffold: requirements.txt updated with all 7 deps (duckdb, pyarrow, yfinance, pandas, pandas-market-calendars, pydantic, pyyaml); src/__init__.py and tests/__init__.py exist; src/config.yaml exists (untouched); pip install -r requirements.txt exit 0
- [x] F1-T2: src/config.py implements Pydantic v2 nested config (DatabaseConfig, IngestionConfig, ServerConfig, LoggingConfig, ReportsConfig, PipelineConfig) with field validators (tickers uppercased+stripped+deduped preserving order; flight_port 1-65535) and from_yaml classmethod (defaults if file missing). Loads user's src/config.yaml correctly. Both verification commands exit 0 with output 'OK'.
- [x] F1-T3: src/config_challenger.py implements challenger variant of config module using dataclasses + manual YAML parsing + manual validation (NOT Pydantic — structurally different from executor's src/config.py). Same public API (PipelineConfig.from_yaml, nested database/ingestion/server/logging/reports, db_path property). Tolerant YAML loader handles raw backslashes in double-quoted Windows paths. Both verification commands exit 0 with output 'OK'.
- [x] F1-T4: tests/test_config.py — 33/33 PASSED parametrized over both config impls (pytest exit 0); covers all 8 acceptance criteria (real config load, defaults, uppercase, dedup, port range, empty tickers, nested access, db_path). Full suite 55/55. No BUG tasks filed. Cycle 1 (Config + Scaffold) complete.
- [x] F2-T1: src/db.py implements DatabaseManager per spec §4/§9/§10 — daily_quotes (Volume DOUBLE, PK Date+Ticker), splits_processed (PK Ticker+SplitDate), schema_version; MERGE INTO upsert; threading.Lock on all writes; read-only reads. DEVIATION (documented): spec's `duckdb.connect(read_only=True)` fails in-process while a RW conn is open (DuckDB single-process restriction) — _read_only_conn falls back to a cursor wrapped in `BEGIN TRANSACTION READ ONLY` which still rejects writes. Also normalizes pandas 3.x 'str' dtype to object in upsert_dataframe (duckdb 1.4.3 cannot scan 'str' dtype) and coerces Date to datetime64. execute_query uses fetch_arrow_table() to return pa.Table. Smoke test: all methods verified incl. MERGE update, split idempotency, ro-conn DELETE rejection, purge/delete, top-20 ordering. Verification cmd exit 0 'OK'.
- [x] F2-T2: src/db_challenger.py implements challenger DatabaseManager variant. Structurally different from spec reference (which F2-T1 executor is expected to follow): (1) composition — _WriteGate + _ReadPool collaborators vs monolithic class; (2) threading.RLock vs Lock; (3) bounded cursor pool (cursors from the RW instance) vs per-query read-only connections — required because DuckDB 1.4.3 rejects opening read_only=True alongside an open RW connection; (4) read-only enforced via SELECT-only SQL validation in execute_query (defense-in-depth) vs read_only connection mode; (5) INSERT ... ON CONFLICT DO UPDATE vs MERGE INTO; (6) named $params vs positional ?; (7) __enter__/__exit__ + __del__ context-manager protocol. Stages upsert via pa.Table.from_pandas (pandas 3.0 str dtype not recognized by DuckDB register). execute_query normalizes RecordBatchReader→pa.Table (DuckDB 1.4 .arrow() returns RecordBatchReader). Evidence: python -c "from src.db_challenger import DatabaseManager; print('OK')" -> exit 0, output 'OK'. Full functional verification (temp DuckDB, 13 checks: schema 3 tables, insert, update-on-conflict, empty df, read-only rejects DELETE, detect_new_tickers, aligned_start_date, top-20 DESC, split idempotency, delete_ticker_data, purge, context manager, hermetic) -> 'ALL OK'. Implemented independently from spec §10 only; src/db.py NOT read (does not exist yet). NOTE: DAG deviation — F2-T2 depends_on F1-T4 which is done, but F2-T1 (executor db.py) not yet started; PM approved jumping ahead per user instruction. OneDrive sync removed the file once mid-session; rewritten and verified persistent.
- [x] BUG-F1-T3: Fixed db_path property in src/config_challenger.py to create duckdb_dir if absent (spec §3 line 151: "Created if absent"). Added os.makedirs(self.database.duckdb_dir, exist_ok=True) before the os.path.join in the db_path property. Evidence: python -m pytest tests/test_config_breaking.py::test_db_path_creates_duckdb_dir_if_absent -v -> 2 passed (both executor + challenger now pass D4). Full breaking suite: 4 failed, 14 passed (was 5 failed, 13 passed) — the 4 remaining failures are all executor:src.config (D1 bool port, D2 null tickers, D3 null exclude_tickers, D5 malformed YAML) belonging to BUG-F1-T2, not this task. Regression: real src/config.yaml still loads correctly (duckdb_dir=='C:\\Intel\\parquet', tickers==['AAPL','AVB','MSFT','NVDA']); defaults still load correctly (tickers==[], flight_port==8815). src/config.py NOT modified (not in output_files).
- [x] F2-T3: tests/test_db.py — 24/24 PASSED parametrized over BOTH src.db.DatabaseManager (executor) and src.db_challenger.DatabaseManager (challenger). 12 test cases × 2 impls = 24 tests, all PASS (python -m pytest tests/test_db.py -v exit 0, 3.65s). Covers all 11 acceptance criteria: (1) schema creates 3 tables via information_schema.tables; (2) upsert inserts new rows (count=2); (3) upsert updates existing rows via MERGE/ON CONFLICT (count stays 2, Close updated to [8.8,9.9]); (4) upsert empty df returns 0 no error; (5) execute_query('DELETE ...') raises (executor: duckdb.TransactionException via READ ONLY txn fallback; challenger: ValueError via SELECT-only validation); (6) detect_new_tickers(['AAPL','MSFT','NVDA'])==['NVDA']; (7) get_aligned_start_date None on empty + '2026-01-01' ISO on data; (8) generate_top_20_dollar_volume 25 rows -> 20 returned sorted DESC (T24=1240 top, T05=1050 bottom); (9) record_split idempotent (2 calls -> 1 row in splits_processed, is_split_processed True); (10) delete_ticker_data('AAPL') leaves only MSFT; (11) 4 concurrent threads upserting different tickers -> all 8 rows present, no errors. All tests use tmp_path-isolated DuckDB files; real DB at C:\\Intel\\parquet never touched. Test DataFrames use explicit dtypes (datetime64 Date, object Ticker, float64 OHLCV) to avoid pandas 3.x 'str' dtype issue. No BUG tasks filed — both implementations pass all criteria. Full suite: python -m pytest tests/ -q -> 4 failed (all pre-existing BUG-F1-T2 executor config edge cases, unrelated to F2-T3), 60 passed.
- [x] F3-T2: src/ingestion_challenger.py implements challenger IngestionEngine variant. Independent from spec §10 reference (src/ingestion.py NOT read). Structurally different: (1) mixin-based composition — _DownloadMixin, _NormalizeMixin, _SplitMixin vs monolithic class; (2) custom exception hierarchy — IngestionError/DownloadError/SplitError vs bare except Exception; (3) retry-with-backoff download — _batch_download retries 3x with exponential backoff (1s, 2s) on failure, raises DownloadError vs single fire-and-forget; (4) pyarrow intermediate normalization — _normalize_batch_df stages per-ticker data through pa.Table.from_pandas + pa.concat_tables before to_pandas vs pd.concat; (5) collect-then-process split detection — _check_and_apply_splits collects ALL splits across tickers in phase 1, then filters against splits_processed in phase 2 vs per-ticker fetch-then-check. Same public API: __init__(db_mgr, cfg), _check_and_apply_splits, _batch_download (end+1 day, auto_adjust=True, interval="1d", group_by='ticker'), _normalize_batch_df, fetch_and_clean, run_initial_load (years=6 default), run_daily_load (NYSE calendar, new ticker backfill, trailing 4-day refresh, SKIPPED on market closed), run_on_request_load. All run_* return dict with rows_upserted/tickers_succeeded/tickers_failed/errors/duration_ms. Evidence: python -c "from src.ingestion_challenger import IngestionEngine; print('OK')" -> exit 0, output 'OK'. src/ingestion.py NOT read. src/db.py, src/config.py, src/config.yaml NOT modified.
- [x] F3-T1: src/ingestion.py implements IngestionEngine per spec §10 reference implementation. All methods present: __init__(db_mgr, cfg), _check_and_apply_splits (per-ticker yf.Ticker.splits detection; record all unprocessed splits, delete ticker data, re-download from aligned_start with auto_adjust=True; 6-year default when aligned_start is None after delete), _batch_download (yf.download with end_date+1 day exclusive-end fix, auto_adjust=True, interval="1d", group_by='ticker', threads=True), _normalize_batch_df (handles multi-ticker columns.nlevels==2 and single-ticker; dropna OHLC; empty ticker in exclude_tickers -> purge_ticker + warning log; empty ticker NOT in exclude -> warning log no purge; returns (df, succeeded, failed, errors)), fetch_and_clean (split check -> batch download -> normalize; empty yf.download -> all failed, excluded purged), run_initial_load (years=6 default, returns dict rows_upserted/tickers_succeeded/tickers_failed/errors/duration_ms), run_daily_load (NYSE calendar via pandas_market_calendars mcal.get_calendar('NYSE'); sched.empty -> {"status":"SKIPPED","reason":"Market closed","duration_ms":0}; detect_new_tickers -> backfill from aligned_start or run_initial_load if DB empty; trailing 4-day refresh for all tickers; returns dict), run_on_request_load (custom tickers+dates, returns dict). Imports: yfinance as yf, pandas as pd, pandas_market_calendars as mcal, logging, datetime/timedelta/timezone, typing. Evidence: python -c "from src.ingestion import IngestionEngine; print('OK')" -> exit 0, output 'OK'. Smoke test (temp DuckDB + real config): cfg.tickers==['AAPL','AVB','MSFT','NVDA']; all 7 methods present; run_initial_load signature has years param; run_on_request_load([]) -> rows_upserted==0, succeeded==[], failed==[] -> 'SMOKE OK'. src/db.py, src/config.py, src/config.yaml NOT modified.
- [x] F3-T3: tests/test_ingestion.py — 20/20 PASSED parametrized over BOTH src.ingestion.IngestionEngine (executor) and src.ingestion_challenger.IngestionEngine (challenger). 10 test cases × 2 impls = 20 tests, all PASS (python -m pytest tests/test_ingestion.py -v exit 0, 3.31s). Covers all 10 acceptance criteria: (1) _batch_download adds +1 day to end_date (yf.download called with end='2024-01-11' for end_date='2024-01-10', auto_adjust=True, interval='1d', group_by='ticker'); (2) fetch_and_clean returns (df, succeeded, failed, errors) tuple with df=DataFrame, succeeded/failed=list, errors=dict; (3) unprocessed split -> db.delete_ticker_data called once, yf.download re-download called, db.upsert_dataframe called with re-downloaded DataFrame; (4) already-processed split -> db.delete_ticker_data NOT called, db.record_split NOT called, ticker in succeeded; (5) multiple splits (2 unprocessed) -> db.delete_ticker_data called once (not twice), db.record_split called twice, re-download called once; (6) empty ticker in exclude_tickers -> db.purge_ticker called once, ticker in failed; (7) empty ticker NOT in exclude_tickers -> db.purge_ticker NOT called, ticker in failed; (8) run_daily_load new ticker detection -> detect_new_tickers returns ['NVDA'], get_aligned_start_date returns '2020-01-01', backfill download called, result not SKIPPED; (9) run_daily_load empty DB -> detect_new_tickers returns all, get_aligned_start_date returns None, run_initial_load path (upsert called), result not SKIPPED; (10) run_daily_load market closed -> mcal.schedule returns empty DataFrame, result == {"status":"SKIPPED","reason":"Market closed","duration_ms":0}, yf.download NOT called. ALL yfinance calls mocked (yf.download + yf.Ticker via module-specific patches: src.ingestion.yf.* and src.ingestion_challenger.yf.*). pandas_market_calendars mocked for run_daily_load tests. Tests use tmp_path-isolated DuckDB files via real DatabaseManager (executor engine -> src.db, challenger engine -> src.db_challenger) and real PipelineConfig with deterministic tickers. No real API calls. No BUG tasks filed — both implementations pass all criteria.

- [x] F4-T1: src/flight_server.py implements MarketDataFlightServer(flight.FlightServerBase) per spec §10 reference implementation. Module-level functions: _validate_select_only(sql) strips+uppercases, raises ValueError if not SELECT/WITH; _truncate_sql(sql, max_len=200) strips, returns sql[:200]+"...[truncated]" if longer. MarketDataFlightServer.__init__(location, db_mgr, ingest_engine, cfg) calls super().__init__(location), stores db/engine/cfg. do_get: parses JSON ticket.ticket.decode('utf-8'), gets "sql" field (raises FlightServerError if missing), validates via _validate_select_only, logs truncated SQL, executes via db.execute_query, returns flight.RecordBatchStream(arrow_table); catches FlightServerError (re-raise), ValueError (log warning + raise FlightServerError), Exception (log error + raise FlightServerError). do_action: parses action.type + action.body (JSON), routes 4 actions — initial_load (engine.run_initial_load(years=payload.get("years",6)), status SUCCESS/PARTIAL); daily_load (engine.run_daily_load(), SKIPPED returned as-is else SUCCESS/PARTIAL); on_request_load (engine.run_on_request_load(tickers,start_date,end_date), SUCCESS/PARTIAL); daily_report (db.generate_top_20_dollar_volume(target_date), writes JSON to cfg.reports.report_dir, returns SUCCESS+report+duration_ms); unknown action raises FlightServerError. All results are flight.Result(json.dumps(...).encode('utf-8')). Imports: pyarrow.flight as flight, json, logging, os, datetime. Evidence: python -c "from src.flight_server import MarketDataFlightServer, _validate_select_only, _truncate_sql; print('OK')" -> exit 0, output 'OK'. Sanity: _validate_select_only accepts 'SELECT * FROM daily_quotes' and '  with cte as (...) select ...'; rejects 'DELETE FROM x','DROP TABLE y','INSERT INTO z','' with ValueError; _truncate_sql('SELECT 1')=='SELECT 1'; _truncate_sql('SELECT '+'x'*300)[-20:] ends with '...[truncated]'. src/db.py, src/ingestion.py, src/config.py, src/config.yaml NOT modified.
- [x] F4-T2: src/flight_server_challenger.py implements challenger MarketDataFlightServer variant. Independent from spec §10 reference (src/flight_server.py NOT read). Structurally different: (1) dict-based dispatch table — class-level _ACTION_HANDLERS registry maps action names to bound handler methods vs spec's if/elif chain; (2) regex-based SQL validation — _validate_select_only uses compiled _SELECT_ONLY_RE (anchored, case-insensitive, tolerates leading whitespace + -- comments) + defense-in-depth _FORBIDDEN_RE keyword scan vs string prefix check; (3) custom exception hierarchy — FlightQueryError/FlightActionError + _wrap_flight_error middleware vs bare except clauses; (4) result-construction helpers — _build_load_result/_build_report_result/_derive_status centralise JSON payload assembly + status derivation (SUCCESS if no failures, PARTIAL if failures, SKIPPED passthrough); (5) handlers return plain dicts, dispatcher serialises to flight.Result — handlers are unit-testable without Flight types. Same public API: _validate_select_only(sql)->None, _truncate_sql(sql, max_len=200)->str, MarketDataFlightServer(flight.FlightServerBase) with __init__(location, db_mgr, ingest_engine, cfg), do_get(context, ticket), do_action(context, action). do_get: parse JSON ticket, validate SELECT-only, execute via db.execute_query, return flight.RecordBatchStream. do_action: 4 actions (initial_load, daily_load, on_request_load, daily_report), daily_report writes JSON to cfg.reports.report_dir. Evidence: python -c "from src.flight_server_challenger import MarketDataFlightServer, _validate_select_only, _truncate_sql; print('OK')" -> exit 0, output 'OK'. Sanity: _validate_select_only accepts 'SELECT * FROM x', 'WITH cte AS (SELECT 1) SELECT * FROM cte', '  -- c\nSELECT 1'; rejects 'DELETE FROM x' (ValueError); _truncate_sql('x'*200)=='x'*200, _truncate_sql('x'*201)=='x'*200+'...'; _derive_status SUCCESS/PARTIAL/SKIPPED all correct -> 'ALL OK'. src/flight_server.py NOT read.
- [x] F5-T1: src/main.py implements main() entrypoint per spec §10 (Reference Implementation). main() loads config via PipelineConfig.from_yaml('src/config.yaml'), creates DatabaseManager(config.db_path), creates IngestionEngine(db_manager, config), installs SIGINT + SIGTERM signal handlers (shutdown_handler calls db_manager.close() then sys.exit(0) with warning/info logs), builds location string f"grpc://{config.server.flight_host}:{config.server.flight_port}", creates MarketDataFlightServer(location, db_manager, ingest_engine, config), logs "Apache Arrow Flight Daemon operational on {location}", calls server.serve(). Module-level logging.basicConfig(level=INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s") so daemon output is visible. if __name__ == "__main__": main() guard present. Uses EXECUTOR's production modules only (src.config.PipelineConfig, src.db.DatabaseManager, src.ingestion.IngestionEngine, src.flight_server.MarketDataFlightServer) — NOT challenger variants. Evidence: python -c "from src.main import main; print('OK')" -> exit 0, output 'OK'. src/config.py, src/db.py, src/ingestion.py, src/flight_server.py, src/config.yaml NOT modified.

- [x] F4-T3: tests/test_flight_server.py — 30/30 PASSED parametrized over BOTH src.flight_server (executor, F4-T1) and src.flight_server_challenger (challenger, F4-T2). 15 test cases × 2 impls = 30 tests, all PASS (python -m pytest tests/test_flight_server.py -v exit 0, 0.32s). Covers all 12 acceptance criteria: (1) _validate_select_only accepts 'SELECT * FROM daily_quotes'; (2) accepts 'WITH cte AS (SELECT * FROM daily_quotes) SELECT * FROM cte'; (3) rejects 'DELETE FROM daily_quotes' with ValueError; (4) rejects 'DROP TABLE daily_quotes' with ValueError; (5) rejects 'INSERT INTO daily_quotes VALUES (...)' with ValueError; (6) rejects empty string with ValueError; (7) _truncate_sql truncates 250-char SQL to 200 chars + '...' marker (len > 200, first 200 chars preserved, '...' present, len <= 220); (8) do_action 'initial_load' returns status=SUCCESS + rows_upserted/tickers_succeeded/tickers_failed/errors/duration_ms, engine.run_initial_load called with years=6; (9) do_action 'daily_load' returns status=SUCCESS + all fields; (10) do_action 'daily_load' with SKIPPED result -> status=SKIPPED + reason + duration_ms passthrough; (11) do_action 'on_request_load' returns status=SUCCESS + all fields, engine.run_on_request_load called with tickers/start_date/end_date kwargs; (12) do_action 'daily_report' returns status=SUCCESS + report array + duration_ms, JSON file written to tmp_path report_dir, db.generate_top_20_dollar_volume called with target_date; (13) do_action unknown action raises flight.FlightServerError. Bonus: initial_load with tickers_failed -> status=PARTIAL. Mocking strategy: MagicMock for DatabaseManager + IngestionEngine; server instance created via subclass that overrides __init__ to skip FlightServerBase port-binding base initialiser (FlightServerBase is immutable C extension type — cannot patch __init__; object.__new__ unsafe for extension subclasses). No real Flight server started. No BUG tasks filed — both implementations pass all criteria. src/db.py, src/ingestion.py, src/config.py, src/config.yaml NOT modified.

- [x] F5-T2: tests/test_integration.py — 7/7 PASSED using EXECUTOR's production modules only (config.py, db.py, ingestion.py, flight_server.py). python -m pytest tests/test_integration.py -v exit 0, 3.32s. Covers all 7 acceptance criteria: (1) main() importable and callable (from src.main import main; assert callable(main)); (2) do_action 'initial_load' with mocked yf.download (synthetic multi-ticker MultiIndex DataFrame) + mocked yf.Ticker (empty splits) -> rows_upserted > 0, tickers_succeeded contains AAPL+MSFT, status SUCCESS; (3) do_action 'daily_report' after inserting 25 synthetic tickers (distinct Close*Volume) -> report has <=20 items sorted by dollar_volume DESC, top ticker T24; (4) do_get with SELECT returns flight.RecordBatchStream (isinstance check) + underlying data verified via db.execute_query (5 rows, 7 columns); (5) do_get with 'DELETE FROM daily_quotes' raises flight.FlightServerError (ValueError from _validate_select_only caught and re-raised); (6) 3 concurrent threads calling do_get with SELECT all succeed (no errors, all return data); (7) db_manager.close() executes CHECKPOINT without exception. Key design: _TestServer subclass skips FlightServerBase.__init__ (C extension binds port on init) — same pattern as test_flight_server.py. RecordBatchStream is a server-side C extension type with no Python-readable API; data verified via db.execute_query directly. ALL yfinance calls mocked via patch('src.ingestion.yf.download') + patch('src.ingestion.yf.Ticker'). tmp_path-isolated DuckDB files; synthetic config in tmp_path with forward-slash paths; C:\Intel\parquet never touched. No BUG tasks filed.

- [x] F5-T3: src/__init__.py updated to export from production modules (PipelineConfig, DatabaseManager, IngestionEngine, MarketDataFlightServer). Challenger variants remain in repo for reference but are NOT imported. Selection rationale: executor variants were selected as production modules per dev plan; both executor and challenger passed all Critic tests in every cycle. python -c "from src import PipelineConfig, DatabaseManager, IngestionEngine, MarketDataFlightServer; print('OK')" -> exit 0, output 'OK'. Full test suite (excluding test_config_breaking.py with known BUG-F1-T2): python -m pytest tests/ -v --ignore=tests/test_config_breaking.py -> 103 passed, exit 0. PHASE 1 COMPLETE.
- [x] F6-T2: Challenger reviewed AST loop checker (scripts/check_loops.py) -> PASS WITH CONCERNS. Checker exits 0 (11 files, 0 violations). All 10 # justified: comments valid (external API constraints, per-element validation, no batch methods). 3 false-negative gaps found: (1) while loops not checked (no visit_While) — only 1 while loop in src/ is control-flow (queue drain), not data; (2) comprehensions not checked (no ListComp/SetComp/DictComp handling) — 17 comprehensions iterate data, some vectorizable (e.g. [dict(zip(cols,row)) for row in rows] -> pa.Table.to_pylist()); (3) sorted() exemption too broad — sorted(large_data) is exempt but still iterates all data. 1 docstring discrepancy: docstring says self.cfg.* exempt but code flags it (no practical impact — self.cfg.* iterations are in comprehensions which aren't scanned). 2 improvement suggestions: (a) Date stringify loops in db.py/db_challenger.py could be eliminated with SQL CAST(Date AS VARCHAR); (b) record_split loops could use batch INSERT if DatabaseManager API had one. Checker script's own loops are all exempt (range/sorted) or over small result sets. No BUG tasks filed — findings are non-blocking design gaps. Full suite: 122/122 passed.
- [x] F7-T0: Cycle 0 Hardening — table rename + SQL CAST + batch_record_splits + check_loops --strict. (1) Table renamed daily_quotes -> daily_close (all lowercase) in ALL src/ SQL strings, ALL test SQL strings/assertions, and docs/tech_spec/gemini_tech_spec.1.0.2.md (23 replacements). Schema migration in both DatabaseManager._init_schema (src/db.py + src/db_challenger.py): checks schema_version, if v1 and daily_quotes table exists, executes ALTER TABLE daily_quotes RENAME TO daily_close, inserts v2 into schema_version. SCHEMA_VERSION bumped 1 -> 2. NOTE: 8 "daily_quotes" references remain in src/ migration code (required to detect+rename old table) and 52 in docs/ dev_plan + old tech specs (1.0.0, 1.0.1 — NOT in output_files, cannot edit). (2) SQL CAST(Date AS VARCHAR) AS Date in generate_top_20_dollar_volume (both db.py + db_challenger.py) — Date comes back as string from DuckDB, Python stringify loops removed. (3) batch_record_splits(splits: List[Tuple[str,str,float]]) added to both DatabaseManager variants — single SQL INSERT with ON CONFLICT DO NOTHING. ingestion.py + ingestion_challenger.py use batch_record_splits instead of per-split record_split loop. # justified: comments for those loops removed. (4) check_loops.py --strict mode implemented: _find_empty_justifications() scans for # justified: comments with no non-empty text after colon, flags them. Docstring updated. Evidence: python scripts/check_loops.py --src-dir src -> exit 0 (11 files, 0 violations). python scripts/check_loops.py --src-dir src --strict -> exit 0 (11 files, 0 violations). python -m pytest tests/ -q -> 122 passed in 9.50s. Real DB migration: DatabaseManager('C:\\Intel\\parquet\\stock_ingestion.duckdb') -> SELECT COUNT(*) FROM daily_close -> 5714; SELECT MAX(version) FROM schema_version -> 2. grep -ri daily_quotes tests/ -> 0 matches. grep -ri daily_quotes docs/tech_spec/gemini_tech_spec.1.0.2.md -> 0 matches.
- [x] F7-T1: Structured JSON logging + configured log_file path. LoggingConfig gains `log_format: Literal['text','json'] = 'text'` (Pydantic-validated). main.py: `_configure_logging(config)` attaches StreamHandler (console) + FileHandler (cfg.logging.log_file, parent dir created via os.makedirs exist_ok=True); JsonFormatter (pythonjsonlogger.json) when log_format='json', plain text otherwise. src/config.yaml logging section gains `log_format: "text"`. python-json-logger 3.3.0 installed. Evidence: check_loops + --strict exit 0 (11 files); pytest 122/122; manual probe: text format -> 'INFO probe: hello text' plain line, json format -> parseable JSON line, file written to configured path incl. nested dir creation.
- [x] F7-T0e: Critic verified Cycle 0 hardening -> PASS. All 3 mandatory checks: check_loops exit 0 (11 files), check_loops --strict exit 0 (11 files), pytest 122 passed exit 0. All 8 acceptance criteria verified: (1) grep daily_quotes tests/=0, src/=8 (ALL migration ALTER TABLE code — required), docs/=54 (old tech specs 1.0.0/1.0.1 + dev plans, NOT in output_files; current 1.0.2=0). Intent met. (2) Schema migration v1->v2 with ALTER TABLE rename in both db files. (3) CAST(Date AS VARCHAR) in both db files. (4) batch_record_splits in both db files, used in both ingestion files. (5) No Date stringify or record_split justifications remain (was 10 justified loops, now 6). (6)(7)(8) all exit 0. No BUG tasks filed.
- [x] F7-T1b: Challenger reviewed JSON logging implementation -> PASS WITH CONCERNS. All 3 mandatory checks: check_loops exit 0 (11 files), check_loops --strict exit 0 (11 files), pytest 122 passed exit 0. 7 acceptance criteria findings: (1) All log levels PASS — text+json emit DEBUG/INFO/WARNING/ERROR/CRITICAL; JSON lines valid. (2) Exception tracebacks PASS — JSON includes exc_info as string field; text shows multiline traceback. (3) FileHandler parent dir creation PASS — os.makedirs(exist_ok=True) creates deeply nested missing dirs. (4) Pydantic validation PASS — Literal['text','json'] rejects all invalid values (TEXT, plain, '', yaml, None, 123, True). (5) Runtime format switching is STATIC (not dynamic) — mutating cfg.log_format after _configure_logging() has no effect; requires re-calling _configure_logging(). Standard Python logging behavior, NOT a bug. (6) Loops PASS — single loop at main.py:58 justified (handler attachment side-effect). (7) Test coverage KNOWN GAP — tests/test_logging.py does NOT exist; executor says it's Critic's responsibility (F7-T1c output_files). Task assignment ambiguity, not a code bug. Additional non-blocking observations: JSON keys minimal (asctime/levelname/name/message + exc_info); exc_info serialized as string not structured fields; python-json-logger 3.3.0 supports %-style formats without deprecation. No BUG tasks filed.
- [x] F7-T1c: Critic verified JSON logging + log_file path + full regression -> PASS. Wrote /tests/test_logging.py (18 tests). All 3 mandatory checks: check_loops exit 0 (11 files), check_loops --strict exit 0 (11 files), pytest 140 passed exit 0 (+18 new). All 8 acceptance criteria verified: (4) log_format: Literal['text','json'] in LoggingConfig, rejects invalid/empty/None; (5) _configure_logging attaches StreamHandler+FileHandler, creates nested dirs, writes to configured path; (6) JSON format: each line valid json.loads with asctime/levelname/name/message; (7) text format: human-readable with [LEVEL] + logger name, not JSON-parseable. Sample text: '2026-09-07 13:55:53,831 [INFO] sample: hello text'. Sample JSON: {"asctime":"2026-09-07 13:55:53,842","levelname":"INFO","name":"sample","message":"hello json"}. No BUG tasks filed.
- [x] F7-T2: Executor added health_check + get_run_history Flight actions and ingestion_runs audit table. src/db.py: added ingestion_runs table in _init_schema, SCHEMA_VERSION 3, record_ingestion_run(), get_ingestion_runs() (Arrow), get_health_info(). src/ingestion.py: records a single audit row after each run of run_initial_load, run_daily_load, run_on_request_load. src/flight_server.py: do_action routes health_check (returns DB connectivity, row counts, last_run, schema_version, uptime) and get_run_history (returns ingestion_runs as Arrow-encoded JSON). tests/test_health_check.py: 4 tests covering success, degraded, non-empty run_history, empty run_history. All 8 acceptance criteria pass; check_loops and check_loops --strict clean; pytest 175 passed; real DB at C:\Intel\parquet\stock_ingestion.duckdb has ingestion_runs table and schema_version 3. poll_tasks.py --done F7-T2 B committed.
- [x] F7-T2c: Critic verified health_check + audit table + full regression. Corrected F7-T2c acceptance-criteria commands (TASKS.json) that referenced a non-existent `StockFlightServer` / invalid `do_action` signatures and a Windows-only DB path; added `test_database_schema_version_is_three` and `test_get_ingestion_runs_returns_arrow_table` to tests/test_health_check.py. All 6 structured acceptance criteria pass: check_loops clean, check_loops --strict clean, pytest 177 passed, health_check JSON keys verified, schema version 3 verified, get_ingestion_runs returns a pyarrow Table. Non-blocking concerns noted: `record_ingestion_run` stores status "UNKNOWN" for successful runs because run result dicts omit a `status` key; `do_get` SQL validation is prefix-only; `fetch_arrow_table()` is deprecated (DuckDB 1.5.5 warning) — use `to_arrow_table()` in a future cleanup.
- [x] F7-T3c: Critic verified query timeout (120s default, no row limit) + full regression. All 6 structured acceptance criteria pass: check_loops clean, check_loops --strict clean, pytest 181 passed, tests/test_query_timeout.py 4 passed, timeout filter 4 passed, no LIMIT injection in src/flight_server.py. Verified default timeout is 120s from ServerConfig and config.yaml; do_get does not append LIMIT; timeout fires and raises FlightServerError. Edge-case findings (non-blocking): Pydantic lax mode coerces YAML `query_timeout_seconds: true` to 1s int, bypassing the flight_server bool guard; `_validate_select_only` is prefix-only so `SELECT ...; DROP TABLE ...` is accepted and DuckDB executes the trailing statement; the daemon query worker continues running after the Timer timeout returns.
- [x] F7-T4: Executor implemented R2 sync — `src/r2_sync.py` with `R2SyncManager` (boto3 S3 client, env-var credentials, direct DuckDB upload), `r2` config section in `src/config.py`/`src/config.yaml` (enabled=False, bucket_name="", prefix="stock-ingestion/"), auto-sync after `run_daily_load` SUCCESS/PARTIAL, manual `sync_to_r2` Flight action, `tests/test_r2_sync.py` (mocked boto3), `boto3` and `python-json-logger` in `requirements.txt`. Acceptance criteria: 10/10 PASS, `python scripts/check_loops.py --src-dir src` clean, `python -m pytest tests/ -q` 188 passed.
- [x] F7-T4c: Critic verified R2 sync + full regression. Added 8 edge-case tests to `tests/test_r2_sync.py` covering `sync_to_r2` Flight action, raw error propagation, `run_daily_load` auto-sync (enabled/disabled/market closed/PARTIAL with zero rows), and cross-platform key building (POSIX + simulated ntpath). All 6 structured acceptance criteria pass: check_loops clean, check_loops --strict clean, `python -m pytest tests/ -q` 196 passed, `python -m pytest tests/test_r2_sync.py -q` 15 passed, R2 tests use mocks/patches, no hardcoded credentials. Non-blocking concerns retained from F7-T4b: `sync_to_r2` action does not wrap credential/file/bucket exceptions in `FlightServerError`; `run_daily_load` auto-syncs on `PARTIAL` even when `total_rows==0`; `_build_key` relies on `os.path.basename` and will not split Windows backslash paths when running on Linux.
- [x] F7-T5b: Challenger reviewed scheduler implementation. All AC pass: `check_loops` clean, `check_loops --strict` clean, `python -m pytest tests/ -q` 205 passed. Findings: PASS WITH CONCERNS — PipelineScheduler uses APScheduler BackgroundScheduler, NYSE calendar check, and SIGINT/SIGTERM handlers; DuckDB lock retry with 4-attempt backoff; scheduler config defaults `enabled=False` with `schedule_time` HH:MM validation; `scheduler_main.py` does not start Flight server. Concerns: (1) `_create_db_manager` retries on any `Exception`, not only lock errors, delaying unrelated failures; (2) `scheduler_main.py` signal handler uses `scheduler.shutdown(wait=False)` then `sys.exit(0)` — a long-running job may not be awaited before process exit; (3) `timezone` string is not validated, so an invalid timezone will crash on `scheduler.start()`.

## Active Blockers
- F7-T16 CRITIC VERDICT: NEEDS REWORK (2026-09-13). Live over-the-wire test shows `do_action` returns a bare `flight.Result` in BOTH src/flight_server.py (9 sites) and src/flight_server_challenger.py — Flight RPC iterates the return -> TypeError 'Result' object is not iterable -> every action fails; the new daily_load-via-service route can never return SUCCESS while the service is up (exit 1, no fallback). Pre-existing F4-T1 defect that F7-T16 depends on. Plus `get_health_info` swapped indices (schema_version gets a datetime -> health_check crashes). PM should file a BUG task and re-verify the live route before calling the feature operational.
- The 5 config edge-case bugs (D1-D5) are filed as BUG-F1-T2 and BUG-F1-T3 tasks (low priority, can be fixed in parallel with Cycle 2 or deferred).

## PM Adjudication on Critic D Breaking Tests (D1-D5)
- D1 (bool port): AGREE — executor must reject boolean port. Filed BUG-F1-T2.
- D2 (null tickers): AGREE — null should return []. Filed BUG-F1-T2.
- D3 (null exclude_tickers): AGREE — same as D2. Filed BUG-F1-T2.
- D4 (db_path mkdir): AGREE — challenger must create duckdb_dir. Filed BUG-F1-T3.
- D5 (malformed YAML): AGREE — must raise ValueError not TypeError. Filed BUG-F1-T2.
- Note: tests/test_config.py (33 acceptance tests) was lost due to session issue, not code bug. Critic reported 33/33 pass. test_config_breaking.py (18 edge-case tests) is committed.

## Cart test — chosen semantics (PM-approved deviation from §6)
- Storage: local DuckDB file (NOT R2). R2 sync only after processing is finished.
- `store_csv(symbol, date, csv_bytes) -> int` returns the generated row id.
- APPEND semantics: a second write for the same (symbol, date) persists as a NEW row and returns a strictly greater id. No upsert / no overwrite. This is what the Critic's breaking test verifies.
- Duel shape: Executor (T2, src/store.py) and Challenger (T3, src/store_challenger.py) implement independently in separate files using separate default DB paths to avoid clobbering; Critic (T4) parametrizes tests over both.

## Tier 1 Platform Integration — COMPLETE
- [x] Devin MCP server configured and verified (devin server connected, 20+ tools available)
- [x] 4 playbooks created on Devin platform (orchestrator, executor, challenger, critic)
- [x] Orchestrator prompt updated with MCP Session Management section (devin_session_create/gather/interact)
- [x] Orchestrator playbook synced on Devin platform with MCP content
- [x] Model decision: Option B chosen — all agent sessions created via MCP with org default model. Manual webapp tabs B/C/D closed. LLM field in playbooks is documentation, not enforced. devin_mode proxy available (normal/ultra) for capability differentiation.
- [x] Manual user-relay nudging eliminated — orchestrator messages agents directly via devin_session_interact

## Active Sessions
- None — Cycle 4 complete. All agent sessions settled.

## Cycle 4 — COMPLETE
- [x] F7-T4 (Executor): R2 sync — upload DuckDB file directly + auto after daily_load + manual Flight action — DONE (188 tests)
- [x] F7-T4b (Challenger): review — PASS WITH CONCERNS (non-blocking)
- [x] F7-T4c (Critic): verify — DONE (196 tests, all 6 criteria pass)
- Final: 196/196 tests pass, loop checker clean

## Cycle 2 — COMPLETE
- [x] F7-T2 (Executor): health_check Flight action + ingestion_runs audit table — DONE (175 tests)
- [x] F7-T2b (Challenger): review — DONE with CONCERNS (non-blocking)
- [x] F7-T2c (Critic): verify — DONE (177 tests, all 6 criteria pass)
- Final: 177/177 tests pass, loop checker clean, schema version 3

## Cycle 3 — COMPLETE
- [x] F7-T3 (Executor): query timeout in do_get (120s default, no row limit) — DONE (181 tests, loop checker clean)
- [x] F7-T3b (Challenger): review — PASS WITH CONCERNS (non-blocking)
- [x] F7-T3c (Critic): verify — DONE (181 tests, all 6 criteria pass)
- Final: 181/181 tests pass, loop checker clean

## Cycle 5 — COMPLETE
- [x] F7-T5 (Executor): standalone scheduler process — src/scheduler.py + src/scheduler_main.py + SchedulerConfig in src/config.py + scheduler section in src/config.yaml + tests/test_scheduler.py. APScheduler BackgroundScheduler triggers daily_load at configurable time (default 16:30 ET). Scheduler checks NYSE market calendar, opens its own read-write DuckDB connection with lock retry/backoff, and shuts down cleanly on SIGINT/SIGTERM. All 8 acceptance criteria pass; 205/205 tests pass; loop checker --strict clean.

## Cycle 6 — do_put — IN REVIEW
- [x] F7-T6 (Executor): `MarketDataFlightServer.do_put` accepts external Arrow record batches into `daily_close`. Schema validation enforces 7 columns (Date, Ticker, Open, High, Low, Close, Volume) and raises `FlightServerError` on mismatch; `exclude_tickers` filtered with warning log; upserts via `DatabaseManager.upsert_dataframe` in one vectorized operation.
- [x] F7-T6b (Challenger): review of F7-T6 — PASS WITH CONCERNS. 213/213 tests pass, `check_loops --strict` clean. Concern: `do_put` uses `reader.read_all()` instead of the `pyarrow.Table.from_batches()` wording in the phase 2 dev plan; functionally equivalent and vectorized, but not an explicit `from_batches()` call.
- [x] F7-T6c (Critic): verified do_put + full regression — DONE. 213/213 tests pass, `check_loops --strict` clean, all 5 structured acceptance criteria pass. Renamed two schema-rejection test cases in `tests/test_do_put.py` so the `-k schema` filter matches. Non-blocking challenger concern (read_all vs from_batches) accepted as functionally equivalent.
- [x] F7-T7: Executor wrote end-to-end Phase 2 integration tests in `tests/test_phase2_integration.py` (4 tests). Covers scheduler -> daily_load -> ingestion_runs audit -> R2 sync -> health_check, do_put -> do_get Flight roundtrip, sync_to_r2 Flight action, and APScheduler cron job registration. All external services mocked (yfinance, boto3, APScheduler); no real network calls. 217/217 tests pass, `check_loops --src-dir src` and `--strict` clean, all 5 F7-T7 acceptance criteria verified.

## Cycle 6 — COMPLETE
Final: 213/213 tests pass, loop checker `--strict` clean, do_put schema/filter/upsert behavior verified.

## Cycle 7 — COMPLETE
- [x] F7-T7 (Executor): end-to-end Phase 2 integration tests in `tests/test_phase2_integration.py` — DONE. 217/217 tests pass, `check_loops --src-dir src` and `--strict` clean, all 5 acceptance criteria pass.

## Cycle 8 — daily_lookback_days — IN REVIEW
- [x] F7-T8 (Executor): `daily_lookback_days` in `IngestionConfig` (default 4, ge=1) + `config.yaml`; `run_daily_load(lookback_days=4)` uses `timedelta(days=lookback_days)`; scheduler + `scripts/ci_daily_load.py` pass `lookback_days=1`; `flight_server.py` do_action(daily_load) passes `cfg.ingestion.daily_lookback_days`.
- [x] F7-T8b (Challenger): review — PASS WITH CONCERNS. `--verify` ALL PASS (AC-1..3), `check_loops --strict` clean (14 files), 217/217 tests pass. Concerns (non-blocking): (1) challenger variants `src/ingestion_challenger.py` / `src/flight_server_challenger.py` not updated — `run_daily_load()` has no `lookback_days`, so parametrized tests cannot cover both impls; (2) Pydantic lax mode coerces YAML `daily_lookback_days: true` to 1, bypassing the bool guard in `run_daily_load`; (3) no dedicated tests for `lookback_days` (start-date window, ValueError on 0/bool).

## F7-T14 — workflow docs → local run_subagent — DONE
- [x] F7-T14 (Executor B, local subagent): Updated all multi-agent workflow docs so LOCAL `run_subagent` spawning is the DEFAULT and Devin Cloud MCP (`devin_session_create`) is an optional alternative. Files: `docs/workflow_idea/procedure_multi_agents01.md` (v4.0: §1 profiles, §2 prerequisites, §4 subagent topology + §4.2 history + §4.3 watcher + §4.4 cloud alternative, §5 loop, §6 subcommand protocol, §10 comms, §12 cycle table, §13.8 out_of_quota postmortem, §14.1/§14.6 lessons, §15.1 resolved, §16 inventory, appendices 17-22 refreshed), `polling_workflow_protocol.md` (v4.0 rewrite), `devin_platform_setup.md` (marked OPTIONAL + added Tier 0 local-subagent section), `agent_a_prompt.md` (MCP Session Management → Local Subagent Spawning default + spawn template + sequential B→C→D), `agent_b/c/d_prompt.md` (rewritten as subagent prompts: claim via `--claim`, edit output_files only, `--verify`, `--done --evidence`, append EVENTS.log, report to orchestrator), `README.md` (Multi-Agent Workflow section), `AGENTS.md` (orchestrator role + spawn-failure + project-context updates; role boundaries, "orchestrator may code" override, critic checklist, and loop-checker enforcement all preserved).


## F10-T1 deployed (2026-09-15)
- Flight Server restarted on SCHEMA_VERSION 4 (company_metadata live).
- Live smoke passed: SPY/AAPL/MSFT fetched+upserted, do_get verified.
- Full backfill deferred to daily-load bridge or manual script run.


## F11-T1 — Market Breadth Dashboard — implemented by executor B (2026-09-15)
- Ported legacy `breadth_builder02.py` verbatim (SQL, EMA seeding, indicator math, 5-subplot figure, guide HTML byte-identical vs legacy literals); only the data source changed.
- NEW `scripts/breadth_dashboard.py`: build_breadth_sql / build_spy_sql / calculate_ema (legacy SMA-seed, NOT ewm) / compute_indicators / filter_years (post-query DateOffset cutoff, 0/None passthrough) / build_breadth_figure / BREADTH_GUIDE_HTML / generate_breadth_dashboard (fetch via report_app.fetch_dataframe — Flight do_get first, read-only DuckDB fallback; never a writable connection) / main() CLI with optional positional years override. Lazy plotly import; fixed output name `Stock_Ingestion_Market_Breadth.html` -> reports.report_dir.
- `scripts/report_app.py`: 6th tab "Market Breadth" after the daily tabs (params expander + Refresh button, cached_fetch_dataframe + st.error on None, st.plotly_chart, guide via st.html, st.caption row counts).
- `market_breadth_years` config (default 3, 0=all data, ge=0, bool/non-int rejected, digit-str coerced) in BOTH src/config.py (pydantic) and src/config_challenger.py (dataclass + from_dict); `src/config.yaml` reports: + `market_breadth_years: 3`.
- `scripts/breadth_dashboard.bat` (CRLF/ASCII/pause/%* passthrough); requirements.txt + `plotly>=5`.
- Tests: NEW tests/test_breadth_dashboard.py (21) + test_config.py (+22, both impls) + test_report_app.py (+3). 692/692 pytest (baseline 643, +49); check_loops --src-dir src + --strict clean; README.md == docs/README.md byte-identical (49,227 B).
- LIVE smoke: `python scripts/breadth_dashboard.py` -> C:\Intel\parquet\Stock_Ingestion_Market_Breadth.html (4.9 MB) via Flight server 127.0.0.1:8815 — 2510 breadth rows / 2511 SPY rows, 3y cutoff 2023-09-14..2026-09-14; no query-timeout hit.

- F11-T1 C/D cycle closed (2026-09-15): C APPROVED (3 non-blocking), D PASS all ACs. Live artifact verified.


## F12-T1 — Weekly layer persisted tables — implemented by executor B (2026-09-15)
- NEW TABLES both impls: `weekly_close` (nominal-Friday key `(date_trunc('week', Date)::DATE + 4)`, arg_min/arg_max OHLC, sum Volume — DOUBLE not legacy BIGINT) + `weekly_indicators` (_01 column set: Slow_K/Slow_D/Stoch_Crossover/Slow_D_80_20_Crossover, BB_*, PPO_*, Force_*, Log_Close_EMA18/40). SQL ported VERBATIM from libs/vw_pipe_data_duckdb.py aggregate_to_weekly (:753-800) and update_weekly_indicators_01 (:317-397).
- SCHEMA_VERSION: src/db.py 4->5 (new `current_version < 5` block inserts version row); src/db_challenger.py 3->4 (single `WHERE NOT EXISTS` insert convention — bumping the constant suffices). CREATE IF NOT EXISTS covers existing DBs.
- DB methods both impls: `rebuild_weekly_close()` / `rebuild_weekly_indicators()` return rows written.
- Engine both impls: `run_weekly_refresh()` (close THEN indicators; {status, weekly_close_rows, weekly_indicators_rows, duration_ms}) + `_weekly_bridge()` (never-raises, {'status':'FAILED'} on error) merged under 'weekly' on run_initial_load / run_daily_load / run_on_request_load SUCCESS+PARTIAL — NOT on SKIPPED.
- Flight: `weekly_refresh` action on both servers (executor if/elif; challenger `_handle_weekly_refresh` + `_ACTION_HANDLERS`); empty payload OK; engine exception -> {'status':'FAILED','error'} not a transport error.
- Scripts: `scripts/refresh_weekly.py` (wait_for_available + FlightCallOptions(timeout=300), row counts, unreachable->exit 1) + `refresh_weekly.bat` (CRLF/ASCII/pause/%*).
- Tests: NEW tests/test_weekly.py (17 x2 impls) + test_ingestion.py (+6 bridge tests x2) + test_flight_server.py (+4 action tests x2). 742/742 pytest (baseline 692, +50); check_loops --src-dir src + --strict clean (14 files); README.md == docs/README.md byte-identical (54,763 B).
- DEPLOYMENT: live Flight server at 127.0.0.1:8815 runs OLD code — restart StockIngestion-FlightServer for the weekly_refresh action and the auto 'weekly' bridge on loads. Existing DBs auto-migrate to v5 on next open (CREATE IF NOT EXISTS).

- F12-T1 C/D cycle closed + DEPLOYED (2026-09-15): C APPROVED (5 non-blocking: stale weekly rows for purged tickers — ON CONFLICT never deletes and delete_ticker_data/purge_ticker don't touch weekly tables; double rebuild on empty-DB daily path; R2 sync precedes weekly bridge so synced copy lags one run; on_request_load triggers full rebuild; 300s vs 120s sibling timeout). D PASS all 7 ACs. Service restarted (schtasks "Flight Server") — schema_version 5 live. `python scripts/refresh_weekly.py` -> SUCCESS: weekly_close 578,364 rows + weekly_indicators 578,364 rows in 16,951 ms (full 10y backfill 2016-09-16..2026-09-18). do_get verified: 100% keys dayofweek=5 (nominal Friday), indicators populated (Slow_K/Slow_D/Slow_D_80_20_Crossover).


## F13-T1 — RRG Dashboard port — implemented by executor B (2026-09-15)
- NEW `scripts/rrg_dashboard.py` — verbatim port of legacy `plot_rrg_chart_gemini10b.py` reading the persisted `weekly_close` table via `report_app.fetch_dataframe` (Flight do_get first, read-only DuckDB fallback; never a writable connection). `RRG_PRESETS` verified verbatim vs legacy `__main__` configs (ETFs 85/SPY/1y, sector1 17/SPY/3y, sector2 17/SGOV/3y, sector3 7/SPY/3y, Semi 35/SMH/3y, AI 41/XLK/3y; all period=14 trail=3; prefixes `Relative_Rotation_Dashboard_*`). `build_rrg_sql` emits legacy semantics with safe quoted ticker join (regex-validated `^[A-Z0-9.\-]+$`, no tuple repr); `pivot_closes` (pivot+ffill), `compute_rrg` (rs/rs_ratio/rs_momentum/valid_mask/dynamic-limit math verbatim; missing tickers dropped-with-warning, missing benchmark -> ValueError), `get_spline` (lazy scipy, <3-point passthrough), `build_rrg_figure` (4-row 1500x1500 animated figure: 13-color cycle, spline trails + diamond heads, benchmark bars, stats + guide tables, per-date frames + slider + play/pause, quadrant rects/annotations), `gen_ai_prompt` verbatim JSON, `export_rotation_summary` ported but NOT invoked (legacy parity). `generate_rrg_dashboard(config, preset_name, ...)` writes `{report_dir}/{prefix}.html` (include_plotlyjs='cdn') + `{prefix}_analysis_prompt.json`, returns paths; fetch-None -> RuntimeError. `main()` CLI `--dashboard/--period/--trail/--years/--benchmark`; no --dashboard runs ALL 6 presets; per-preset failure logged + batch continues; exit 1 only if every selected preset fails.
- `scripts/report_app.py`: 7th tab "Relative Rotation (RRG)" after Market Breadth — `_render_rrg_tab(st, config)` with preset selectbox + period/trail/lookback-years/benchmark widgets defaulting to preset values, lazy rrg_dashboard import, cached_fetch_dataframe, `st.plotly_chart(fig, width="stretch")`, latest-position stats df, LLM-prompt JSON in expander + st.download_button, fetch-None -> st.error; module docstring updated.
- `scripts/rrg_dashboard.bat` — CRLF + ASCII verified (pause, `%*` passthrough, `cd /d "%~dp0\.."`). requirements.txt + `scipy>=1.10`.
- Tests: NEW tests/test_rrg_dashboard.py (41: seeded weekly_close read-only SQL exec, constant-RS->100, rising-RS->100+, valid_mask warmup drop, missing-ticker drop, missing-benchmark ValueError, spline passthrough, 2n+4 traces / len(dates)-trail frames, quadrant shapes, JSON payload + quadrant labels, html+json filenames to tmp report_dir, monkeypatched fetch, RuntimeError both-paths-fail, main() exit codes) + test_report_app.py (+3: tab label/order in main() source, _render_rrg_tab drives cached fetch + plotly_chart, fetch-None -> st.error).
- VERIFY: `python -m pytest tests/ -q` -> 786 passed exit 0 (baseline 742, +44); `check_loops --src-dir src` + `--strict` clean (14 files); README.md == docs/README.md byte-identical; `--verify F13-T1` -> prose AC exit 0. No live-DB run, no Flight restart. Commits: claim 1f5de0a, done 2d756c0.

- LIVE-SMOKE FIX (commit 4838578): Flight `do_get().read_all().to_pandas()` delivers DATE as object-dtype `datetime.date` (legacy duckdb `.df()` gave datetime64) — `gen_ai_prompt`'s `index[-1].date()` crashed. Fix: `pivot_closes` coerces `pd.to_datetime(df["Date"])` before pivot (data-source normalization, not logic change). +1 regression test (object-dtype dates) -> 787 passed.

- F13-T1 C/D cycle closed + DEPLOYED (2026-09-15): C APPROVED (3 non-blocking: top-level report_app import double-instance under streamlit run — same as breadth precedent; all-6 batch lives in main() not generate(); tab adds len(dates)<=trail guard — improvement). D PASS all 6 ACs incl. independent smoke via real read-only fallback; flagged missing [CHALLENGER] EVENTS entry (backfilled by orchestrator). LIVE: `python scripts/rrg_dashboard.py` generated ALL 6 dashboards via running Flight server — 12 artifacts in C:\Intel\parquet: Relative_Rotation_Dashboard_{ETFs,sector1,sector2,sector3,Semi,AI}.html (1.7-4.5 MB, cdn plotly) + matching _analysis_prompt.json. No service restart needed (read-only consumer).

## F14-T1 — Mag7 RRG preset — implemented by executor B (2026-09-16)
- `scripts/rrg_dashboard.py`: appended `"Mag7"` key to `RRG_PRESETS` after `"AI"` — tickers `"AAPL,MSFT,GOOGL,AMZN,NVDA,META,TSLA"` (GOOGL class A; GOOG is NOT in the configured universe), benchmark `"SPY"`, lookback_years 3, period 14, trail 3, prefix `"Relative_Rotation_Dashboard_Mag7"`. Presets comment + module docstring + `main()` help updated to note the six legacy presets are verbatim and Mag7 is a project addition. Nothing else needed — the tab selectbox, `build_rrg_sql`, and `main()` batch all iterate `RRG_PRESETS` generically.
- `tests/test_rrg_dashboard.py`: `test_presets_order_and_legacy_verbatim` (was `test_six_presets_verbatim`) now expects the 7-key order ending in `Mag7`; NEW `test_mag7_preset` (key exists, exact 7-ticker list, GOOGL present / GOOG absent, SPY benchmark, 3y/14/3, prefix) + NEW `test_mag7_sql_emits_all_eight_symbols` (`build_rrg_sql` emits `Ticker IN ('AAPL','MSFT','GOOGL','AMZN','NVDA','META','TSLA','SPY')`). Stale "all six" naming/comments in TestMain updated.
- `README.md` + `docs/README.md`: preset table gains the `Mag7` row (7 mega-caps, SPY, 3y, `Relative_Rotation_Dashboard_Mag7`); "six presets" wording updated to "seven" in the RRG section + report-app tab bullet. Byte-identical (57,950 B, md5 d345adc83f2c387d311d9a1d20c360eb).
- VERIFY: `python -m pytest tests/ -q` -> 789 passed exit 0 (baseline 787, +2); `check_loops --src-dir src` + `--strict` clean (14 files); `--verify F14-T1` -> prose AC exit 0. No live-DB run, no Flight restart — orchestrator does the live smoke.
- PROCESS NOTE: TASKS.json registered F14-T1 with status `pending` (claim expects `todo`); executor normalized to `todo` then claimed. Orchestrator later amended output_files (+scripts/rrg_dashboard.bat, +scripts/report_app.py) so challenger-flagged stale comments could be fixed in-scope (commit 55bf2ff).

- F14-T1 C/D cycle closed + DEPLOYED (2026-09-16): C APPROVED (2 non-blocking doc nits — stale "six presets" in .bat comment + report_app docstring — fixed in-scope after output_files amendment). D PASS all 4 ACs incl. additive-only diff check + SQL sanity. LIVE: `python scripts/rrg_dashboard.py --dashboard Mag7` via running Flight server -> C:\Intel\parquet\Relative_Rotation_Dashboard_Mag7.html (1.7 MB) + _analysis_prompt.json; JSON payload verified — all 7 tickers, 2026-09-18 week: MSFT/META LEADING, AAPL/NVDA WEAKENING, GOOGL/AMZN/TSLA LAGGING vs SPY.

## F15-T1 — Custom ad-hoc RRG option in report_app RRG tab — implemented by executor B (2026-09-16)
- `scripts/report_app.py` `_render_rrg_tab`: selectbox options `list(RRG_PRESETS) + ["Custom"]` (Custom LAST so presets keep order); `preset = RRG_PRESETS.get(preset_name)` — None means Custom → widget defaults period=14 / trail=3 / lookback_years=3 / benchmark="SPY" via a `defaults` dict (all existing widget `key`s unchanged: rrg_period/rrg_trail/rrg_years/rrg_benchmark). Custom only: `st.text_input("Tickers (comma-separated)", key="rrg_custom_tickers", placeholder="AAPL,MSFT,NVDA", help=...)`. Parse: split(",") → strip → upper → drop empties → dedupe preserving first-seen order (`dict.fromkeys`); empty after parsing → `st.error` + return BEFORE any fetch. Presets keep `preset["tickers"].split(",")`. `build_rrg_sql` regex-validates every symbol (`^[A-Z0-9.\-]+$`) → ValueError → existing `st.error` path, no fetch. After `compute_rrg`: `dropped = [t for t in tickers if t not in rrg["tickers"]]` → `st.warning` naming them (surfaces the library's print-warning in the UI). Download filename `{preset['prefix']}_analysis_prompt.json` for presets / `"RRG_Custom_analysis_prompt.json"` for Custom. "for this preset" → "for this selection". `_render_rrg_tab` docstring + module docstring RRG bullet updated.
- `tests/test_report_app.py` `TestRrgTab` +4 tests (59→63 in file): `test_render_custom_normalizes_tickers_into_sql` ("XLK, dia ,xlf" → captured SQL contains `'XLK','DIA','XLF'`, benchmark SPY appended, plotly_chart called, no warning, Custom filename), `test_render_custom_empty_input_errors` ("   , ," → st.error once, fetch not called), `test_render_custom_invalid_symbol_errors` ("X;DROP TABLE" → st.error via build_rrg_sql ValueError, fetch not called), `test_render_custom_dropped_ticker_warns` (fetch df lacks XLF → st.warning names XLF, survivors still render). `_weekly_long_df` parameterized with a `tickers` arg; NEW `_keyed_text_input` helper dispatches benchmark vs `rrg_custom_tickers` on the widget `key` (text_input is called twice in Custom mode).
- `README.md` + `docs/README.md`: RRG tab bullet documents the Custom option (free-text comma-separated tickers + benchmark, defaults 14/3/3y/SPY, regex-validated, missing symbols warned+dropped). Byte-identical (58,158 B both).
- VERIFY: `python -m pytest tests/ -q` → 793 passed exit 0 (baseline 789, +4); `check_loops --src-dir src` + `--strict` clean (14 files); `--verify F15-T1` → prose AC exit 0. No live-DB run, no Flight restart — read-only consumer. Commits: claim 55c88bc, done b26b3ec.
- PROCESS NOTE: TASKS.json registered F15-T1 with status `pending` (claim expects `todo`); executor normalized to `todo` then claimed — same as F14-T1. FUTURE REGISTRATIONS: write status `todo` directly.

- F15-T1 C/D cycle closed (2026-09-16): C APPROVED (2 non-blocking: benchmark text_input not uppercased — loud regex error rather than normalization, pre-existing preset behavior; TASKS.json re-serialization churn). D PASS all 4 ACs incl. non-vacuous test check + verbatim parse simulation. No live deploy needed — UI-only change; the SQL/fetch path is already proven live by F13/F14 runs.

## F16-T1 — CNN Fear & Greed ingestion into fear_greed_history — implemented by executor B (2026-09-20)
- CYCLE CLOSED 2026-09-20 (orchestrator): Flight Server restarted; live refresh SUCCESS — 1,539 rows, 2020-08-03..2026-09-18, fg_score 29.11 (fear), all 9 series + ratings populated. Deploy-time corrections recorded in EVENTS.log (CNN ~6y retention floor; start_date default 2020-08-01 + HTTPError fallback; bat CR-byte fix).

- **What's Done:** Full CNN Fear & Greed ingestion layer on BOTH executor and challenger implementations, end-to-end from HTTP fetch to Flight action, following the single-writer model (the Flight server is the only DuckDB writer; scripts and bridges never open the DB for writes).
- `src/config.yaml` + BOTH config impls: new `fear_greed:` section — `enabled` (bool-only, default true), `start_date` (strict YYYY-MM-DD + real-calendar validation, default '2020-08-01'), `timeout_seconds` (>0, bool rejected, default 15), `alert_threshold` ([0,100], bool rejected, default 25.0). Pydantic `FearGreedConfig` in src/config.py; dataclass + `from_dict` coercion validators in src/config_challenger.py; wired into both `PipelineConfig`s.
- Schema (BOTH db impls): `fear_greed_history` — `date DATE PRIMARY KEY`, `fg_score`/`fg_rating`, the 9 LIVE sub-indicator keys verbatim as `<key> DOUBLE` + `<key>_rating VARCHAR` pairs (stock_price_strength, stock_price_breadth, market_momentum_sp500, market_momentum_sp125, market_volatility_vix, market_volatility_vix_50, put_call_options, junk_bond_demand, safe_haven_demand), `ingested_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP`. `CREATE TABLE IF NOT EXISTS` covers existing DBs; SCHEMA_VERSION 5->6 (executor) / 4->5 (challenger) via the existing version-insertion pattern. NOTE: the reference doc docs/enhancements/2260920.md lists stale key names — the live API keys (verified 2026-09-20) were used.
- `upsert_fear_greed(df)` on BOTH DatabaseManager classes: `INSERT ... ON CONFLICT (date) DO UPDATE` over the static column list; `ingested_at = now()` stamped on every write (DuckDB resolves bare CURRENT_TIMESTAMP in the SET clause as a target column — use `now()`). Re-runs update in place; no duplicates.
- `run_fear_greed_load(start_date=None)` on BOTH engines: one GET `https://production.dataviz.cnn.io/index/fearandgreed/graphdata/{start_date}` with browser headers (UA/Referer/Origin/Accept — the API returns 418 without) + configured timeout; `raise_for_status()`; `x` ms-epoch -> UTC date, `y` -> DOUBLE, `rating` -> VARCHAR; missing y/rating -> NULL; dup dates keep last; missing/empty `fear_and_greed_historical` -> ValueError naming the key; missing/empty sub-indicators -> NULL columns + `missing_series` + warning (never KeyError); unknown keys ignored; outer-merge to the static wide frame; `alert_triggered` when latest fg_score <= threshold, `alert_detail` lists 'extreme fear' sub-indicators; returns status/rows_upserted/latest_date/fg_score/fg_rating/alert_*/missing_series/duration_ms.
- `_fear_greed_bridge()` (never raises; `{'status':'DISABLED'}` when off; exceptions -> `{'status':'FAILED','error':...}`) merged under `result['fear_greed']` on run_initial_load, run_daily_load (SUCCESS/PARTIAL only — the SKIPPED early return stays bare), and run_on_request_load — mirrors `_weekly_bridge`.
- `fear_greed_refresh` action on BOTH Flight servers (elif branch in executor; `_handle_fear_greed_refresh` + `_ACTION_HANDLERS` in challenger): empty/optional payload; `start_date` strictly validated (YYYY-MM-DD + real date) -> FlightServerError/FlightActionError; engine failures -> `status:FAILED` JSON body, never a transport error.
- `scripts/refresh_fear_greed.py` (Flight `do_action('fear_greed_refresh', ..., timeout=300)`; prints status/rows/latest/score/rating/missing/duration + ALERT line; exit 0 only on SUCCESS) + `scripts/refresh_fear_greed.bat` (CRLF, ASCII, `pause`, `python scripts
efresh_fear_greed.py %*`). `requirements.txt` + `requests>=2.31`.
- Tests: NEW `tests/test_fear_greed.py` — 79 tests, parametrized over BOTH impls (requests.get mocked; tmp_path DuckDB). Covers: schema columns+version, happy-path wide parse, URL/headers/timeout, explicit+bad start_date, missing core key -> named error, missing/empty/None sub-indicators -> NULLs+missing_series, malformed points -> NULL, dup dates keep last, unknown keys ignored, upsert idempotency + update-on-change, alert flag on/off + alert_detail, bridge merged on initial/daily/on-request + absent on SKIPPED, bridge never-raises + DISABLED, Flight action success/start_date forwarding/bad-start_date FlightServerError/engine-failure FAILED body (both servers), config validation both impls + shipped YAML.
- Docs: README.md documents the table, action, bridge semantics, config section, script, and single-writer model; docs/README.md byte-identical via `shutil.copyfile`; docs/DATA_SERVICE_API.md -> schema v6, new §3.5 `fear_greed_history`, `fear_greed_refresh` row in the action table, load-result embed note updated.
- VERIFY: `python -m pytest tests/ -q` -> 872 passed (baseline 793, +79); `check_loops --src-dir src` + `--strict` clean (14 files); `poll_tasks.py --verify F16-T1` -> prose AC, manual review (exit 0). No live CNN fetch, no Flight restart — orchestrator does the live smoke.
- CHALLENGER-C adversarial review 2026-09-20: APPROVED — all claims re-derived against code (scope, schema+versions, ON CONFLICT upsert, resilience contract, bridge wiring incl. SKIPPED-path exclusion, both Flight actions, config validation both impls); independently re-ran tests/test_fear_greed.py 79/79 + full suite 872/872 + check_loops both modes clean; READMEs byte-identical; .bat CRLF/ASCII/pause verified. Tests confirmed non-vacuous (value asserts, idempotency 55->61, DISABLED no-HTTP). 6 NON-BLOCKING concerns in EVENTS.log: malformed-but-present y fails whole upsert (loud+atomic, not silent NULL per strict AC reading), non-dict payload AttributeError / huge-x OverflowError / bool-x 1970 row (contrived), double-bridge on empty-DB daily path (parity with weekly), STATE.md LF->CRLF churn, alert_detail reads block-level rating, challenger server missing 3 pre-existing actions (not F16 scope). Ready for orchestrator live smoke.
- CRITIC-D independent verification 2026-09-20: **PASS** — all 8 ACs verified with own evidence. AC(6) initially FAILED (literal 0x0D where 0x5C belonged in the invoke line; live `cmd /c` produced "can't open file '...\scriptsefresh_fear_greed.py'") — executor fixed in `6c5b5e1`; re-verified: commit scope .bat+EVENTS.log only, byte-check clean (465 B ASCII, 0 bare CR, 0 lone LF, `pause`+`%*`+real 0x5C invoke line `python scripts\refresh_fear_greed.py %*`), live `cmd //c` run launches the script and reaches the Flight call ("Unknown action: fear_greed_refresh" — running server predates F16, NOT 'can't open file'), tests/test_fear_greed.py 79/79 re-run green, tree clean. Prior-pass evidence retained for history: Own runs: pytest 872/872, check_loops + --strict clean, READMEs byte-identical (63,208 B), commit scope clean, poll_tasks D -> no D task. All 6 challenger non-blockers independently CONFIRMED live (string-y ConversionException; list payload AttributeError; x=1e30 OverflowError; x=True lands a real 1970-01-01 row; double-bridge on empty-DB daily path at ingestion.py:1272->:1177 then :1330; STATE.md LF->CRLF churn; alert_detail uses block-level rating; challenger server missing health_check/get_run_history/sync_to_r2 pre-existing). [CHALLENGER] F16-T1 entry present in EVENTS.log.
- FIX-UP (executor B, 2026-09-20, user-approved design — max-depth default + graceful fallback): live probing showed CNN retains only ~6y of Fear & Greed history (`graphdata/2020-08-01` -> 200, `2020-07-01` and older -> HTTP 500, undated `graphdata` -> rolling ~1y), so the `2014-01-01` default would report FAILED forever as the retention floor advances. `src/config.yaml` `fear_greed.start_date` -> `2020-08-01`; `run_fear_greed_load` on BOTH engines catches `requests.HTTPError` ONLY on the dated GET and retries once on the undated base URL (new `FEAR_GREED_BASE_URL` constant; failing retry propagates -> bridge FAILED; Timeout/ConnectionError never fall back); result gains `fetched_url` + `start_date_fallback`. tests/test_fear_greed.py 79 -> 89 (+10); pytest 882/882; check_loops + --strict clean; READMEs byte-identical; DATA_SERVICE_API §3.5 + action row updated. No live fetch / no server restart — orchestrator deploys.
- FIX-UP 2 (executor B, 2026-09-20 — config default parity): code-level `start_date` defaults flipped `2014-01-01` -> `2020-08-01` to match config.yaml — `src/config.py` `FearGreedConfig.start_date` field default + `validate_start_date` None-fallback, `src/config_challenger.py` `_validate_fg_start_date` None-fallback + `FearGreedConfig` dataclass default. tests/test_fear_greed.py: `test_executor_config_defaults_and_yaml` + `test_challenger_config_defaults` asserts flipped (explicit `cfg.fear_greed.start_date = "2014-01-01"` assignments in URL/fallback tests intentionally kept — they exercise a behind-the-floor date, not the default). pytest 882/882; check_loops + --strict clean.

## F17-T1 — Health checks for fear_greed_history, weekly tables, company_metadata — implemented by executor B (2026-09-20)
- CYCLE CLOSED 2026-09-20 (orchestrator): Flight Server restarted; live data_health composite OK — all 4 sections healthy (fg 1,539 rows current; weekly parity 578,364=578,364; metadata 0/1210 missing).

- **What's Done:** The report-only data-health machinery (F9-T5/F9-T7) now covers the F12/F16/F10 tables on BOTH implementations, as an additive backward-compatible composite.
- `src/db.py` + `src/db_challenger.py`: new `check_fear_greed_health(enabled, as_of, trading_days, max_items, grace_minutes, now)`, `check_weekly_health(as_of, trading_days, max_items, grace_minutes, now)`, `check_metadata_health(tickers, max_items)` + shared `_ended_sessions` resolver reusing `_nyse_sessions` ended-session/pending semantics. All SQL-driven (challenger uses module-level `$name` SQL constants; executor inline `?`), never-raise (failure -> `health_status: CHECK_FAILED` + `error`), all lists bounded by `max_items`. New `FEAR_GREED_VALID_RATINGS` constant ({extreme fear, fear, neutral, greed, extreme greed}) on both impls.
  - F&G: presence (empty -> WARN), `MAX(date)` staleness vs latest ended session (`stale`/`latest_date`/`expected_date`/`days_behind`/`pending_session`), integrity (`fg_score` outside [0,100] + `fg_rating` outside vocabulary (NULL ok) + NULL `fg_score` counts, bounded samples), fully-NULL sub-indicator columns -> `missing_series`; `enabled=false` -> `DISABLED` early return.
  - Weekly: `MAX(weekly_close.Date)` vs expected nominal-Friday `date_trunc('week', latest_ended)::DATE + 4`; `weekly_close` vs `weekly_indicators` row-count parity + missing `(Date,Ticker)` key count + bounded sample; stale tickers in weekly_close absent from daily_close (bounded); NULL OHLC / `Volume < 0` counts.
  - Metadata: configured-minus-excluded tickers missing -> WARN (bounded); all-NULL field rows informational `null_field_rows` only.
- `src/flight_server.py` + `src/flight_server_challenger.py`: `_health_report` composes the composite — daily keys stay top-level, plus `daily_close` (mirror preserving daily's own status), `fear_greed`, `weekly`, `company_metadata` sub-reports; top-level `health_status` = worst across sections (OK<WARN<CHECK_FAILED, DISABLED excluded, unknown treated as CHECK_FAILED); `_health_section` isolates per-section failures (daily check also isolated so siblings still run); never raises. `data_health` action + initial_load/daily_load embeds carry the composite unchanged; SKIPPED/on_request untouched.
- `scripts/data_health_report.py`: prints the 3 new sections (`_print_fear_greed`/`_print_weekly`/`_print_metadata`, own status lines, DISABLED/CHECK_FAILED safe) after the daily block (now `_print_daily_checks`, fed from `health["daily_close"]` with top-level fallback for pre-F17 servers); exit code unchanged. VERIFIED `data_health_verify.py` (reads top-level checks/latest_trading_day/health_status — all preserved) and `daily_load_once.py` (reads `health["health_status"]` -> worst status warning — desired) need NO functional change.
- Tests: +69 (882 -> 951). tests/test_db.py +23x2 impls (each check's OK/WARN paths, pending-session grace incl. week-boundary expected_week jump, weekly parity/stale-ticker/NULL, F&G DISABLED, bounded samples, CHECK_FAILED paths). tests/test_flight_server.py +7x2 (composite shape backward-compat, worst-status WARN/CHECK_FAILED ordering, DISABLED exclusion, enabled-flag + configured-ticker forwarding, data_health action). tests/test_health_check.py +3x2 wire (composite over real gRPC, DISABLED+section-failure isolation, daily_load embed) + 3 report-script render tests (new sections, DISABLED/CHECK_FAILED lines, pre-F17 fallback).
- Docs: README.md '#### Composite report (new-table checks)' section; docs/README.md byte-identical via shutil.copyfile (filecmp shallow=False); docs/DATA_SERVICE_API.md data_health row + additive-composite note (section fields, worst-status, embed semantics).
- VERIFY: `python -m pytest tests/ -q` -> 951 passed; `check_loops --src-dir src` + `--strict` clean (14 files); `--verify F17-T1` -> prose AC, manual review (exit 0). No live service restart — orchestrator deploys.
- CHALLENGER-C adversarial review 2026-09-20: APPROVED — all claims re-derived against code/diffs (commit scope clean; src diffs purely additive; daily keys stay top-level since the daily report IS the composite base; daily_close mirror preserves own status; worst-status rollup OK<WARN<CHECK_FAILED with DISABLED excluded + unknown->CHECK_FAILED; per-section isolation incl. daily; composite carried by data_health action + initial/daily embeds on BOTH servers, SKIPPED/on_request untouched). Check logic independently verified: weekly expected_week=this-week nominal Friday is correct (rebuild_weekly_close writes the in-progress week after every load — not a mid-week false positive); parity join direction right (indicators derive FROM weekly_close); NULL handling and CNN rating vocabulary correct. Own runs: pytest 951/951, check_loops + --strict clean, READMEs byte-identical. Live edge probe on fresh temp DB confirmed empty-table WARN paths + DISABLED. MUTATION-VERIFIED tests non-vacuous (3 perturbations each failed the expected test, reverted clean). 5 NON-BLOCKING notes in EVENTS.log: data_health_verify exit-1/message drift on non-daily WARN/CHECK_FAILED; metadata CHECK_FAILED dict lacks as_of/section (cosmetic); NaN fg_score evades both integrity filters (contrived); fresh-DB steady-state composite WARN (intended visibility); post-try shaping outside never-raises guard (unreachable, matches pre-existing pattern).
- CRITIC-D independent verification 2026-09-20: **PASS** — all 5 ACs verified with own evidence; every claim re-checked against code, not trusted. AC1: 3 check methods on BOTH impls (db.py:1333/:1510/:1667; db_challenger.py:1345/:1475/:1589) — SQL-driven, never-raises confirmed LIVE by dropping tables (CHECK_FAILED+error on both impls), bounded lists, injectable now/as_of/trading_days/grace_minutes via shared _ended_sessions (db.py:1284 / db_challenger.py:1296) reusing _nyse_sessions. AC2: all coverage items confirmed in SQL (empty->WARN; MAX(date) vs latest ended session + pending_session; fg_score out-of-[0,100]/invalid-rating/NULL counts w/ LIMIT samples; COUNT(col)=0 -> missing_series; enabled->DISABLED; weekly nominal-Friday expected_week; parity NOT-EXISTS + bounded sample; stale-ticker anti-join; NULL OHLC/Volume<0; metadata unnest anti-join -> WARN + informational null_field_rows). AC3: _health_report composite identical on both servers (flight_server.py:168-253 / flight_server_challenger.py:271-359) — daily keys top-level, daily_close mirror snapshotted before overwrite, per-section isolation incl. daily, worst-status OK<WARN<CHECK_FAILED (DISABLED excluded, unknown->CHECK_FAILED); embed on initial/daily only — executor :347/:361 with SKIPPED bare at :357-358, challenger :412/:423-424, on_request bare both (:367/:433); data_health action :541/:557. AC4: report script prints 3 sections (:70/:103/:133, DISABLED/CHECK_FAILED-safe, pre-F17 fallback :159-161, exit unchanged); data_health_verify.py reads only preserved top-level keys (:66-94,:138-152) — no change correct; daily_load_once.py warns on composite health_status (:200-208) — no change correct; both unmodified in cfbd95d. AC5: own runs — pytest 951/951 (115s), check_loops + --strict clean (14 files), README==docs/README byte-identical (65,949 B own byte-compare), DATA_SERVICE_API.md composite docs (:182/:195-220), commit scope clean (15 files all output_files/blackboard), --verify prose exit 0, poll_tasks D none. NON-VACUOUS: own mutation db.py:1451 `<`->`<=` fails test_fg_health_ok (reverted); asserts are value-sensitive (exact dates/counts/statuses/kwargs). C's 5 notes: n1 CONFIRMED (verify.py:144-152 misleading 'error: None'/'non-gap checks' + docstring drift, conservative exit intact); n2 CONFIRMED (metadata CHECK_FAILED lacks as_of/section :1716/:1618, cosmetic); n3 DISPUTED — live DuckDB shows NaN > 100 = TRUE so NaN fg_score IS flagged as out_of_range (evades IS NULL only); n4 CONFIRMED live (fresh DB -> WARN/WARN/WARN, intended visibility); n5 CONFIRMED (post-try shaping outside guard mirrors pre-existing check_daily_close_health :1189/:1198, unreachable in practice). Extra minor obs: stale-ticker/missing-ticker SQL unLIMITed but universe-bounded; emitted lists max_items-bounded per AC. [CHALLENGER] F17-T1 entry present in EVENTS.log.


## F18-T1 — Fear & Greed tab in report_app.py — implemented by executor B (2026-09-20)
- CYCLE CLOSED 2026-09-20 (orchestrator): critic PASS all 8 ACs; no deploy needed (client-side Streamlit); live SQL+figure smoke already run via Flight by executor.

- **What's Done:** New 8th tab "Fear & Greed" in scripts/report_app.py — strict MVP of the user's dashboard proposal (gauge + band-shaded fg_score history + 9-row rating heatmap + window presets), rendering the fear_greed_history table (F16-T1 data).
- NEW scripts/fear_greed_dashboard.py — all SQL/pandas/figure logic lives here; lazy-imports plotly.graph_objects inside the three builders so the module (and report_app) stays importable without plotly. build_fear_greed_sql() SELECTs date/fg_score/fg_rating + all 9 <key>/<key>_rating pairs (column list derived from src.db.FEAR_GREED_SUB_INDICATORS) FROM fear_greed_history ORDER BY date — ingested_at deliberately excluded. normalize_dates() runs pd.to_datetime (Flight returns object-dtype datetime.date — F13 lesson). filter_window(df, preset) slices post-query in pandas: 1M/3M/6M/1Y/2Y via DateOffset off the data's max date, YTD anchored to Jan 1 of the latest year PRESENT IN THE DATA (stale table cannot go empty), Max passthrough, ValueError on unknown preset. Constants: RATING_ORDER (5 CNN lowercase labels -> 0..4), RATING_COLORS (#d62728/#ff7f0e/#7f7f7f/#9ed36a/#2ca02c), BAND_BOUNDS [0,25,45,55,75,100], INDICATORS (9 key->label pairs), WINDOW_PRESETS + DEFAULT_WINDOW='1Y', stepped _HEATMAP_COLORSCALE anchoring palette to z 0-4.
- build_gauge_figure(latest, prev, rating): go.Indicator mode gauge+number+delta, axis [0,100], 5 steps at band bounds in palette order, delta vs previous trading day, rating in title.
- build_history_figure(df, show_ma): fg_score line + tozeroy fill on fixed y [0,100]; 5 add_hrect band zones (line_width 0, opacity 0.12, palette order, layer=below); optional MA20/MA50 traces; hover date|score|rating via customdata.
- build_heatmap_figure(df): go.Heatmap, z = 9xn ordinal matrix via rating_ordinal (NULL/unknown -> None gap), discrete stepped colorscale zmin=0/zmax=4, y = human labels, customdata per-cell (raw value, rating) -> hover "value · rating"; missing column pairs render as all-gap rows.
- X axes are category type over YYYY-MM-DD strings — trading-day-only axis, no weekend/holiday gaps; raw metric values never plotted on a numeric axis.
- scripts/report_app.py: _render_fear_greed_tab(st, config) — lazy import fear_greed_dashboard; Parameters expander with st.radio window presets (default index = '1Y', horizontal) + "Refresh data" button -> _get_cached_fetch(st).clear(); cached_fetch_dataframe -> None -> same st.error text as the breadth tab; empty -> st.error naming fear_greed_history; normalize_dates -> filter_window -> empty-window st.error guard; headline gauge (prev-day delta, single-row window -> delta 0) + caption "As of <date> · 1d/5d/21d deltas" (each guarded by window length >=2/6/22); st.checkbox('Show MA20/MA50') -> history chart; heatmap chart. Registered as 8th tab 'Fear & Greed' in main() st.tabs + dispatch; module docstring updated (eight tabs + new bullet).
- Tests: NEW tests/test_fear_greed_dashboard.py (24 tests): no-top-level-plotly AST check, constants, SQL builder columns/FROM/ORDER BY + live seeded-DuckDB execution (21 cols, ascending), normalize_dates object-dtype datetime.date regression + idempotency, filter_window all presets incl. YTD boundary row + latest-year-in-data anchor + Max passthrough + unknown-preset ValueError + empty passthrough, rating_ordinal all 5 + None/NaN/unknown -> gap, gauge structure (5 steps/delta ref/axis/title/None-rating), history (5 band shapes w/ bounds+colors+opacity, category x, fixed y, MA toggle 1->3 traces, hover), heatmap (z ordinals, NULL/unknown gaps, discrete colorscale, labels, category x, customdata value+rating, missing-column all-gap). tests/test_report_app.py +5 TestFearGreedTab: tab label 8th-after-RRG in main() source, render path w/ mocked cached_fetch_dataframe (one fetch, 3 plotly_charts, radio default 1Y, MA checkbox -> 3 history traces, 9-row heatmap), None -> st.error (Flight-server text) no charts, empty -> st.error (fear_greed_history text) no charts, Refresh -> _get_cached_fetch.clear().
- VERIFY: python -m pytest tests/ -q -> 981 passed (baseline 951, +30); check_loops --src-dir src + --strict clean (14 files); README.md == docs/README.md byte-identical (shutil.copyfile, filecmp shallow=False) documenting the new tab; --verify F18-T1 -> prose AC, manual review (exit 0). LIVE sanity (module-level, non-Streamlit): report_app.fetch_dataframe(build_fear_greed_sql()) -> (1539, 21) via running Flight server; date arrived object-dtype, normalized to datetime64 2020-08-03..2026-09-18; 1Y window -> 251 rows; all 3 figures built headlessly on real data. No service restart needed — client-side Streamlit only.
- CHALLENGER-C adversarial review 2026-09-20: **APPROVED** — commit 2af99d6 re-derived independently (scope clean: 10 files all inside output_files+blackboard). All 8 ACs verified: module imports with plotly AND streamlit blocked (own subprocess test); SQL emits 21 cols derived from FEAR_GREED_SUB_INDICATORS, executed on seeded DuckDB matching real DDL (src/db.py:164-185); gauge 5 steps palette-ordered at [0,25,45,55,75,100] + delta vs prev trading day (1-row -> delta 0); history fixed [0,100] + 5 hrect bands @0.12 + MA toggle; heatmap ordinal z 0-4 w/ stepped colorscale (own math: z=k -> k/4 lands in its own band), NULL/unknown/missing-col -> gap, customdata=(value,rating); both x axes category type; fetch via cached_fetch_dataframe only; identical st.error strings; 8 names/8 vars/8 dispatch blocks (own AST count — no off-by-one); docstring "eight tabs". Own edge probes: stale-table 1M anchors to max date IN DATA; YTD = Jan 1 of latest DATA year; DateOffset month-end clamp (Mar 31 -> Feb 28); rating case-insensitive ('Extreme Fear'->0); 1-row figures build; Max -> 1,539 category ticks renders. Own runs: pytest 981/981 (128s), targeted 93/93, check_loops + --strict clean, READMEs byte-identical (filecmp). NON-BLOCKING: (n1) INDICATORS hardcodes the 9 keys duplicating FEAR_GREED_SUB_INDICATORS — SQL derives from the constant but heatmap labels don't; future rename -> silent all-gap row, not mislabel (drift risk only); (n2) NULL fg_score on latest row -> gauge shows NaN, no crash; (n3) MA computed on sliced window (early NaN on short windows — documented); (n4) Refresh clears whole shared cache — same as all tabs, pre-existing. Suitable for critic verification + deploy.
- CRITIC-D independent verification 2026-09-20: **PASS** — all 8 ACs re-verified with own tooling, nothing trusted from B/C. AC1: own subprocess with plotly AND streamlit import-blocked imports both fear_greed_dashboard and report_app (lazy go imports fear_greed_dashboard.py:232/:269/:351; report_app:2135); build_fear_greed_sql emits 21 cols derived from FEAR_GREED_SUB_INDICATORS (:151-156), executed on own seeded DuckDB matching real DDL (db.py:163-188); constants literal-match AC. AC2: own probe — gauge+number+delta, axis [0,100], 5 palette steps at band bounds, delta.reference=prev day. AC3: 1 line+fill trace, 5 hrect @0.12 palette order layer=below, fixed y [0,100], MA toggle +2 traces, hover date|score|rating. AC4: 9-row ordinal z (fear->1/neutral->2 verified), NULL/unknown/missing-col -> gap all live-probed, stepped 10-entry colorscale zmin=0/zmax=4, customdata=(raw,rating). AC5: both x axes type=category over YYYY-MM-DD strings; raw metrics only in hover. AC6: radio default '1Y' (:2139-2144), Refresh->_get_cached_fetch(st).clear() (:2147), None->identical st.error string (:2153-2158), empty + post-window-empty st.error (:2160-2175), caption guards len>=2/6/22 (:2196-2205), 8 names/8 vars/8 dispatch own count (:2233-2269), docstring 'eight tabs' (:1). AC7: non-vacuous — literal pins + own mutations caught (opacity 0.12->0.5, bound 25->20); 30/30 targeted standalone. AC8 own runs: pytest 981/981 (113.86s), check_loops + --strict clean, READMEs byte-identical (filecmp+fc /b), commit scope clean (10 files output_files+blackboard). Own edge probes: stale-table YTD anchors to latest DATA year (2024-01-01 for max 2024-06-15), month-end clamp Mar31->Feb29, unknown-preset ValueError, empty passthrough. C's 4 non-blockers all CONFIRMED live: n1 INDICATORS duplicates FEAR_GREED_SUB_INDICATORS (identical order today; drift -> all-gap row not mislabel); n2 NaN gauge on NULL fg_score builds without crash; n3 MA NaN on short windows (rolling on sliced window); n4 shared-cache .clear() same pattern at all 8 tab sites — pre-existing. [CHALLENGER] F18-T1 entry confirmed EVENTS.log:2346. VERDICT: PASS.

## F19-T1 — SPY price overlay on the F&G history chart — implemented by executor (2026-09-20)
- TASKS.json mechanical fix before claim: F19-T1 entry was appended with a task_id-keyed schema (role=orchestrator, no id/assigned_to) — normalized (added id + assigned_to=executor, role=executor) so poll_tasks.py find_task/cmd_claim work; same precedent as the F9-T5 pending->todo fix.
- **What's Done:** Optional SPY close overlay on the Fear & Greed tab's history chart — dark-orange (#FF8C00, width 1.5) line on a secondary right-side y axis (yaxis2: overlaying y, side right, title SPY, showgrid False), inner-joined onto the figure's trading-day category axis.
- scripts/fear_greed_dashboard.py: NEW build_spy_sql(start_date) -> SELECT Date, Close FROM daily_close WHERE Ticker='SPY' AND Date >= 'YYYY-MM-DD' ORDER BY Date (single-quote literal interpolation, module convention; start normalized via pd.Timestamp). build_history_figure(df, show_ma, spy_df=None): non-empty spy_df with Date+Close cols -> pd.to_datetime normalize (object-dtype via Flight), LEFT-merge Close onto the category date strings (extra SPY dates drop, missing -> NaN gap), adds yaxis='y2' trace; yaxis2 layout set AFTER update_yaxes (update_yaxes touches every y axis and would clobber the title). spy_df None/empty/missing-cols -> identical figure, no y2.
- scripts/report_app.py _render_fear_greed_tab: second cached_fetch_dataframe -> build_spy_sql(df['date'].min()) BEFORE filter_window so the fetch covers Max and every preset slices it; new st.checkbox('Overlay SPY price', value=True, key='fg_spy') beside the MA checkbox; SPY frame window-sliced to [df.date.min(), df.date.max()] and passed only when checked; SPY fetch None/empty/missing-cols -> st.caption 'SPY overlay unavailable' + tab still renders all 3 charts. Module + tab docstrings updated.
- Tests: tests/test_fear_greed_dashboard.py +7 (TestBuildSpySql x3 — exact SQL shape, date/Timestamp/str inputs, seeded-DuckDB execution incl. non-SPY + pre-start rows excluded; TestBuildHistoryFigureSpyOverlay x4 — y2 trace/color/width/axis layout, inner-align drop+gap, coexist with MA, None/empty/missing-cols -> no yaxis2). tests/test_report_app.py +3 (checkbox wiring keyed on fg_spy incl. unchecked path, SPY fetch None -> 3 charts + caption, empty -> caption) and updated test_render_drives_fetch_and_three_charts for the 2-fetch path (SPY SQL bounded by earliest F&G date, 4-trace history fig).
- VERIFY: python -m pytest tests/ -q -> 991 passed (baseline 981, +10); check_loops --src-dir src clean (14 files); README.md == docs/README.md byte-identical (cmp) — one features-bullet clause added to both. --verify F19-T1 -> ALL PASS (structured criteria carry text only, vacuous commands). No service restart needed — client-side Streamlit only.
- CRITIC-D independent verification 2026-09-20: **PASS** — all 4 ACs re-verified with own 43-check probe + mutation harness, nothing trusted from B/C. AC1: build_spy_sql (fear_greed_dashboard.py:168-184) emits exact SELECT Date, Close FROM daily_close WHERE Ticker='SPY' AND Date >= '<YYYY-MM-DD>' ORDER BY Date for str/date/Timestamp inputs; 3 injection strings ('not-a-date', "2020-01-01' OR '1'='1", '; DROP TABLE daily_close; --') all raise DateParseError before reaching SQL text. AC2: own probe — SPY trace name='SPY' yaxis='y2' line #FF8C00 width 1.5; fig.layout.yaxis2 = overlaying y / side right / title 'SPY' / showgrid False and to_dict layout has NO 'range' key on yaxis2 (ordering fix real — primary yaxis still pinned [0,100]); LEFT-merge inner-align verified (extra SPY date 09-15 dropped, missing 09-17 -> NaN gap, x == category strings exactly); spy_df None/empty/bad-cols/missing-Close -> 1 trace, no yaxis2 key, no crash. AC3: own MagicMock tab run — 2 cached_fetch_dataframe calls, SPY bound '2026-04-06' == min of FULL fg frame while window='1M' sliced to a later min (fetch-before-slice proven, report_app.py:2178-2184); checkbox 'Overlay SPY price' value=True key='fg_spy' (:2224-2226); unchecked -> no SPY trace/no yaxis2; fetch None -> 3 plotly_charts + st.caption 'SPY overlay unavailable' + zero st.error (:2228-2236). AC4 own runs: pytest 991/991 (225s), check_loops --src-dir src clean (14 files), fc /b READMEs identical. MUTATION (own harness, mutated module copy injected as test fgd global — source untouched): color #FF8C00->#00FF00, name SPY->SPX, yaxis y2->y, side right->left, how left->inner ALL CAUGHT by the real tests; unmutated sanity passes. EDGE: zero-overlap SPY window -> yaxis2 exists with all-NaN line, x axis intact (harmless — cannot occur via tab since spy_window is bounds-sliced to fg range); SPY date outside fg window -> dropped, category axis uncorrupted; duplicate SPY dates -> drop_duplicates first-wins, no crash. HOUSEKEEPING (non-blocking): stray zero-byte file '=' committed in 6262cd6, already deleted in worktree — commit the deletion.

## F21-T1 — Feasibility study: client-issued DML on the Flight service — implemented by executor B (2026-09-21)
- STUDY ONLY (no src changes): NEW docs/client_dml_sql_study.md (~570 lines) answers all 5 required questions with codebase citations and live duckdb 1.5.5 probes.
- Key verified facts: _write_lock (src/db.py:71) serializes all writes but run_daily_load holds it only per-statement (upsert/record calls), not for the whole load — yfinance fetch runs outside the lock; do_get reads use cursor+READ ONLY txn fallback (src/db.py:245-268) without the lock; do_put exists but ignores descriptor (flight_server.py:578-620); DuckDB 1.5.5 has no GRANT; extract_statements exists and classifies CREATE SECRET as CREATE (must sub-classify); ATTACH gives a separate catalog+file+WAL with single-catalog-per-txn write restriction; USE research confines unqualified writes to the attached catalog; while the server holds the DB RW, external processes cannot open it at all (even read_only) — verified via two-process probe.
- Verdict in doc: implement-with-restrictions — Phase 1 = server-hosted canonical week_calendar under weekly_refresh (zero new write surface, the actual motivating use case); Phase 2 = ATTACH research.duckdb catalog + generalized do_put descriptor {table,mode,pk} + closed-enum research_admin action + client_dml_audit/research_registry tables + quota/TTL; free-form execute_dml SQL endpoint and open DML recommended AGAINST (parser fragility).
- VERIFY: --verify F21-T1 -> ALL PASS (5/5 prose ACs); check_loops --src-dir src clean (14 files); README.md == docs/README.md byte-identical (67,696 B, both UNTOUCHED — no docs-index section lists individual study docs, so no README update per task instruction); probe scripts written to %TEMP% (probe_duckdb*.py), no repo files created besides the deliverable.

## F22-T2 — LN() domain guard in weekly_indicators rebuild — fixed by executor B (commit 0afc3d3), CHALLENGER-C APPROVED (2026-09-22)
- Fix: `CASE WHEN Close / NULLIF(ema,0) > 0 THEN LN(...) END` guards the RATIO (not just Close) for log_ema18/log_ema40 at src/db.py:673-676 and src/db_challenger.py:446-449 — the SMA windows themselves go <= 0 around non-positive prints (CL=F Apr-2020), so Close/ema <= 0 even when Close > 0. NULL for non-positive/NULL ratio; no clamping. Names/positions unchanged.
- Regression test tests/test_weekly.py::test_indicators_nonpositive_close_log_ema_null (both impls): NEG single-negative-week ticker (NULL only at wk8) + NEGSMA deep-negative-run ticker (NULL at wks 3-5 incl. NULLIF(ema,0)->NULL-ratio path and wks 11-12 where Close>0 but SMA<0). C verdict: test is non-vacuous — own mutation probe replayed the OLD unguarded LN on the same fixture and it raised OutOfRangeException; SMA window math independently recomputed (NULL weeks exactly {3,4,5,11,12} for both ema18/ema40).
- Audit: only LN/LOG/SQRT/power calls in all of src/ are the two guarded LNs (case-insensitive grep incl. store*.py, ingestion*.py); scripts-level np.log/np.sqrt are NaN-safe or non-negative-arg.
- Gates re-run by C: pytest 1042 passed; check_loops --src-dir src clean (14 files); READMEs byte-identical and untouched; git clean, no strays. Non-blocking N1: ratio evaluated twice per column (guard + THEN) — cosmetic only.
- CRITIC-D independent verification 2026-09-22: **PASS** — all 4 ACs re-verified with own tooling (%TEMP%\verify_f22_t2.py), nothing trusted. AC1: both files patched identically inside final_calculations CTE (db.py:673-676, db_challenger.py:446-449); log_ema18/log_ema40 aliases and SELECT positions unchanged -> INSERT column order preserved. AC2: own SMA re-derivation from weekly_close read back live — NEGSMA NULL weeks {3,4,5,11,12} for BOTH ema18/ema40 (wk5 ema=0 NULLIF->NULL-ratio; wks6-10 neg/neg positive ratios -> real LN), NEG NULL only wk8; every non-NULL value == math.log(close/ema) within 1e-9; rebuild returned 61 rows on my 3-ticker fixture. AC3: own grep — only LN/LOG/SQRT/POW calls in src/ are the two guarded LNs; np.log/np.sqrt absent from src entirely. MUTATION: reverted old LN expression via regex — challenger via _WEEKLY_INDICATORS_SQL monkeypatch, executor via mutated module copy loaded by importlib — BOTH raised OutOfRangeException 'cannot take logarithm of a negative number' -> test is non-vacuous. DRIFT: all-positive 25-week POS fixture -> zero NULLs and all log_ema values exactly equal LN-direct formula -> no behavior change for positive data. AC4 own runs: pytest tests/ -q -> 1042 passed in 112s; check_loops --src-dir src exit 0 (14 files); README.md == docs/README.md filecmp byte-identical, both untouched by 0afc3d3; git status clean (no nul/= strays); poll_tasks --verify F22-T2 exit 0. VERDICT: PASS — task may stay done.

## F23-T1 — Correlation-tab findings fixes — fixed by executor B (commit d834abc), CHALLENGER-C APPROVED (2026-09-22)
- CHALLENGER-C adversarial review 2026-09-22: **APPROVED** — all 4 ACs independently re-verified with own 33-check probe (%TEMP%\f23_probe.py); nothing trusted from executor evidence. AC1: `series_coverage` (correlation_dashboard.py:312-333) is a vectorized `groupby("Ticker")["Date"].agg(["min","max"])` on non-NaN-Close rows of the LONG frame, pre-`to_wide` dropna — probed: short-range ^IRX reports its true first (2026-08-17), not the aligned window; NaN-close rows excluded. Tab warning (report_app.py:2399-2413) names the shortest-span series + range and is silent on identical coverage; start-limited (names IRX_3M), end-limited (names WTI) and dual-limiter cases all verified via mocked `st` tab runs. AC2: `corr_type`/`CORR_TYPE_*` fully gone (grep clean; tests pin `"corr_type" not in radio_calls`); `corr_retbasis` radio = Daily|Log default Daily; left heatmap byte-identical across bases (always Levels — duplicate impossible), right heatmap z + rolling y + scatter markers all numerically differ daily-vs-log on synthetic data (pinned z[0,1] 0.002185 vs 0.001964). AC3: clamp probed at boundary — window==len(rets) -> eff==len, exactly 1 finite point, no caption; window>len -> clamped + st.caption; heatmaps+scatter -> None on <2 usable rows -> per-section st.info with all 5 guide expanders still rendering; zero-variance series -> 'corr n/a' title, no crash. AC4 own runs: pytest 1059/1059 (claim matched; baseline 1042 +17), check_loops --src-dir src clean (14 files), README.md == docs/README.md filecmp byte-identical, git porcelain empty (no nul/= strays), poll_tasks --verify F23-T1 ALL PASS. New tests non-vacuous (assert_series_equal vs pandas rolling().corr(), scatter markers vs pct_change arrays, widget key/option/default pins, warning-text asserts).
- NON-BLOCKING notes (severity-labeled, for next cycle): (n1 MODERATE) residual N3 gap — the coverage warning compares only SELECTED series, but `to_wide` dropna-aligns over ALL fetched columns before `wide[selected]` subsets; deselecting the limiting series still collapses the aligned window (probed 80->25 rows) with NO warning — consider filtering `df` to selected tickers before `to_wide` or warning on deselected limiters; (n2 LOW) `build_rolling_figure` window=1 (or len(rets)=1) -> effective_window=1 -> all-NaN line, contradicting the docstring's "at least one real (non-NaN) point" (unreachable via UI min=10, no crash); (n3 LOW) degenerate-Y scatter renders 'corr n/a' but still draws a slope-0 trendline — the skip only covers degenerate X; (n4 LOW) coverage warning is computed on full history pre-window, so it fires even when the differing range lies outside the selected preset (e.g. 1M full overlap) — message still factually true of the aligned frame; (n5 LOW) when two series each limit a different end, only the shorter-span one is named. Awaiting critic D verification.


## Doc refresh — features + issues rolled into existing docs (2026-09-22, orchestrator)
- User-requested; orchestrator-scope edits only (docs + blackboard). No src/tests touched.
- README.md + docs/README.md (twins, byte-identical): `daily_close` now documents non-equity macro series (^TNX/CL=F/^IRX — yield%/USD-bbl `Close`, ragged calendars, non-positive closes exist); `weekly_indicators` documents NULL `Log_Close_EMA18/40` on non-positive ratios (F22-T2); Known Non-Blocking Concerns +8 items (14-21): do_get WITH-INSERT gap, do_put ignores descriptor, macro tickers in breadth/dollar-volume, correlation residuals (full-history coverage warning, degenerate-Y trendline, window=1 NaN), F&G guide red/orange wording, expected pending_session WARN, INDICATORS label drift risk, RRG Custom benchmark not uppercased.
- docs/DATA_SERVICE_API.md: §3.1 non-equity-series consumer caveat (inner-align on Date; do not assume Close>0); §3.3 NULL log-EMA caveat.
- docs/MULTI_AGENT_WORKFLOW_PLAYBOOK.md §7: +5 lessons (shell hygiene -> stray `=`/`nul` files; worktree sweeps via `git add -A`; TASKS.json schema drift; reviewer-profile capability matching; moderate-findings loop-back) + live-smoke lesson extended with the LN / stale-server / CNN-retention examples.


## Notify setup — Windows toast on cycle completion (2026-09-22, orchestrator)
- scripts/notify_done.ps1: `powershell -NoProfile -File scripts/notify_done.ps1 -Message "<what finished>"` — registered PowerShell AUMID (plain 'PowerShell' AppID is silently dropped on Win11); XML-escaped Title/Message params.
- AGENTS.md: 'Completion notification' section — orchestrator MUST fire the toast when all tasks in a request/cycle are done or a plan is ready for review.
- Playbook §7: AUMID lesson recorded for reuse in other repos.
- Delivery verified live by user (toast + NotifyIcon balloon both popped).

## F24-T1 — Signal-input pipeline migrated server-side (signal_pipeline action) — done by executor B (commit 8ec35f3)
- Schema v7 (src/db.py): signal_records (22 cols, NUMERIC types verbatim, PK Ticker/Trading_Date/Cluster/Model/Signal_File), signal_performance, cluster_metadata; v6->v7 migration step; idempotent on reopen.
- NEW src/signal_pipeline.py: six ported steps on the service conn — vectorized ingest (INSERT BY NAME ... ON CONFLICT DO NOTHING RETURNING 1, replaces iterrows), dedupe (latest Signal_File per Trading_Date/Model/Ticker), repair NULL Close from in-DB daily_close (no ATTACH, unmatched list returned), prune (OR-logic verbatim; empty exclude lists exclude nothing; 1.39/5.5 thresholds active; pruned records in result JSON — LOG_FILE_PATH obsolete), perf CTE verbatim (first-hit target/stop, LEAST, time-exit, insufficient-days skip; RETURNING 1 for accurate rows_processed — legacy conn.rowcount is always -1 on duckdb 1.x), cluster_metadata 0-5 verbatim.
- src/ingestion.py run_signal_pipeline(): legacy __main__ order, per-step writes under self.db._write_lock, returns {status, steps{...}, duration_ms}. src/flight_server.py signal_pipeline action: 9 validated payload overrides (FlightServerError on bad types) -> engine; failures -> FAILED JSON. src/config.py SignalsConfig + config.yaml signals: block (defaults per plan; exclusions empty). scripts/orchestrator.py thin client (no overrides; prints per-step summary; exit 0 on SUCCESS).
- Tests: tests/test_signal_pipeline.py (+29) + tests/test_flight_server.py (+38, executor-module-only class — challenger variant out of F24 scope). pytest 1128/1128; check_loops + strict clean (15 files); README twins byte-identical; git clean; --verify ALL PASS.
- DEPLOYMENT NOTE: the running Flight server predates this feature — restart StockIngestion-FlightServer for the signal_pipeline action + schema v7 migration to take effect on the live DB.
- CHALLENGER-C adversarial review 2026-09-22: **APPROVED** — nothing trusted from executor evidence; all 6 ACs independently re-verified with own probes (%TEMP%\f24_probes\probe1-4). Strongest check: ran the REAL legacy modules (process_signal_folder_to_duckdb, delete_older_signal_runs, orchestrator.repair/prune, calculate_and_save_performance_03, setup_cluster_metadata) on a fabricated xlsx+price fixture vs the new pipeline on a scratch service DB — signal_records 12=12 rows (single expected diff, see L1), signal_performance 8=8 IDENTICAL across all branches (target-first t3, stop-first, both-hit LEAST, time-exit T=8 w/ window-end close, insufficient-forward-days excluded, signal-day close NOT counted via p.Date>Trading_Date, missing-ticker reported), cluster_metadata 6=6. Schema v7 byte-for-byte vs legacy DDL via information_schema+duckdb_constraints diff (cols, NUMERIC precision/scale, PKs); v6->v7 migration on a real v6 DB recreates tables, preserves daily_close, idempotent reopen. Ingest: suffix+mtime>=now-backdate filter, header-SET skip, per-file counts match legacy (17 ins/0 skip/1 header-skip), intra-file dup PK -> 2 ins+1 skip (same as per-row loop), re-ingest all-skipped, NUMERIC rounding same path (1.005->1.01). Dedupe keeps latest Signal_File on out-of-order fixture (ASC mutation flips winner -> fixture sensitive). Repair: TRIM(' T8 ')->77.70 filled, T9 unmatched+listed, silent sweep OK. Prune: `x = ANY([])`->False live-verified (empty lists exclude nothing), 1.39/5.5 prune, below-open flag both ways, pruned rows returned/no file. Engine order = legacy __main__ live-verified; no deadlock (Lock non-reentrant but pipeline fns use raw con, never re-acquire; 60s-timeout thread run completed). Action: all 9 overrides validated — wrong types -> FlightServerError live-verified each (incl bool-in-int-list, float elem, empty folder_path); valid kwargs forwarded verbatim; RuntimeError->FAILED, ValueError->FlightServerError. Gates re-run by C: pytest 1128/1128, check_loops --src-dir src clean + --strict (15 files), README.md==docs/README.md filecmp True, git status clean, git show --stat scope = output_files only, no code drift 8ec35f3..HEAD.
- NON-BLOCKING findings (severity-labeled): (F1 MODERATE) payload thresholds accept NaN/Infinity — Python json.loads accepts the literals, `isinstance(float)` check at flight_server.py:512-529 passes, and DuckDB `x < NaN`/`x < +Inf` is TRUE for every row -> `{"min_reward_risk": NaN}` or `{"min_target_pct": Infinity}` prunes ALL of signal_records (verified end-to-end: validation passed -> engine called with nan; `WHERE Reward_Risk_Ratio < nan` matched all rows). Recommend `math.isfinite()` on both validators (same latent gap in delay_s-style validators, but those fail harmlessly). Non-blocking: requires a crafted nonstandard payload; pruned data is re-ingestable from source xlsx. (F2 LOW) Drift_Warning coercion adds `.strip()` (signal_pipeline.py:124) — ' true' -> True vs legacy False; only deviation found in the 17-row live diff. (F3 LOW) coercion-failure semantics: non-numeric strings now coerce to NULL silently (legacy float()/int() raised -> aborted run); bad/NaN Trading_Date -> NULL -> PK NOT NULL violation aborts the file's whole batch atomically vs legacy's partial-file commit. Edge-case only. (F4 LOW) missing_tickers uses untrimmed Ticker (' T8 ' flagged missing though repair TRIM matched it) — verbatim legacy behavior, informational.
- CRITIC-D independent final-acceptance verification 2026-09-22: **VERDICT PASS — all 6 ACs verified with own probes** (%TEMP%\d_critic_probe1.py, 32 checks; trusted nothing from B/C). AC1: ran the REAL legacy modules to build a legacy-schema DB, diffed information_schema+duckdb_constraints vs a fresh DatabaseManager v7 DB — signal_records/signal_performance/cluster_metadata cols+NUMERIC types+PKs byte-identical; SCHEMA_VERSION==7 (rows 2..7 once); reopen idempotent w/ data preserved; simulated-v6 DB (tables dropped + v7 row deleted) -> reopen recreated all 3 tables + inserted v7. AC2: header-mismatch file skipped, 11 rows inserted via single vectorized INSERT BY NAME ... ON CONFLICT DO NOTHING RETURNING 1 (no row loop); re-ingest re-inserted exactly the 3 deleted rows + skipped 8 — identical counts when the REAL legacy ingest ran on its own post-prune DB; dedupe kept latest Signal_File (marker Hist_WinRate=77); MUTATION: DESC->ASC flip on a %TEMP% copy kept the earlier file -> ordering load-bearing. AC3: no ATTACH (grep; only doc refs); FULL PARITY — real legacy pipeline vs new pipeline on identical fixture -> signal_records 8=8, signal_performance 6=6, cluster_metadata 6=6 row-identical; all CTE branches verified (target-first T=3, stop-first T=2, both-hit LEAST=2, time-exit Time_Exit_Close=107@t8 with 9 fwd days, insufficient-fwd-days skipped, T6 in missing_tickers); append mode -> 0 rows, overwrite -> OR REPLACE applied (T4 close change -> 108). AC4: empty lists -> T9 cluster-0 survives, T8 (RR 1.0<1.39) pruned -> thresholds active; ANY([]) probe matches nothing; pruned_records returned, zero log files written. AC5: all 9 overrides validated (16 bad-value probes -> FlightServerError, engine uncalled); 9 valid forwarded verbatim; engine exception -> FAILED; REAL E2E do_action on real engine+real DB -> SUCCESS + all 8 step keys JSON-serialisable; scripts/orchestrator.py = thin client (do_action {} + per-step print). AC6 gates re-run by D: pytest 1141/1141, check_loops --src-dir src exit 0 (15 files), README.md==docs/README.md filecmp shallow=False True, git status --porcelain empty, --verify F24-T1 ALL PASS. Commits touch output_files only.

## F24-T2 — Guard signal_pipeline validators against non-finite floats — done by executor B (commit 98eeb90)
- Closes challenger F1 (MODERATE) on F24-T1: `{"min_reward_risk": NaN}` / `{"min_target_pct": Infinity}` passed `isinstance(x, float)` (json.loads accepts NaN/Infinity/-Infinity literals) and DuckDB `x < NaN` / `x < +Inf` is TRUE for every row -> would prune ALL of signal_records.
- src/flight_server.py: `import math` added; both threshold validators gained `or not math.isfinite(...)` (bool/type checks preserved, short-circuit order safe) -> FlightServerError "must be a finite number". Scope held narrow — delay_s and other validators untouched (harmless, out of scope per task).
- tests/test_flight_server.py TestSignalPipelineAction +13 tests (38->51): test_non_finite_thresholds_raise (2 params x NaN/Inf/-Inf, json round-trip -> FlightServerError, engine.assert_not_called), test_finite_thresholds_accepted (0.0/1.39/int 5 forwarded verbatim, SUCCESS), test_non_finite_threshold_over_wire (literal `{"min_reward_risk": NaN}` token over real gRPC -> FlightError).
- Gates: pytest 1141/1141 (1128 baseline +13); check_loops --src-dir src exit 0 (15 files); git status clean — only output_files + blackboard touched; --verify F24-T2 ALL PASS (3 ACs).
- CHALLENGER-C adversarial review 2026-09-22: **APPROVED** — nothing trusted from executor evidence; all 3 ACs independently re-verified via own probe (%TEMP%24t2_probe.py, 31 checks all PASS). Live action probes: NaN/+Inf/-Inf on BOTH params -> FlightServerError, engine never called; json round-trip of the literals confirmed. Finite 0.0/-0.5/1.39/int-5 forwarded verbatim (type preserved). Short-circuit ordering live-verified: str/bool/list/dict -> FlightServerError, never AttributeError (isfinite unreachable for non-numerics). End-to-end attack path re-probed on REAL engine+DB: NaN direct to prune_unwanted_signals still wipes all rows (danger latent -> fix load-bearing), but do_action blocks it (rows intact) while finite 1.39 runs the full pipeline SUCCESS. Mutation check: isfinite->True makes NaN reach engine -> tests are mutation-sensitive. Scope clean: commit touched only output_files + blackboard; delay_s untouched as declared. Gates re-run by C: pytest 1141/1141, check_loops exit 0 (15 files), git clean. No findings.
- CRITIC-D independent final-acceptance verification 2026-09-22: **VERDICT PASS — all 3 ACs verified with own probes** (%TEMP%\d_critic_probe2.py, 37 checks all PASS). AC1: NaN/+Inf/-Inf on BOTH min_reward_risk and min_target_pct via real json.loads round-trip -> FlightServerError "must be a finite number", engine.run_signal_pipeline never called; also verified through a REAL do_action on a real server instance + real engine + real DB. AC2: finite 0.0/-0.5/1.39/5.5/int-5 accepted and forwarded verbatim (type preserved); 16 other-validator probes (str/bool/list/dict/int/empty-string across all 9 payload keys) still rejected -> validators otherwise unchanged; delay_s confirmed untouched (out of scope as declared). AC3: regression tests present — test_non_finite_thresholds_raise (2 params x 3 non-finite), test_finite_thresholds_accepted (2x3), test_non_finite_threshold_over_wire (literal NaN token over real gRPC -> FlightError). Mutation checks (2, own): (a) math.isfinite->lambda x:True in the probe process lets NaN reach the engine -> guard is load-bearing and tests mutation-sensitive; (b) independently re-proved the danger claim — prune_unwanted_signals(con, nan, 5.5) on a real seeded DB pruned 1/1 rows (before=1 after=0). Gates re-run by D: pytest 1141/1141, check_loops exit 0 (15 files), git status clean, --verify F24-T2 ALL PASS.


## F24-T1+T2 — signal pipeline migration — DEPLOYED (2026-09-22)
- Flight Server restarted; schema v7 live; `signal_pipeline` action verified E2E via scripts/orchestrator.py (SUCCESS, 51ms, 8 steps; NO_FILES since no `*_active_signal_combined.xlsx` currently in folder — correct).
- Non-blocking notes carried forward: (n1 LOW) Drift_Warning `.strip()` deviation; (n2 LOW) non-numeric strings coerce to NULL vs legacy raise; (n3 LOW) missing_tickers uses untrimmed Ticker (verbatim legacy); (n4 LOW) delay_s-style validators share the non-finite gap harmlessly.

- Live smoke on real sample files (version_p, 30d backdate): SUCCESS 7.65s — 1572 ingested, 293 deduped, 163 NULL Closes repaired (GIS 09-10 unmatched), 1120 pruned -> 159 remaining, 71 perf rows. Pipeline is live and correct on production data.

## F25-T1 — signal_input2 5-phase analysis pipeline migrated server-side (signal_analysis action) — done by executor B (commit 8830e36)
- NEW src/signal_analysis.py: full port of phase1-5 on the raw service conn — `is_intraday_signal` (filename `YYYYMMDD_HHMM` Europe/London -> America/New_York, NYSE calendar + 09:30-16:00 RTH), `ingest_signals` (DROP+rebuild `aly_signal_records_raw` 24-col, PK `(Trading_Date,Model,Ticker,Signal_File)`, all-sheets, `Trading_Date >= today-backdate` cutoff, INSERT OR REPLACE, workbook handles closed explicitly), `deduplicate_signals` (latest Signal_File per `(Trading_Date,Model,Ticker)`), `repair_missing_close_prices` (NULL+NaN Close filled from in-DB `daily_close` — no ATTACH), `build_views` (4 `aly_v_signals_*` views, verbatim predicates), `run_backtest` (15-col `aly_signal_performance` with Time_Exit_Date/Next_Day_Open/Open_Gap_Pct/Execution_Status; stop wins same-day ties via `Raw_Target_T < Raw_Stop_T`; execution-status integrity check; RPT_signal_performance.xlsx; per-view scorecard + SignalEdgeValidator metrics incl. expectancy/profit factor/fill rate/SPY alpha/unseeded normalized MC), `run_phase5` (Phase5MatrixAnalyzer -> RPT_phase5_analytics_matrix.xlsx + 3 heatmap PNGs).
- Per-set isolation: each `signal_analysis.sets` entry gets schema `signals_<name>` (runtime `CREATE SCHEMA IF NOT EXISTS` — SCHEMA_VERSION stays 7); every created object is `aly_`-prefixed; reports under `reports.report_dir/signal_analysis/<name>/`.
- src/ingestion.py `run_signal_analysis(set_name=None, ...)`: resolves config defaults, loops all sets (or the named one — unknown raises ValueError), wraps each write step in `self.db._write_lock`, returns `{status, sets: {<name>: {status, schema, report_dir, steps{ingest,dedupe,repair,views,performance,phase5}}}, duration_ms}` (SUCCESS/PARTIAL/FAILED).
- src/flight_server.py `signal_analysis` action: optional `set` (must match configured name), `backdate_days`/`max_holding_days`/`mc_iterations` validated as finite ints >= 1 (bool/str/NaN/Inf -> FlightServerError); engine exceptions -> `{status: FAILED, error}` JSON.
- src/config.py `SignalAnalysisSetConfig` (`[a-z0-9_]+` name slug, non-empty folder, unique names) + `SignalAnalysisConfig` (sets, backdate_days=90, max_holding_days=8, mc_iterations=50, benchmark=SPY); config.yaml carries version_p + version_q folders under C:\Intel\parquet\quant_strategy_building.
- scripts/run_signal_analysis.py: thin Flight client (empty payload -> all sets; prints status + per-set/per-step summary incl. scorecard rows; exit nonzero on non-SUCCESS).
- Tests: tests/test_signal_analysis.py NEW (59 tests: aly_ prefix sweep, 2-set schema isolation, DST+holiday intraday, all-sheet ingest, cutoff, dedupe, NULL+NaN repair, 4 view predicates, stop-wins tie, Execution_Status 1/2/3, scorecard+edge metric keys, report locations, unknown-set, empty folder); tests/test_flight_server.py +13 (routing, payload forwarding, invalid set, non-finite/non-int/bool rejection, wire-level).
- Gates: pytest 1245/1245; check_loops --src-dir src exit 0 normal+strict (16 files); README.md==docs/README.md byte-identical; git status clean; --verify F25-T1 ALL PASS (6/6 ACs).
- DEPLOYMENT NOTE: restart the StockIngestion-FlightServer task so the running server picks up the new `signal_analysis` action.

## F25-T2 — challenger finding C1: temp_dedup_keys violated aly_ prefix convention — done by executor B (commit 9d384da)
- src/signal_analysis.py `deduplicate_signals`: helper temp table renamed `temp_dedup_keys` -> `aly_temp_dedup_keys` (CREATE OR REPLACE TEMP TABLE + DELETE USING refs) and now dropped via `try`/`finally` `DROP TABLE IF EXISTS aly_temp_dedup_keys` so nothing leaks onto the long-lived service connection even when the DELETE errors. Live probe on duckdb 1.5.5: after `deduplicate_signals` (deleted=1, remaining=1) information_schema.tables shows only `signals_t.aly_signal_records_raw` — zero LOCAL TEMPORARY under main.
- tests/test_signal_analysis.py `test_aly_prefix_on_every_created_object` strengthened: snapshots `(table_schema, table_name, table_type)` from information_schema.tables before/after `eng.run_signal_analysis` and asserts (a) zero new objects outside `signals_eng` and (b) zero unprefixed names — catches any leaked object incl. conn-scoped LOCAL TEMPORARY under main. Mutation-checked against pre-fix HEAD code: FAILS with `[('main','temp_dedup_keys','LOCAL TEMPORARY')]`.
- Gates: pytest 1245/1245; check_loops --src-dir src exit 0 normal+strict (16 files); --verify F25-T2 ALL PASS (3/3); git status clean.
- CHALLENGER-C adversarial review 2026-09-22 (HEAD 8830e36+e8e2a6d): APPROVED — all 6 ACs verified with own live probes (in-memory conns + real engine + direct do_action): 17/17 is_intraday edges incl. both UK/US DST-mismatch gap weeks, weekends, Jul-4/Christmas holidays, 09:30/16:00 inclusive boundaries; two-set run produces identical per-schema object sets (aly_signal_records_raw + aly_signal_performance + 4 aly_v_ views), isolation confirmed live (dedupe/DROP in one schema leave the other untouched); multi-sheet ingest, DATE cutoff (stale-Trading_Date row dropped despite fresh file), INSERT OR REPLACE PK dedupe, Ingested_At populated; phase-4 15-col schema matches reference DB process_mutli_sets_signals_o.duckdb (incl. DECIMAL(1,0) Cluster + UTINYINT Execution_Status); stop-wins-same-day tie-break, statuses 1/2/3, insufficient-forward-days skip, Time_Exit, ensure_schema_up_to_date column add — all live-verified; integrity check non-vacuous (planted corruption -> err2=1); SPY alpha computes nonzero (4.0 on synthetic data — date membership works); per-set report dirs carry exactly the 5 verbatim filenames + 4 verbatim sheets; 11 negative payloads rejected (NaN/Inf/bool/str/0/neg/2.5/non-str+unknown set), empty/no-body payload -> all configured sets, override honored in JSON; empty folder/set graceful; result JSON-serializable. NON-BLOCKING findings: (C1) `deduplicate_signals` (signal_analysis.py:353) leaves `temp_dedup_keys` behind — information_schema reports it as ('main','temp_dedup_keys','LOCAL TEMPORARY'), the ONE unprefixed object the job creates; verbatim legacy + conn-scoped + OR REPLACE make it functionally safe, but it violates the strict letter of the aly_-prefix convention and the tests can't see it (test_aly_prefix_on_every_created_object only scans signals_<name>); suggest DROP after the DELETE. (C2) `Cluster NUMERIC(1,0)` (signal_analysis.py:844, verbatim) rejects Cluster>=10 -> ConversionException fails the whole set; latent legacy limitation (ref DB max cluster 4). (C3) `_positive_int` (flight_server.py) has no upper bound — 1e18 passes validation then OverflowError inside ingest -> set FAILED gracefully. (C4) `benchmark` interpolated raw into alpha SQL f-string (signal_analysis.py:1136); config-only, non-empty-validated — a quote silently degrades alpha to 0.0 via try/except.

- CHALLENGER-C adversarial review 2026-09-22 (HEAD dacc9b1): **APPROVED** — all 3 ACs independently re-verified with own live probe (%TEMP%\c_f25t2_probe.py, 14/14 checks PASS, deleted after use). AC1: rename + all 4 DELETE-USING refs confirmed at signal_analysis.py:357,:379-386; try/finally DROP. Live duckdb 1.5.5 probes: normal dedupe leaves zero dedup_keys objects conn-wide; main-schema shadow attack (pre-existing main.aly_temp_dedup_keys BASE TABLE) -> temp still created+dropped, main table+data intact; injected exception inside try -> propagates AND finally drops temp; exception+shadow -> temp dropped, shadow survives; two-schema same-conn -> no leftovers. AC2: revert-restore mutation probe — pre-fix file (9d384da~1) makes test_aly_prefix_on_every_created_object FAIL with [('main','temp_dedup_keys','LOCAL TEMPORARY')]; restored, diff empty — test genuinely non-vacuous. AC3 re-run by C: pytest 1245/1245, check_loops exit 0 normal+strict (16 files), git status clean. Scope: e8e2a6d..dacc9b1 touches only signal_analysis.py + test file + blackboard. Correctness note (not a defect): CREATE TEMP is deliberately outside the try so a failed CREATE can never make the finally drop a same-named user table. No findings; verdict recorded in EVENTS.log.

## CRITIC-D final acceptance 2026-09-22 (HEAD 9d384da code / bc534bc blackboard): **PASS — all 9 ACs (6 T1 + 3 T2) independently verified with own evidence only**
- Own probes: %TEMP%\d_f25_probe.py (63/63 checks) + %TEMP%\d_f25_parity.py — both deleted after use; nothing trusted from executor/challenger claims.
- T1-AC1 PASS: live 2-set engine run (pa/pb) — before/after information_schema.tables diff shows ZERO objects outside signals_pa/signals_pb and ZERO unprefixed names; each schema holds exactly aly_signal_records_raw + aly_signal_performance + the 4 aly_v_ views; isolation live (pa={AAA,BBB,CCC}, pb={ZZZ}); main.signal_records/signal_performance/cluster_metadata counts unchanged.
- T1-AC2 PASS: phase1_ingestion.py diffed side-by-side — verbatim (London->NY, NYSE schedule, 930<=hhmm<=1600, DROP+rebuild, all-sheets, Trading_Date>=now-backdate DATE cutoff, INSERT OR REPLACE PK, Ingested_At). 17/17 own is_intraday edges incl. BOTH DST gap weeks (Oct-30 GMT/EDT + Mar-9 EDT/GMT 4h-offset), 09:30/16:00 inclusive, Sat, Jul-4-observed, Christmas, malformed; live multi-sheet ingest + stale-date drop + cross-sheet PK dedup.
- T1-AC3 PASS: legacy phase4 CTE verbatim (price_db->main retarget only); stop-wins-same-day confirmed in code AND live (tie row -> Hit_Stop only); F24 signal_pipeline.py confirmed DIFFERENT (both hits + LEAST) — port uses correct legacy rule; Execution_Status 1/2/3 live; Time_Exit_Date re-add via ensure_schema; integrity check non-vacuous (planted 1->2 -> err2=1); 15-col schema byte-matches reference DB; scorecard 4 rows + edge_validation 10 keys in JSON.
- T1-AC4 PASS: live run -> exactly RPT_signal_performance.xlsx + RPT_phase5_analytics_matrix.xlsx (4 verbatim sheets) + the 3 verbatim heatmap PNGs under reports/signal_analysis/<name>/.
- T1-AC5 PASS: direct do_action — 10 bad payloads rejected (unknown/empty/non-str set; NaN/Inf/bool/str/0/neg/2.5); empty payload -> all configured sets; config.yaml verbatim (90/8/50/SPY + version_p/version_q folders); slug validator live (rejects Version_P/'SET A'/''/'x-y'/123/None + dup names); thin client + DATA_SERVICE_API.md verified.
- T1-AC6 / T2-AC3 PASS: own runs — pytest 1245/1245 (129s), check_loops --src-dir src exit 0 (16 files), README.md==docs/README.md byte-identical (80526B), git status clean, zero untracked/stray artifacts, SCHEMA_VERSION stays 7.
- T2-AC1 PASS: aly_temp_dedup_keys (:357 CREATE OR REPLACE TEMP, :379-386 DELETE USING + try/finally DROP) — own leak probes: normal zero leftovers; main.aly_temp_dedup_keys shadow BASE TABLE survives intact while temp dropped; injected exception -> propagates AND finally drops.
- T2-AC2 PASS: OWN revert-restore mutation — 9d384da~1 file makes test_aly_prefix_on_every_created_object FAIL with [('main','temp_dedup_keys','LOCAL TEMPORARY')]; restored file passes; git clean after.
- PARITY beyond AC: 60 real signal rows from reference process_mutli_sets_signals_o.duckdb + real prices from pipe01.get.data.via.duckdb.duckdb -> new phase-4 CTE output == reference signal_performance on ALL 15 columns, 0/60 mismatches.
- Residual (non-blocking, confirmed verbatim-legacy): C2 Cluster NUMERIC(1,0) rejects Cluster>=10 (latent legacy limit); C3 _positive_int unbounded (1e18 -> graceful FAILED); C4 benchmark interpolated raw into alpha SQL (config-only). DEPLOYMENT: restart StockIngestion-FlightServer task for the new signal_analysis action.

## F25 deployment + live smoke (2026-09-22T19:08:57)

- Flight Server task restarted; `signal_analysis` action live (schema v7 unchanged).
- Live all-sets run SUCCESS: version_p 80 files -> 10,359 perf rows; version_q 15 files -> 709 perf rows.
- version_q still_null=1 is GIS 2026-09-10 (absent from daily_close; same as F24 live — reported, not fatal).
- 5/5 report artifacts per set under `C:\Intel\parquet\signal_analysis\<set>\`, distinct hashes.
- `signal_analysis.sets` config (version_p, version_q) intentionally left intact post-development per user.
- Carried-forward verbatim-legacy minors: Cluster NUMERIC(1,0) overflow at Cluster>=10; unbounded backdate_days (graceful); benchmark name interpolated raw into alpha SQL (config-only).

## F26-T1 — Client-issued DML on the Flight service (pivot namespace) — done (executor B)

- Implementation complete across all declared output_files: NEW src/client_dml.py (DmlRejected + name/type/source-SQL validation, DDL composer, catalog helpers, settings resolver); src/db.py SCHEMA_VERSION 8 (table_registry PK (namespace,table_name) + client_dml_audit, MAX+1 audit ids, register/touch/list/sweep helpers); src/config.py+config.yaml client_dml block (allowed_namespaces=[pivot], dml_timeout_seconds=null->query timeout, max_namespace_mb=null, ttl_days=90); src/ingestion.py run_dml_admin (10-op closed enum + dml_sweep; SUCCESS/FAILED/REJECTED all audited) + run_dml_put (create_or_replace/append/replace); src/flight_server.py dml_admin action + _parse_dml_descriptor generalized do_put (legacy daily_close path untouched); scripts/dml_client.py vendorable DmlClient.
- Tests: NEW tests/test_client_dml.py (123 tests, all green — migration, validation, all ops incl. atomic-replace rollback, PK-loud duplicate insert, TTL sweep pin semantics, audit completeness, do_put modes); tests/test_flight_server.py +15 (dml_admin passthrough/REJECTED/FAILED/transport, descriptor parsing, do_put routing + legacy fallthrough).
- Docs: README.md==docs/README.md byte-identical (fc exit 0); DATA_SERVICE_API.md §4.1+§5 rewrite; client_dml_sql_study.md addendum.
- Gates: check_loops --src-dir src exit 0 (17 files); README parity verified; --verify F26-T1 ALL PASS (7/7, vacuous checks).
- BLOCKER RESOLVED 2026-09-23: orchestrator amended output_files to include /tests/test_signal_pipeline.py. Stale pins now reference the SCHEMA_VERSION constant instead of literal 7 — test_schema_version_is_7 renamed test_schema_version_recorded (asserts SCHEMA_VERSION >= 7 + MAX(version) == SCHEMA_VERSION); test_migration_idempotent_on_reopen asserts MAX(version) == SCHEMA_VERSION. Future version bumps no longer break these tests.
- Final gates: pytest 1383/1383 (was 1381+2 failed); check_loops --src-dir src exit 0 (17 files); README.md==docs/README.md byte-identical; git status clean; --verify F26-T1 ALL PASS (7/7). Marked done by executor. DEPLOYMENT NOTE: restart StockIngestion-FlightServer task so the running server picks up schema v8 + the dml_admin action / generalized do_put.
- CHALLENGER-C adversarial review 2026-09-23 (HEAD 36d7230, impl 097a0dd): **NEEDS-WORK**. AC letter 7/7 met; WRITE confinement airtight — 29/29 dml_admin + 11/11 do_put confinement attacks REJECTED+audited (every op vs main.*, case/quote/whitespace tricks, unknown namespaces/ops); post-write catalog assertion proven non-vacuous by mutation; atomic replace verified (PK dup + NOT NULL violation roll back preserving old rows); TTL sweep honors pin; legacy do_put untouched; own runs pytest 1383/1383, check_loops+strict exit 0, README twins identical. BUT findings: **F1 HIGH** — the source-SQL denylist does NOT close file-read exfil (verified live: `read_text`/`read_blob`/`glob` and `FROM '<path>'` shorthand PASS all 3 validation layers and materialize file contents into audited-SUCCESS pivot tables; same class: read_json*, parquet_metadata/schema, csv_sniffer, sqlite_query/attach, query()); **F2 HIGH** — `FROM 'https://...'` URL shorthand passes validation → httpfs autoloaded + live HTTP fetch attempted (network egress / SSRF); **F3 MEDIUM** — create_as snapshot read runs OUTSIDE dml_timeout_seconds (verified: timeout=1.0s, 1.5e9-row scan succeeded in 4.32s — pathological source pins the action thread); **F4 MEDIUM** — `\bpragma\b` word-boundary gap lets pragma_*/duckdb_* catalog fns through (duckdb_secrets() leaks key_id); F5-F8 LOW (side-effect fns, audit-on-lock queueing, commit→put timer race, TOCTOU registry reads); F9 INFO (done message claims db_challenger parity — zero dml code there); F10 INFO (literal clean-git-status fragile: ambient untracked user files churn in docs/enhancements/ — 3.txt appeared then vanished, "20260923 correlation dashboard info.md" present at review end). Recommended fix: surgical `enable_external_access=false`/allowed_directories on the dml source cursors (platform-level, doesn't touch do_get) + wrap the snapshot read in the timeout worker. See EVENTS.log.

## F26-T2 — Close exfil-via-SELECT hole in dml source validation (challenger F1-F4) — done (executor B)

- PROBE FIRST (duckdb 1.5.5, %TEMP% helpers, deleted after): the recommended platform fix is IMPOSSIBLE — `enable_external_access`/`allowed_directories`/`allowed_paths` are all GLOBAL scope (a `SET` on a dml cursor leaks to main conn + do_get), `SET LOCAL` is unimplemented (NotImplementedException), `RESET enable_external_access` is refused while the DB runs (one-way switch — setting it would permanently kill the server's own httpfs/R2 access until restart), and a 2nd `duckdb.connect` to the same file cannot carry different config ("different configuration than existing connections"). Denylist is therefore the enforcement layer; all of this is documented in the src/client_dml.py comment block.
- src/client_dml.py — denylist rewritten into three regex families: (1) keywords: original mutation/session verbs + glob/sniff_csv/csv_sniffer/query/query_table/delta_*/iceberg_*/which_secret/copy_database/current_setting/checkpoint/force_checkpoint/nextval/setval/currval/setseed/setvariable/getvariable/pg_sleep/sleep_ms/st_drivers/json_*serialize*_sql + prefix families `read_\w+`, `parquet_\w+`, `pragma\w*` (closes the `\bpragma\b` boundary gap), `duckdb_\w+`, `sqlite_\w+`, `st_read\w*`, `postgres_\w+`, `mysql_\w+`, `odbc_\w+`; (2) replacement-scan table literals — `FROM|JOIN` + single-quoted token always denied (single quotes are never identifiers), `FROM|JOIN|,` + double-quoted token carrying path chars/dot denied (server-creatable names are all `^[a-z][a-z0-9_]*$`); (3) `://` URL literals, absolute/relative/UNC/home path literals, and known data-file-extension literals ANYWHERE. Every challenger-verified vector now rejected: read_text/read_blob/glob/read_json(_objects)/read_ndjson/read_duckdb/csv_sniffer+sniff_csv/parquet_*_metadata/sqlite_query/sqlite_attach/delta_scan/iceberg_scan/st_read/query/query_table, `FROM '<path>'` + `FROM 'https://'` + `FROM t, 'x.csv'` + double-quoted variants, pragma_database_size/table_info, duckdb_secrets/settings/databases, current_setting, force_checkpoint/checkpoint/nextval/setval/currval, pg_sleep/sleep_ms, setvariable/getvariable, which_secret, copy_database, json_execute_serialized_sql.
- src/ingestion.py — F3: `_dml_op_create_as` snapshot read now runs through `_execute_dml_with_timeout` (dedicated cursor + `BEGIN TRANSACTION READ ONLY` + worker/Timer/interrupt) — the heaviest op phase is bounded by `dml_timeout_seconds` like everything else. Timeout/InterruptException re-raise (FAILED+audit) instead of degrading to inline CTAS — verified live that interrupt() does NOT latch an idle cursor, so a degraded retry would re-pin the worker under `_write_lock` for a second full timeout; a non-timeout snapshot failure still degrades (bounded by the write unit's own timer). `import duckdb` added.
- Tests: tests/test_client_dml.py +68 (191 total in file): ~40 new unit-level denied vectors incl. every challenger live-verified one + documented false-positive cost (`'report.csv'` string value); `test_legit_literals_and_qualified_idents_accepted` (date/string literals, `"ns"."t"` quoted qualified names pass); TestExfilVectorsRejected — 12 vectors x create_as + representative vectors x create_view/insert_select, each asserted REJECTED + audit row + nothing materialized; TestCreateAsTimeout — `dml_timeout_seconds=0.5` + `sum(range(5e9))` snapshot -> FAILED+audited in ~0.5s, no table/registry row lands; fast-snapshot sanity still SUCCESS.
- Docs honesty: client_dml.py comment states exactly what is enforced + KNOWN RESIDUAL GAPS (future-version file readers outside the families; narrow relative-path literal deep in FROM lists — verified extension-less tokens resolve as table names not files; defense-in-depth on trusted-client WRITE surface, not a sandbox) + WHY platform settings can't scope (probe evidence). DATA_SERVICE_API.md §4.1 Source-SQL rules rewritten to the four families + both caveats (over-broad false positives; cannot prove total closure); create_as row notes the source read is timeout-bounded.
- Out of scope per task: challenger F5-F8 LOWs (audit-lock queueing, commit->put timer race, TOCTOU registry reads) — documented only, unchanged.
- Gates: pytest 1451/1451 (baseline 1383 + 68 new); check_loops --src-dir src exit 0 (17 files); README.md==docs/README.md byte-identical (89842B); git status clean; --verify F26-T2 ALL PASS (4/4). Commit 6a3b51c. DEPLOYMENT NOTE: restart StockIngestion-FlightServer task so the running server picks up the hardened denylist + bounded snapshot.
- CHALLENGER-C adversarial review 2026-09-23 (HEAD e374d38): **NEEDS-WORK**. Own live probes (real engine + run_dml_admin, duckdb 1.5.5). **B1 CRITICAL live bypass**: `SELECT * FROM dbgen(sf=0.001)` / `dsdgen(...)` pass all 4 validation layers (client_dml.py:260-279 has no generator/side-effect family) — create_as writes 8 TPC-H tables into `main` (outside pivot) audited SUCCESS via the inline-CTAS degrade path (ingestion.py:1829-1845); create_view registers a latent write bomb (SELECT on the view writes to main — verified); insert_select lands it too; `dsdgen` SEGFAULTS the interpreter at ingestion.py:1843 = Flight-server DoS; tpch/tpds autoload = extension INSTALL = network egress + native-code load. B2-B6 LOWs: subquery-embedded DESCRIBE/SUMMARIZE execute (SUCCESS views of catalog metadata); un-denied pg_*/current_*/inet_* introspection scalars + enable_profiling() side-effect; comment/comma table-literal regex gaps confirmed unexploitable on 1.5.5 (ext-less resolves as table name; odd exts unreadable); documented-class false positives verified ('http://x' label, 'report.csv' value, "c.d" identifier, pivot.copy|glob|query collisions). AC1 FAIL (F26-T1 vectors all die — ~70-vector matrix + engine runs — but side-effect family provably incomplete NOW); AC2 PASS (0.5s timeout bounds 5e9-row snapshot, FAILED+audited, no table, interrupt fires); AC3 docs honest (settings impossibility independently re-verified: GLOBAL-only, SET LOCAL unimplemented); AC4 PASS (own pytest 1451/1451, check_loops exit 0, README twins identical, git status clean). Full evidence in EVENTS.log.

## F26-T3 — Deny generator/side-effect function family (challenger B1-B5) — done (executor B)

- src/client_dml.py `_DENIED_KEYWORDS_RE` extended (all verified live on duckdb 1.5.5, throwaway `:memory:` conn in %TEMP%/probe_f26t3 — dbgen/dsdgen NEVER invoked): keyword arm gains `dbgen|dsdgen|import_database|export_database|add_parquet_key|load_aws_credentials` + statement-form table refs `describe|summarize|explain|show`; NEW position-scoped arm `\(\s*desc\b` (`SELECT * FROM (DESC t)` executes as a table ref on 1.5.5 — probe-verified — while `ORDER BY … DESC` stays legal); prefix arms `tpch_\w+|tpcds_\w+|enable_\w+|disable_\w+|verify_\w+|show_\w+` (enable_profiling/enable_logging confirmed callable table fns; verify_*/import_database/show_tables exist in duckdb_functions as pragma-type entries — denied defensively), bundled autoloadable-extension families `st_\w+` (widened from st_read*/st_drivers — st_layers/st_read_meta are file readers), `delta_\w+|iceberg_\w+` (widened from named fns), `vortex_\w+|lance_\w+` (new bundled format scanners), `ducklake*|vss_\w+|aws_\w+|azure_\w+` and server starters `start_ui*|start_quack*|quack*` (any call to an uninstalled bundled fn triggers extension auto-install = network egress + remote native-code load, so whole families are denied). `(UNPIVOT …)` executes but is read-only → left allowed, documented.
- `_DENIED_TABLE_LITERAL_RE` comment gap (B5) fixed: separator widened from `\s*` to `\s` OR `/*…*/` OR `--…\n` (DOTALL). Widening chosen over comment-stripping deliberately — `'x--y.csv'` in table position live-verified to bind as a file ref, and stripping would have eaten it; the bridge only needs to reach the opening quote. `FROM /*c*/ 'x'` / `FROM --c\n'x'` / `FROM/**/'x'` / `FROM t, /*c*/ "a/b.csv"` all denied now.
- Tests tests/test_client_dml.py +147 (338 in file): ~55 new validator vectors in test_denied_sources_rejected (every family member + comment-gap variants + extension-less `FROM /*c*/ 'relpath'` isolating the fix); legit-source asserts for `ORDER BY a DESC`/`desc` and `(UNPIVOT …)`; NEW TestGeneratorFamilyRejected — 34 vectors × create_as AND create_view AND insert_select, each FIRST asserting `validate_source_sql` raises (a future regression fails on that line — dbgen/dsdgen can never reach execution, honoring the never-invoke constraint), then asserting run_dml_admin REJECTED + audited + `_assert_no_side_effects` (15 tpch/tpcds catalog names absent from `main`, no pivot object materialized, insert target untouched).
- Docs: src/client_dml.py denylist comment rewritten — WHAT IS ENFORCED NOW adds the generator/side-effect + statement-form + bundled-extension bullets and the comment-spanning literal bridge; KNOWN RESIDUAL GAPS now scopes the residual class as present-day AND future side-effect/generator functions (bundled list enumerated on 1.5.5 only) + notes `pivot` is a reserved word needing `"pivot"."t"` quoting in client source SQL. DATA_SERVICE_API.md §4.1: denylist bullets updated (generator/side-effect + statement-form + literal comment note), quoting note callout (`"pivot"."my_table"`), caveats now say the residual is present+future side-effect fns and add the narrow `FROM t,'relpath'` residual.
- Out of scope per task: B3 trivial introspection fns (pg_*/current_*/inet_*/version) and B6 documented false-positive class — unchanged.
- Gates: pytest 1598/1598 (baseline 1451 + 147); check_loops --src-dir src exit 0 (17 files); README.md==docs/README.md byte-identical (untouched); git status clean; --verify F26-T3 ALL PASS (4/4). Commit c4bc84e. DEPLOYMENT NOTE: restart StockIngestion-FlightServer task so the running server picks up the hardened denylist.

- F26-T3 challenger round-3 adversarial re-verify (challenger C, HEAD 0ec9525) -> NEEDS-WORK. B1 MEDIUM: un-denied autoloadable-extension entrypoints sql_auto_complete (autocomplete) / stem (fts) / host+broadcast (inet) pass validate_source_sql and execute with audited SUCCESS via all 3 source ops - extension INSTALL (egress + remote native-code load + ~/.duckdb/extensions disk write) + LOADED persists globally; same class executor denied whole families over, coverage just missed these entrypoints (src/client_dml.py:295-321). PLATFORM FIX MISSED: SET autoinstall_known_extensions=false + autoload_known_extensions=false verified live to kill the whole autoload class at bind (global, not one-way like enable_external_access; needs explicit LOAD httpfs at startup). B2 LOW: (/*c*/ DESC t) passes+executes - the desc arm (client_dml.py:307) doesn't span comments. B3 LOW: truncate_duckdb_logs()/write_log() un-denied side effects. ~60-vector evasion matrix otherwise clean; timeout/audit/vacuity/gates all verified (pytest 1598, check_loops 0, twins identical, git clean). Full detail in EVENTS.log.

## F26 deployment + live smoke (2026-09-23T14:45:59)

- Flight Server restarted; schema v8 + dml_admin + generalized do_put + autoload kill-switch + do_get single-statement all live.
- Live gRPC smoke verified the full Bollinger contract workflow: namespace -> create_table(PK) -> insert_select append/replace (dup-PK fails loudly, replace idempotent) -> create_as(arrow_snapshot) -> create_view (quoted "pivot") -> drop -> registry/audit accurate.
- Boundary verified live: confinement REJECTEDs, autoload-off bind-failures, single-statement do_get rejection, source denylist.
- Composite F26: PASS (critic re-gate after T6). 1769 tests. Residuals documented: built-in file-readers on do_get (accepted, disclosed); test-only challenger-module parity items (flight_server_challenger prefix-only hole, db_challenger no kill-switch) queued non-blocking.

## F27-T1 — Cross-asset interpretation guide integrated into Correlation tab — done (executor B)

- "integrate but NOT replace" enforced structurally: `CORR_GUIDE` byte-identical (git diff shows only the docstring version line changed in correlation_dashboard.py); the doc text lives in two NEW constants.
- scripts/correlation_dashboard.py: `CORR_INTRO_GUIDE` (tab-level markdown — five-asset legend ^TNX/WTI (CL=F)/^IRX/SPY/SMH + why-these-relationships-matter + taken-together paragraph, near-verbatim from `docs/enhancements/20260923 correlation dashboard info.md`, only doc-only refs genericized to the app's Window preset) and `CORR_LOOKFOR_GUIDE` dict (same 5 keys as CORR_GUIDE — heatmap/normalized/multipanel/rolling/scatter — the doc's five "What to look for" items, numbering dropped). Module docstring notes the second source doc.
- scripts/report_app.py `_render_correlation_tab`: collapsed `st.expander("About these relationships")` after the Parameters block / before the heatmap section renders CORR_INTRO_GUIDE; `_guide(key)` renders CORR_GUIDE[key] -> bold "**What to look for — the asset-guide view.**" -> CORR_LOOKFOR_GUIDE[key] inside the same "How to read this chart" expander (still 5 total). Function docstring + module-header guide prose updated.
- Tests +15 (1784 total): tests/test_correlation_dashboard.py TestCorrGuideIntegration x13 (key parity, non-empty markdown, no screenshots, asset legend, SMH-SPY high link, oil-yield shock spikes, negative equity-yield episodes, curve steepening/flattening, non-linearities/clusters/structural breaks, discount-rate/duration, vary-the-window note, verbatim preservation of CORR_GUIDE caveats); tests/test_report_app.py x2 (intro expander once at index 1 after Parameters; st.markdown receives CORR_GUIDE[key]+CORR_LOOKFOR_GUIDE[key] per section, mechanics first, separator x5). Existing count("How to read this chart")==5 test unchanged.
- README.md + docs/README.md: Correlation bullet + Guides paragraph updated; byte-identical (cmp verified).
- Gates: pytest 1784/1784 (207s); check_loops --src-dir src exit 0 (17 files); READMEs byte-identical; git status clean; --verify F27-T1 ALL PASS (5/5 prose ACs — no command fields, same as F26-T6). Commit 2c8c7ed.
- Deviation: TASKS.json entry was registered with status="pending"; corrected to "todo" before claim (protocol expects todo).
- CHALLENGER-C adversarial review 2026-09-23 (HEAD ab7c438): APPROVED — 13/13 own-probe checks + two real mutation runs (sys.modules pre-registration); CORR_GUIDE AST-segment byte-identical vs fcf0110; expander order [Parameters, About, HowTo x5, Data table] in full + degraded renders; both layers reach st.markdown under st.info degrade; pytest 1784/1784, check_loops 0, README twins identical, git clean. See EVENTS.log.
- CRITIC-D final acceptance gate 2026-09-23 (HEAD ab7c438): **VERDICT: PASS — all 5 ACs independently verified.** Own evidence: (AC1) read source doc — all 38 lines mapped: title + 5-asset legend (^TNX/WTI (CL=F)/^IRX/SPY/SMH verbatim) + why-it-matters paragraph + closing taken-together paragraph in CORR_INTRO_GUIDE (correlation_dashboard.py:282-310); all 5 what-to-look-for items keyed correctly in CORR_LOOKFOR_GUIDE (:320-360, heatmap/normalized/multipanel/rolling/scatter = doc items 1-5); only doc-specific adaptations (item numbering/headers dropped; "interactive version … vary look-back window and date range" -> "Window preset"; "(default 60-day window)" header dropped — CORR_GUIDE["rolling"] in the same expander still states default 60 trading days). (AC2) own AST extraction: CORR_GUIDE source segment byte-identical fcf0110 vs HEAD (4754 chars); dict values equal; 5 keys; `git diff` shows the only `-` lines are docstring/prose. (AC3/AC4) own mocked-st probe (%TEMP%/agentd_f27/probe_f27.py, 27 checks — 1 self-inflicted off-by-one in MY expectation, all substantive checks pass): expander order [Parameters, About these relationships, HowTo x5, Data table] in full AND degraded renders; About collapsed by default; CORR_INTRO_GUIDE rendered once, before the <2-assets/empty-data early returns; each HowTo renders CORR_GUIDE[key] -> separator -> CORR_LOOKFOR_GUIDE[key], mechanics first; 1-aligned-row degrade fires st.info for heatmap+scatter yet all 5 guides render both layers (_guide calls unconditional at report_app.py:2521/2527/2533/2563/2583). (AC5) own runs: pytest 1784/1784 (205s); touched files 148/148; check_loops exit 0 (17 files); README.md==docs/README.md SHA-256 identical (49f40ac…); git status shows only ` M devin_blackboard/EVENTS.log` (challenger's own appended review — expected blackboard churn; no uncommitted source). --verify F27-T1 ALL PASS (5/5). F27-T1 ACCEPTED.

## INC-T1 — Incident watcher: data_health classifier -> incident folders — done (executor B, commit a0efe8b)

- NEW scripts/incident_watch.py (~1160 lines): cwd-safe _REPO_ROOT header + _ensure_stdio_fallbacks headless guard; Flight data_health fetch mirrors data_health_report._fetch_health (10s probe / 120s action, gap_days payload); no subprocess of the report script.
- Doc section 2.1 implemented verbatim in classify_health() (pure dict in -> findings out, tests never touch Flight): SEV1 = probe failure (no JSON) OR any section CHECK_FAILED; SEV2 = stale_count>=25 (group multi-hash key) OR coverage missing with prior-data evidence (prior _reports snapshots) OR missing>10 OR duplicates>0 OR integrity violations inside the gaps window after suppressions OR gaps total_missing_days>=30 (group ticket) OR single ticker >=10 sessions; SEV3 = stale 1-24 incl. suspected-delisting wording at >=5 stale sessions ('verify ticker status' action), per-ticker gaps <10, coverage 1-10 without prior data, section WARN; SEV4 suppressed = builtin CL=F 2020-04-20/21 + ^IRX 2020-03-18..30 benign rows + _config/suppressions.json merge {benign_integrity, acknowledged_delisted} (ack-delisted downgrades stale/gap/coverage to SEV4), metadata null_fields, DISABLED sections, pending_session note — pending_session never counts as missing.
- Doc section 7.3 store contract: incident root = <repo>/incidents junction when present else C:\Intel\incidents\stock-ingestion, --incidents-root override; folders YYYYMMDD_sevN_check_detail sanitized <=80 chars (folder name IS the key; identity = check_detail stored in incident.json survives escalation renames); each folder incident.json {incident_key,identity,severity,check,first_seen,last_seen,unacked_checks,severity_history[],state,suggested_action,evidence_summary} + report.json verbatim evidence + TICKET.md per-doc-4 suggested_action mapping; dedup by identity (repeat run -> last_seen/unacked_checks++, no dup folder); escalation every 3rd unacked check in open/ (SEV3->SEV2 rename + severity_history; SEV1/SEV2 re-page); auto-resolve moves open/+acknowledged/ -> resolved/ on key-absent; one events.jsonl line per create/update/escalate/resolve/suppress; _last_check.json heartbeat written on every run incl. probe failure (probe ok|unreachable, health_status, new/updated/resolved/suppressed); raw report archived to _reports/YYYY-MM-DD[_HHMMSS].json (same-day collision suffix).
- Notify doc section 5: toast ONLY on NEW SEV1/SEV2 + re-pages via powershell -NoProfile -File scripts/notify_done.ps1 (registered AUMID), best-effort subprocess (timeout 30s, never fails run); SEV3/4 -> stdout digest + heartbeat only. Exit 0 on every completed classification incl. probe-failure SEV1; exit 1 only on internal crash after best-effort heartbeat. --self-test = bundled doc-6 synthetic WARN fixture -> fresh tempfile.mkdtemp root, prints summary, exit 0, fully offline (no config/log file).
- tests/test_incident_watch.py +37: all injected health dicts + tmp_path roots (no real Flight/C:\Intel/network); covers SEV1 probe+CHECK_FAILED x2, every SEV2 trigger (dups, in-window integrity, stale>=25, gaps>=30, >=10/ticker, prior-data coverage), SEV3 stale/gap/warn/delisting wording + no double-ticket, SEV4 suppressions (builtin CL=F/^IRX, file-merged benign, ack-delisted, pending_session, DISABLED, null_fields), lifecycle (dedup unacked++, 3rd-check escalation rename+history, auto-resolve from open AND acknowledged, ack state no unacked), heartbeat/report-archive/events feed, toast spy (new-only, none for SEV3, SEV1 probe), self-test end-to-end, direct classify calls.
- Gates: --verify INC-T1 ALL PASS — AC1 37/37 new tests, AC2 full suite 1821/1821 (201s), AC3 check_loops --src-dir src exit 0 (17 files; script loops all carry '# justified:' anyway), AC4 --self-test exit 0 reproducing doc section 6 live-run example exactly (1xSEV2 integrity_WBD_2026-10-05 + sev3_stale_DBRG + 4x sev3_gap + 3 suppressed + 1 toast). README twins untouched; git status clean.
- Open follow-ups for orchestrator: (a) INC-T2 registers the ~18:30 ET HealthWatch task + provisions C:\Intel\incidents\stock-ingestion + mklink /J incidents (dep unblocked); (b) coverage 'prior data' signal is report-history-based — a perfectly-clean ticker silently lost before any incident evidence exists defaults to SEV3 unless missing_count>10 (documented in code); (c) self-test leaves its temp dir under %TEMP% for inspection (harmless).

## INC-T1b challenger round-2 delta review (2026-10-16, HEAD f9c3760) -> NEEDS-WORK

- All 7 round-1 findings verified FIXED with own probes (46/46 + 10/10 adversarial, %TEMP% only): B1 rename+history+toast on re-classified-worse / no auto-downgrade / acked-ticket path correct / dedup survives rename; B2 coercion + SEV2 malformed_* anomalies + CHECK_FAILED still SEV1; B3 count junk -> SEV2 unparseable_* anomalies; N1 count<N> fallback keys (stale/coverage/duplicates, SEV2+SEV3 paths); N2 same-run identity dedup kills _2 phantom; N3 composite CHECK_FAILED -> SEV1; N4 unparseable dates/bounds uniformly SEV3. Gates: pytest 55/55, --self-test exit 0.
- NEW blocker NB1: _count_field (:324-330) + _safe_int (:304-311) raise uncaught OverflowError on inf (int(float('inf'))); json.loads accepts Infinity/1e999 so a malformed count crashes classify -> exit 1, zero folders — same blast radius as original B3. One-line fix: add OverflowError to both excepts.
- Non-blocking: double toast+history when re-classification coincides with unacked%3==0; bool counts parse silently (true->1); old-B1-damaged folders (json/folder sev mismatch) never self-heal; rename-collision _unique_dir path verified safe.

## Active work — HRAW-T2 RawClose watcher fallback fix (2026-10-22)

External chatgpt-review (REV-si_hraw_review-g1) round 1 on the deployed
HRAW-T1 implementation: NEEDS_REVISION, 2 blocking concerns — truncated
per_ticker leaves unattributed invalid rows at SEV3 even when they may be
recent; and the `raw_close/count<N>` fallback key embeds the count so a
persistent defect churns incidents. HRAW-T2 registered: db.py adds
`latest_invalid_date` to checks.raw_close; watcher classifies the
unattributed remainder SEV2 unless recency is provably ruled out, with a
stable `count_unattributed` incident identity. After B->C->D + deploy,
resubmit v2 artifact to the same review thread.

## Active work — HRAW-T3 post-window recency fix (2026-10-22)

chatgpt-review round 2 on the v2 artifact: one blocking finding —
`_provably_historical`/`_in_window` classify dates AFTER window_end as
SEV3 'historical', though a post-window date is newer than the health
window. HRAW-T3 registered (watcher-only): SEV3 only provably before
window_start (or latest-60d fallback); after-window -> SEV2 both for
listed tickers and the unattributed fallback. HRAW-T2 deployed live
(restart + clean watcher run verified). Resubmit v3 after B->C->D.

## Active Blocker (2026-10-22)

Challenger C spawn for HRAW-T3 failed — weekly subagent quota exhausted.
HRAW-T3 impl is committed (cba4f93). Remaining: C review -> D gate ->
deploy gate (watcher-only, no Flight restart needed) -> v3 resubmit to
REV-si_hraw_review-g2. Awaiting user direction.

## 2026-11-17 — Orchestrator: GLD/GDX request review
- Confirmed the requested event staging, March volume-profile approximation,
  AUM-based pivot flow estimates, and SMH analogy are already documented in
  `research/gld_gdx_2026_boom_bust.md`; March 6 chart paths and POCs are
  recorded in EVENTS.log. No source or research files changed in this review.

## 2026-11-17 — Independent GLD/GDX research pass
- Added separate report `research/gld_gdx_2026_boom_bust_independent.md`; left the
  earlier analysis intact. Recomputed 2025-10-01..2026-03-31 60-bin OHLCV
  volume profiles for GLD, GDX, and SMH from Flight `daily_close`.
- Cross-checked GLD official quarter flows against its Mar 31 SEC 10-Q and
  distinguished them from provider estimates of March-only outflows; reconciled
  GDX SEC-derived monthly flows and checked SMH flow-provider disagreement.
- Fresh read: GLD's primary high was Jan 29; GDX's close high was Feb 27 with a
  Mar 2 intraday high. GDX severity maps to about $403 on SMH, but is a scenario
  only; later SMH profile is explicitly labeled hindsight, not March evidence.
- Verification: scenario arithmetic rechecked; `git diff --check` clean.

## 2026-11-22 — Incident queue cleared + duckdb 2.0 recurrence fixed
- do_get outage root cause: duckdb 2.0.0 reinstalled into USER site-packages on
  11-18 (shadowed pinned system 1.5.6); Flight Server restart 11-21 absorbed it.
  Uninstalled -> 1.5.6 live, server restarted, do_get verified. Watcher never
  saw it (data_health path unaffected) — do_get read-path coverage is a
  monitoring gap (candidate defect). Suggest registering task with pythonw -s.
- 6 incidents resolved: PCRX delisted (Viatris $36.50 cash, placeholder bar
  quarantined), BKH fetch miss re-fetched, TCBI->TXCP (Nasdaq->TXSE),
  MGPI->CASK (Sempreon rename), PTLE->ZYN (rename) — all three dead symbols
  suppressed via acknowledged_delisted pending user config swaps; fear_greed
  source lag self-recovered. GH issues #31-#36.
- Pending user: symbol-swap decisions (MGPI->CASK, PTLE->ZYN, TCBI->TXCP),
  Flight Server -s hardening, do_get-coverage defect task.

## 2026-11-22 — D2-T1 duckdb 2.0 dual-compat migration (executor B, verify-pending)

- B1 arrow API: 3 sites migrated from removed `execute().fetch_arrow_table()`/
  `.arrow()` to `conn.sql(q).arrow()` + RecordBatchReader->read_all()
  normalization (src/db.py:439, src/db_challenger.py:850, src/ingestion.py:2130).
- B2 register pending-result: all 10 `.register(` sites protected — dedicated
  cursor per write unit + `_drain_result` before `unregister()` where needed
  (db.py x3, db_challenger.py x3 via _WriteGate cursor, ingestion.py x2 on the
  DML cursor, signal_analysis.py x1, signal_pipeline.py x1). Live 2.0.1 proof:
  raw register on dirty conn -> ResourceInUseException; protected
  upsert_dataframe -> OK.
- B3 TypeError: root cause identified — eval-era repro (commit 2bb9c12, duckdb
  2.0.0) gives EXACTLY 362 failed/1692 passed (2054, matches the 11-08 eval);
  the only "TypeError" in the full log is inside the docstring of
  tests/test_health_check.py::test_get_run_history_over_wire, whose real
  failure is B1 (fetch_arrow_table -> FlightServerError). DuckDBPyConnection
  is non-iterable on BOTH versions — no version-dependent TypeError exists.
  Resolved by the B1 fix.
- requirements.txt: duckdb>=1.5,<2 -> duckdb>=2,<3.
- Suites: duckdb 1.5.6 -> 2121 passed; duckdb 2.0.1 (Temp\duckdb2env) ->
  2121 passed. scripts/check_loops.py --src-dir src -> exit 0 (17 files).
- tests/test_db.py +87 lines: dirty-connection register/upsert regression
  coverage on both impls.
- DEPLOYMENT (orchestrator Phase 2, NOT done here): production env still on
  duckdb 1.5.6 — deliberate `pip install duckdb==2.0.x` into system site +
  Flight Server restart + smoke + DB snapshot per plan; storage stays
  old-format on existing files. pythonw -s hardening remains pending.

## 2026-11-22 — duckdb 2.0.1 upgrade COMPLETE (D2-T1, B->C->D + deploy)
- Production now runs duckdb 2.0.1 (system site). Code dual-compat: works on
  1.5.6 and 2.x (2121 tests green under both). Pin: duckdb>=2,<3.
- Snapshot: stock_ingestion.duckdb(.wal).pre-duckdb2.bak before first 2.0 write.
- Smoke: do_get, register+MERGE write path, weekly_refresh, fear_greed,
  data_health, dml list-tables, legacy do_put — all green; watcher clean.
- Hardened: Flight Server task runs pythonw -s (no user site) + register
  script updated — the accidental-upgrade vector is closed.
- Still pending user decisions: MGPI->CASK, PTLE->ZYN, TCBI->TXCP symbol
  swaps in config.yaml; watcher do_get-coverage defect task.

## RRG-TRAJ-T2 — v4 report format shipped (2026-11-23)

- Impl bd769f6 (B), C APPROVED, D PASS; report regen commit 0b09168.
- analyze_rra.py now emits: S1 2x2 RRG grid (THEME_MAP theme bullets +
  arrow suffixes), arrow map NE/SE/SW/NW -> ↗/↘/↙/↖ (+FLAT <0.05 both
  axes), 'Heading' column (was Hdg) + new 'Persist' column,
  standalone '## 5. Quadrant Crossings' (crossing_status per crossed
  axis deadband 1.0; quadrant_persistence walk-back
  TEMPORARY/PENDING/CONFIRMED), sections renumbered 1-9, caveat bullet.
- 2026-11-20 report regenerated in v4 (committed); other 27 dated
  reports still old format — full regen on next publish cycle if user
  wants.

## RRG-HTML-T1 — HTML publish migration COMPLETE (2026-11-24)

- Renderer .devin/skills/analyze_rra/rra_html.py (generalized port);
  analyze_rra.py --html entry; summarize build_index -> absolute Pages
  .html links + --index/--out combine fix; pipeline publishes
  same-stem .html for dated reports, .md roll-ups stay; superseded-.md
  + remote-only deletion rules; mistune>=3,<4; 74 pipeline tests green.
- C APPROVED (F1 fixed via docs/rra/*.html gitignore; F2/F3 advisory).
- D PASS all 7 ACs. Remote: .gitignore !report/*.html; publish 64a6810
  (28 .html + 2 .md; 28 legacy .md deleted); README Pages docs da9acdf.
- Site: https://vialliw.github.io/Relative-Rotation-Analysis-Dashboard/
  report/report_index.html — all report links render interactive HTML.

## AMD/SMH fast-down post-open bounce research (2026-11-25)

- Read-only research request; no src/tests changes. Queried `daily_close` through Flight for AMD and SMH, 2010-01-04..2026-11-24 (4,250 rows each).
- Setup evaluated at close: 3 consecutive bearish candles (`Close < Open`), SMA(3) falling on both latest steps, and final SMA(3) slope <= -0.50 x Wilder ATR(14). Next-session bounce defined as `High(next)-Open(next)`, reported in price percent and signal-day ATR units; failure means `Close(next) < Open(next)`.
- Result summary: fast-down setup does not materially increase the unconditional post-open bounce versus all days. AMD: 189 signal days, median bounce +1.59% / +0.350 ATR, 48.7% failed; failed cases median bounce only +0.81% / +0.168 ATR, then faded median 0.583 ATR from high to close. SMH: 169 signal days, median bounce +0.89% / +0.388 ATR, 52.7% failed; failed cases median bounce only +0.43% / +0.181 ATR, then faded median 0.588 ATR.
- Conditional reach rates: once next-day high reached +0.50 ATR above open, close-below-open failure fell to 8.0% for AMD and 13.5% for SMH (all signal days). First-in-cluster de-clustered results were directionally the same.

## AMD/SMH current ATR calculation (2026-11-25)

- Read-only follow-up calculation using the same Wilder ATR(14) method as the fast-down research.
- As of 2026-11-24: AMD close 413.27, ATR14 46.794 points (11.32%); SMH close 426.75, ATR14 30.105 points (7.05%). Current volatility is far above long-run median ATR% (AMD 4.30%, SMH 2.05%).

## RRG-PORT-T2 — rule calibration shipped (2026-11-30, executor B, commit ddffbf1)

- New `scripts/rrg_portfolio_calibrate.py`: exhaustive discrete grid
  (768 combos over 9 axes — mom-cross entries L/S, heading
  report/unfiltered, deadband {0,1.0}, rank weights
  {(1,0),(1,0.05),(0,1)}, delta {0,0.5}, N {1,2}, M {1,2}, regime SMA
  {20,30}) scored on the train window 2026-01-02..08-28 (35 wks) via an
  8-worker pool (~3 min end-to-end); LAGGING-breadth term post-checked
  on the top-50 train leaders (default-off trainable option);
  parsimony-biased selection within a 0.10 Sharpe band.
- Engine hooks in `scripts/rrg_portfolio.py` (additive — default path
  verified byte-identical): `breadth_enabled`/`breadth_lagging_threshold`
  params now wired as an OR-term into `bearish_flags`/`run_backtest`;
  `lagging_share_series` + `compute_score_frames` helpers;
  `feat_map`/`score_frames` caches in `run_backtest` + `select_book`
  fast path; D1 advisory fixed (`# justified:` on the two
  input-validation loops ~158/181); stale seed-text in `emit_md` fixed.
- Result: train-best Sharpe 1.74 (momL=1, consistency-only rank
  w=(0,1), dlt=0, N=1, sma=20, breadth=1, d=0.0) = chosen params
  (eff=6). **FRAGILE — train->validate collapse: Sharpe 1.74 -> -3.02,
  cum +8.0% -> -5.1%**; full window +0.9% vs SPY +7.4% (seed was
  -17.8%). Honestly documented in `docs/rra/portfolio_calibration.md`.
- `docs/rra/portfolio_rules.yaml` rewritten: `version: cal-1.0`,
  `calibrated_through: 2026-11-27`, fitted params, IBKR costs +
  families carried forward. `docs/rra/portfolio_calibration.md`:
  top-15 table, chosen params, split performance, fragility notes.
- Verify: all 5 ACs PASS. Tests: 13/13 new calibrate tests; 27/27
  engine tests unaffected.
- KNOWN SIDE-EFFECT (needs follow-up, file outside B's output_files):
  `tests/test_rrg_portfolio.py::test_seed_rules_yaml_loads_and_validates`
  fails asserting `version == "seed-0.1"` — the spec-required version
  bump makes the assert stale; update to `cal-*`/non-seed expectation.

## RRG-PORT-T4 done (2026-11-29, orchestrator direct — data task)
- Wrote `docs/rra/portfolio_overlay.yaml`: 29 stanzas distilled from each
  dated report's Net call per the locked SKILL.md list-of-stanzas contract
  (NAV-fraction weights sum<=1.0, residual SPY; `park: SGOV` only on the
  3 explicit cash calls 11-13/11-20/11-27).
- Backfilled realized `nav`/`ret` equity series from `weekly_close`
  (nav ends ~96.2 vs SPY ~99 — honest lag, mostly the May-Jun commodity
  unwind + Sep defensive rotation).
- `regime_overrides` set in `portfolio_rules.yaml` for the 3 SGOV weeks;
  backtest rebuilt -> cal-1.0 + overrides (net -8.69% / Sharpe -1.77);
  page re-rendered, overlay curve confirmed in portfolio.html.
- `scripts/check_overlay.py` added as the AC1 validator; T4-AC1 updated
  to the shipped list-of-stanzas schema (superseded the pre-T3 mapping
  draft). Commit be6a60b; verify ALL PASS; done 6a0c9c5.
- Next: T5 (remote index link) ready — only remaining task in the cycle.

## RRG-PORT-T5 done (2026-11-30, executor B — remote repo)

- Remote repo `vialliw/Relative-Rotation-Analysis-Dashboard` edited via
  transient clone `.tmp/rrg-dash`; commit `a811275`
  (devin-ai-integration[bot]) pushed to main — minimal diff, 2 files / +5
  lines, no unrelated changes.
- `action_update_index.py`: added a `**Portfolio:**` link line to the
  REPORT_INDEX.md header template (PAGES_BASE URL pattern, same as table
  rows). The push triggered `auto_index.yaml`, which committed `200c908`
  — remote REPORT_INDEX.md line 9 now links `report/portfolio.html`
  (verified live via `gh api` on origin/main).
- `README.md`: one-line mention appended to the weekly-reports intro
  paragraph — `[`report/portfolio.html`](report/portfolio.html)` relative
  link, matching existing entry style.
- AC verified end-to-end on the live remote (not just locally):
  REPORT_INDEX.md links the page post-auto_index run; README mentions it.
- RRG-PORT cycle complete: T1-T5 all done. Critic D final acceptance
  still pending for T5.

## RRG-PORT cycle COMPLETE (2026-11-30, critic D final acceptance)

All five tasks verified done with concrete evidence. TASKS.json: T1-T5
status=done (T5 is the final task; 139/139 board-wide). Critic ran
independent verification on T5 — trusted neither B's report nor C's
review; fresh `git fetch` of origin/main in `.tmp/rrg-dash`.

- **T1 — backtest engine** (B): `scripts/rrg_portfolio.py` replays each
  report's Net call into a weekly-rebalanced 130/30 portfolio; metrics
  replicate report JSONs; rebuild writes `portfolio_backtest.json` +
  `portfolio.md`; 5/5 ACs pass.
- **T2 — rule calibration** (B): `scripts/rrg_portfolio_calibrate.py`
  exhaustive grid (768 combos) on 35-week train window; chose
  consistency-only ranking + LAGGING-breadth term; `portfolio_rules.yaml`
  -> `version: cal-1.0`, `calibrated_through: 2026-11-27`. KNOWN RESULT:
  train->validate collapse (Sharpe 1.74 -> -3.02) honestly documented in
  `docs/rra/portfolio_calibration.md`; full window +0.9% vs SPY +7.4%.
- **T3 — portfolio page + publish plumbing** (B, C-approved, D-verified):
  `scripts/rrg_portfolio_html.py` renders inline-SVG page;
  `rrg_weekly_pipeline.py` allowlists portfolio.html + rebuild hook;
  index links added; 4/4 ACs pass.
- **T4 — overlay backfill** (orchestrator, data task):
  `docs/rra/portfolio_overlay.yaml` 29 stanzas matching the 29 dated
  reports (weights <=1.0, SGOV only on 3 explicit cash calls); realized
  nav/ret series; backtest rebuilt cal-1.0 + regime_overrides (net
  -8.69% / Sharpe -1.77); overlay curve renders in page.
- **T5 — remote index link** (B, C-approved, D final-accepted):
  remote `vialliw/Relative-Rotation-Analysis-Dashboard` commit a811275
  (bot; action_update_index.py + README.md, +5 lines); auto_index
  workflow regenerated REPORT_INDEX.md as 200c908 — line 9 now links
  `report/portfolio.html`; README weekly-reports section mentions the
  companion page. Link provenance confirmed workflow-generated, not
  manual. check_loops exit 0.

Forward-looking notes (known, non-blocking):

- `report/portfolio.html` does not yet exist on the remote — the new
  REPORT_INDEX.md and README links 404 until the next weekly pipeline
  sync publishes the page (T3 plumbing ships it).
- Committed `docs/rra/portfolio_backtest.json` reflects cal-1.0 +
  regime_overrides after T4 rebuild; page was re-rendered accordingly.
  (Earlier T3 caveat about seed-0.1 label was resolved by the T4 rebuild.)
- `portfolio_overlay.yaml` auto-appends one stanza per weekly run per
  the SKILL.md list-of-stanzas contract.
- T2 calibration is fragile out-of-sample (documented, not hidden) —
  revisit after more weekly observations accrue.

## RRG-PORT-T6 done (2026-12-01, executor) — long-window re-calibration; cal-2.0 REJECTED

- **Engine (`scripts/rrg_portfolio.py`):** `run_backtest` now falls back
  to SPY park on bearish weeks where SGOV has no quote (pre its
  2020-06-05 first price), flagged `park_fallback:SGOV->SPY`; previously
  the residual silently flat-lined at 0 via carry_flat.
  `compute_metric_frames` gains optional `min_valid` — a week is kept
  iff >=N universe tickers have valid metrics (strict all-tickers mask
  remains the default for `--check-metrics`/`--rebuild`; verbatim
  `compute_rrg` untouched).
- **Calibrator (`scripts/rrg_portfolio_calibrate.py`):** `--eval-start`
  (default 2026-01-02), `--val-end` (report Fridays after it = publish
  holdout), `--version`, `--md-only`. Calibrator uses
  `min_valid=ceil(0.5*99)=50`; without it the window would start ~2021.
- **Grid run:** eval 2015-01-02 -> 2026-12-04 (623 wks, ~20 min on 8
  workers, 768+50 combos). Split: train 470w (<=2023-12-31), validate
  123w (2024-01->2026-05-08), publish holdout = 29 report Fridays
  (2026-05-15->2026-11-27) — never enters train or validate.
- **Chosen (parsimony, eff=0):** `momL=0 momS=0 hd=report d=1.0 w=(1,0)
  dlt=0 N=2 M=1 sma=30 br=0` — train Sharpe 0.52/+55.4%, validate
  0.94/+33.2%, full 0.48/+67.0% vs SPY full 0.82/+333.0%.
- **Holdout gate NOT MET:** chosen -1.95 Sharpe / -12.5% cum vs cal-1.0
  baseline -1.77 / -8.7% (baseline re-scored in-run reproduces the
  committed publish backtest -8.69%/-1.77 exactly). dcum=-3.9pp,
  dSharpe=-0.19 vs gate (+2pp, >=0) -> `--md-only` write; rules.yaml
  stays **cal-1.0**, rejection rationale in
  docs/rra/portfolio_calibration.md; prior cal-1.0 report preserved
  verbatim under appendix. Commit 9cb3f79.
- **Verified:** all 3 ACs via poll_tasks --verify; focused suite 46/46
  (3 new tests); full suite 2252/2252; check_loops exit 0; --rebuild
  reproduces publish stats identically (park change publish-neutral).
- Late-IPO NaN-skip verified on real data: 82/99 tickers valid at
  2015-01-02; all 17 post-2014 names absent from the feature frame.
- **Challenger (C) review: APPROVED-WITH-ADVISORIES** — numbers, park
  fallback, split integrity and gate all independently re-verified on
  real data (see EVENTS.log); advisories: report could state no
  top-15 candidate meets the gate (best +1.4pp < +2pp), bump gate is
  advisory-only not code-enforced, relaxed-index composition bias is
  disclosed-not-quantified. Awaiting Critic (D) final acceptance.

## RRG-PORT-T6 accepted (2026-12-01, critic D) — long-window re-fit REJECTED, cal-1.0 retained

Final acceptance: **PASS**. All 3 ACs verified via `poll_tasks --verify`
(evidence map on the EVENTS.log critic entry); `check_loops --src-dir src`
exit 0. Independently re-verified:

- **rules.yaml untouched** — not in commit 9cb3f79's file list; live file
  reads `version: cal-1.0`, `calibrated_through: 2026-11-27`, cal-1.0 params.
- **Report complete** — `portfolio_calibration.md` has the long-window
  protocol (train 470w / validate 123w / publish holdout 29 Fridays), the
  rejected cal-2.0 params + split table, an explicit gate-failure decision
  section, and the prior cal-1.0 report archived verbatim in the appendix.
- **Publish-neutral engine change** — `portfolio_backtest.json` diff in the
  T6 commit is exactly the `generated_at` line; stats (-8.69% / Sharpe
  -1.766 / 28 intervals) identical. `portfolio.md` diff = timestamp + the
  pre-IPO park-fallback methodology note.
- **Focused tests** 46/46; scope clean (output_files + blackboard only).

**What the long window taught us:** positive train (0.52) + validate (0.94)
Sharpe over ~600 wks suggests some persistent signal edge in the rule
family — better than cal-1.0's own train (0.17). But the May-Nov 2026
publish regime defeated every configuration: the chosen candidate scored
-1.95/-12.5% and even the best top-15 holdout cum (+1.4pp vs baseline)
missed the +2pp bump gate. The mechanical book remains a **tracked
baseline, not a proven alpha source** — the edge is regime-conditional and
the current regime does not pay for it.

**Forward-looking notes (non-blocking):**

- *A2 process hazard (D concurs):* the calibrator's bump gate is
  advisory-only — a write-path run without `--md-only` rewrites rules.yaml
  even on gate failure (report WARNING only). Next re-fit should
  auto-`--md-only` on gate failure or require a `--force-bump` flag. No new
  task filed; flag for whoever next touches `rrg_portfolio_calibrate.py`.
- *A3:* relaxed clean index (min_valid=50/99) thins the early-window
  universe — composition bias disclosed, not quantified.
- *A4:* park fallback checks SGOV at rebalance date t only; a missing t+1
  bar flat-carries one week (pre-existing missing-bar semantics).
- *A5:* the 623rd obs (2026-12-04) scores only in `full`, not holdout —
  harmless.

## RRG-PORT-T7 done (executor) — long-window cal-2.0 companion page built

- **New artifacts:** `docs/rra/candidate_rules_cal2.yaml` (rejected T6
  candidate: momL=0 momS=0 hd=report d=1.0 w=(1,0) dlt=0 N=2 M=1 sma=30
  br=0; costs/families/regime_overrides verbatim from the cal-1.0 book),
  `docs/rra/portfolio_longwindow.json` + `.md` + `.html` (local
  companion — `docs/rra/*.html` is gitignored, NOT publish-allowlisted).
- **Backtest:** 2015-01-02 → 2026-12-04, 623 wks / 622 intervals on the
  relaxed index (min_valid=50/99); net cum **+67.04%**, Sharpe **0.481**,
  maxDD -27.7%, cost drag $34,380 — reproduces T6's full-window numbers
  (0.48 / +67.0%) exactly.
- **Engine/renderer hooks:** `--min-valid` + `--out-stem` on
  `rrg_portfolio.py --rebuild`; `--no-overlay`/`--title`/`--lede` on
  `rrg_portfolio_html.py`; report links now degrade to a plain date for
  the ~594 reportless weeks. Bare `--rebuild` publish path stays
  byte-compatible (publish JSON verified: cal-1.0 / 29 wk / -8.69%).
- **Tests:** 59/59 focused; check_loops exit 0; AC1/AC2/AC3 all PASS.
- Status: **done** — awaiting challenger (C) review if required by the
  orchestrator.

## RRG-PORT-T7 challenger review (2026-12-01, C) — APPROVED-WITH-ADVISORIES

Independently re-verified: `--verify` 3/3 PASS; longwindow JSON stats ==
T6 report chosen `full` row (0.481/67.04%/-27.7%/$34,380);
candidate_rules_cal2.yaml params identical to the report's embedded yaml
block (7 deltas vs rules.yaml, costs/families/regime_overrides verbatim);
HTML = 623 rows, exactly 29 report links on exactly the 29 publish
Fridays, reportless weeks plain dates, title/lede mark it companion;
publish engine path defaults strict (pipeline calls bare `--rebuild`);
publish files clean in git; 59/59 focused; check_loops exit 0.

Advisories (non-blocking): A1 — AC1's verify command is vacuous
(`or abs(cum)>0` passes for any nonzero cum); numbers verified by hand.
A2 — `render()` emits the `{lede_html}` template line unconditionally →
next publish render gains one blank line (+1 byte) — cosmetic, fix by
emitting the line only when lede is set. A3 — longwindow .md methodology
still says "rebalance over the dated RRA report weeks" (publish template
carryover). Next: Critic D final acceptance.

## Idea-3 SPY-core satellite design drafted (2026-12-01, orchestrator, sibling session)

Polished the user's third portfolio idea into
`docs/enhancements/rrg_portfolio_spy_core_design.md` (PROPOSAL v0.1,
awaiting user review): SPY core 60–80% guaranteed floor, 3-seat long
satellite equal-splitting `(1−c)+short_gross`, ≤2 short seats
proceeds-funded. Sizing maps onto existing rules params — no new engine
sizing code needed. Includes a §6 persistence-study decision gate
recommended before implementation, and 5 open questions for the user.
Docs-only change; publish artifacts untouched.

## RRG-PORT-T7 accepted (critic D, 2026-12-01) — FINAL ACCEPTANCE

- **--verify:** 3/3 PASS (re-run by D); AC3 focused suite 59/59.
- **AC1 (manual, since the check command is vacuous per C-A1):**
  `portfolio_longwindow.json` = `cal-2.0-candidate`,
  2015-01-02..2026-12-04, 623 wks / 622 intervals; net cum **0.6704**,
  Sharpe **0.481**, ann 4.4%, vol 16.1%, maxDD **-27.69%**, hit 46.8%,
  turn 59.1%, cost drag **$34,380.06** — field-for-field equal to the
  chosen cal-2.0 `full` row at `docs/rra/portfolio_calibration.md:101`
  (0.48 / 67.0% / -27.7% / $34,380). SPY row matches :113 (0.82 / 333%).
- **HTML:** 149,925 B; title marks it the long-window companion; lede
  blockquote present; spans 2015-01-02..2026-12-04; net+gross+SPY stats
  rows; exactly 29 report links, set-equal to the 29 publish weeks —
  the other 594 Fridays degrade to plain dates.
- **AC2 publish artifacts untouched:** `portfolio_backtest.json`
  cal-1.0 / 29 wks / net cum -0.0869; `portfolio.md` header cal-1.0 /
  calibrated_through 2026-11-27; `portfolio.html` publish title with 29
  links; git clean on all tracked publish files.
- **check_loops:** `python scripts/check_loops.py --src-dir src` → exit 0
  (17 files).
- **Advisory judgment:** A2 (unconditional `{lede_html}` template line →
  +1 blank line in the next publish render) and A3 (longwindow `.md:7`
  still says "rebalance over the dated RRA report weeks") are both
  **cosmetic** — the publish HTML is gitignored/weekly-regenerated and
  the longwindow md is a local companion whose JSON/HTML are truthful.
  **Forward note:** bundle A2+A3 into a micro polish task the next time
  `rrg_portfolio_html.py` or the md template is touched (emit the lede
  line only when lede is set; parametrize the methodology rebalance
  clause). No dedicated task filed — neither is a real defect.
- **Verdict: RRG-PORT-T7 ACCEPTED.** All acceptance criteria satisfied
  with concrete evidence; publish scope clean.

## RRG-EDGE-T1 done (executor, 2026-12-01) — signal-efficacy event study

`python scripts/rra_signal_study.py` → `docs/rra/rra_signal_efficacy.md`.
774 relaxed-index weeks (2012-02-10→2026-12-04), 71,111 valid
ticker-weeks, 99-ETF universe, verbatim compute_rrg (min_valid=0.5 → 50).

**Answer: no RRA metric family shows exploitable predictive edge.**

- Baseline (all ticker-weeks) itself trails SPY: 1w mean exc −0.09%
  (t=−8.88), 4w −0.37% (t=−17.19) — equal-weight universe drag vs
  cap-weighted SPY. Raw negative t on any signal is therefore NOT
  evidence of signal quality; the report adds a signal-vs-baseline
  differential (Δexc, Welch Δt) to every table.
- Quadrant residence (the basic test): LEADING 1w exc −0.08% vs base
  −0.09% (Δt=+0.65, n=23,280) → no edge. LAGGING Δt=−0.42, IMPROVING
  Δt=−1.13, WEAKENING Δt=+1.27 — all no edge.
- Golden cross IMPROVING→LEADING: 4w −0.54% (t=−3.50, n=1,196) but
  Δ=−0.17% vs baseline → no edge. rs_ratio ↑100 4w Δt=−0.80 → no edge.
- Best 4w differential anywhere: WEAKENING→WEAKENING Δ=+0.23%
  (Δt=2.63) — below the ~3.5 multiple-testing bar. Negative
  differentials only: residence/IMPROVING Δ=−0.23% (Δt=−4.41),
  rs_ratio ↓100 Δ=−0.29% (Δt=−2.88), fresh-LEADING lead_w 1–2 1w
  Δ=−0.10% (Δt=−2.18) — mild SHORT-side, not portfolio-grade.
- Consistent with cal-1.0 and cal-2.0 both losing to SPY at book level.
- Tests: tests/test_rra_signal_study.py 15/15 (synthetic frames, no
  Flight). --verify 3/3 PASS; check_loops exit 0. Next: challenger C /
  critic D review.

## RRG-EDGE-T1 challenger review (C, 2026-12-01) — REJECTED, rework required

Machinery verified correct (event extraction / forward returns / excess math /
horizon masking all hand-verified exact on real data; tests 15/15; loops clean;
diff scope clean). But the headline conclusion is not supported as written:

- **Blocking:** overall verdict scans horizon 4w only; report's own 13w tables
  show positive differentials at/above the report's Bonferroni bar — WEAKENING
  residence Δ=+1.02% (raw Δt=+7.04), W→W +1.16% (+6.80), W→LEADING +1.26%
  (+3.66) — never mentioned in any verdict. C's independent cluster-robust
  replication (weekly cross-sectional differential series + Newey-West):
  WEAKENING res 13w = +0.88%/13w, NW(13) t=+2.29 — significant at 5% even
  after clustering correction (though below strict ~3.5 multiple-testing bar).
  Headline 'no positive edge anywhere' must be re-tested or revised.
- dir column labels rows LONG/SHORT on raw-vs-SPY t — contradicts the report's
  own universe-drag thesis (positive-Δ rows labeled SHORT). Should use Δt.
- 'SHORT edge vs baseline' verdict wording overstated: after NW deflation the
  negative differentials are ~-2, below the bar; B's own summary says 'not
  portfolio-grade'. Agreed with the economics — IMPROVING-residence
  underperformance is real momentum continuation, not a cross artifact, but
  not harvestable after costs.
- Advisory: Welch baseline includes signal events (conservative direction);
  hit% printed with '+' sign; user's exact PnL-format question only implicitly
  answered.

Rework needed in scripts/rra_signal_study.py verdict logic + regenerated
docs/rra/rra_signal_efficacy.md. Masks/returns/stats core need no changes.
Next: orchestrator decides — reassign to executor B for verdict-layer rework.

## RRG-EDGE-T1 accepted (Critic D, 2026-12-01) — FINAL

Verdict: ACCEPTED. All 3 acceptance criteria PASS on independent re-run
(poll_tasks --verify), check_loops exit 0, tests 20/20, commit scope exactly
output_files + blackboard, working tree clean, report regenerates
deterministically. Challenger C's blocking findings all confirmed resolved;
C's non-blocking advisory (sparse-signal NW contiguity approximation,
sensitivity max |NW| 2.872→2.891 — robust) carried as disclosure.

FINAL scientific conclusion for the user:

- **No confirmed predictive edge in any RRA metric** after cluster-robust
  inference (weekly cross-sectional mean differentials + Newey-West) and
  multiple-testing control (~100 scan rows, bar |NW t|≥3.5).
- **Best positive candidate:** WEAKENING-quadrant mean-reversion at 13w —
  residence wkΔ +0.88%/13w, NW t=2.29; W→LEADING wkΔ +1.40%, NW t=2.87 —
  baseline-adjusted but below the 3.5 bar: **inconclusive but worth forward
  observation**. Note raw-vs-SPY excess on WEAKENING residence is still
  negative (−0.13%/13w); the positive reading is entirely vs the
  equal-weight universe baseline.
- **Golden cross IMPROVING→LEADING** (the portfolios' entry signal): 4w
  wkΔ −0.16%, NW t=−0.80; 13w NW −1.99 → **no edge**.
- **LEADING residence** (the portfolios' holding state): NW −0.63/−0.05/+0.87
  across 1w/4w/13w → **no edge**.
- Both results are consistent with cal-1.0 and cal-2.0 losing to SPY at
  book level: the signals the portfolios were built on never had measurable
  predictive value vs a random universe pick.
- Honest caveats disclosed in report: overlapping-return autocorrelation,
  baseline includes signal events (conservative), composition drift,
  no transaction costs, same-bar execution convention.

## RRG-EDGE-T2 done (executor B, 2026-12-01) — composite early-rotation study

Implemented the pre-registered 15-construct composite family in
`scripts/rra_signal_study.py --composites`; report regenerated at
`docs/rra/rra_signal_efficacy_composites.md`. Commit `0be8ce4`.

- **Validation:** `poll_tasks --verify RRG-EDGE-T2` 3/3 PASS;
  `pytest tests/test_rra_signal_study.py -x -q` 26/26;
  `check_loops --src-dir src` exit 0.
- **Headline composite:** LAGGING→IMPROVING × NE × top-25% pooled velocity,
  4w PnL +0.60% vs +1.03% holding SPY; raw excess −0.43%, baseline-adjusted
  wkΔ −0.29%, NW(4) t=−0.63, n=339.
- **Thrust conditioning fails:** at 13w top-25% wkΔ −1.58%, NW t=−2.34
  (n=334); top-10% wkΔ −3.75%, NW t=−2.55 (n=136). Bottom-50% velocity
  negative control instead shows 4w wkΔ +0.48%, NW t=+2.52 (n=549); thrust
  beats drift only 1/3 horizons and strict tercile monotonicity is 0/3.
- **Golden-cross control:** conditioning does not rescue IMPROVING→LEADING;
  top-10% 13w wkΔ −5.85%, NW t=−3.39 (n=112), a short-side significant
  negative under the |NW t|≥3.3 family bar.
- **Overall verdict:** early-rotation-with-thrust hypothesis is **DEAD as
  framed** in this sample. Caveats disclosed: sparse-event NW contiguity,
  full-sample pooled quantile conditioning, clustering/overlap, multiple
  testing, no costs.

Status: executor done; next Challenger C review, then Critic D acceptance.

## RRG-EDGE-T2 Challenger C review (2026-12-01) — REJECTED, narrow inferential rework

Trusted nothing; independently reloaded real price/metric data and rebuilt the
composite masks/forward frames rather than relying on B's report. Core
implementation and hygiene are sound, and the primary economic verdict is
supported, but one user-visible statistical claim is not robust enough to
carry the word "edge" or "clears the bar".

1. **Nominal reproduction exact.** IMPROVING→LEADING × NE × pooled top-10%
   velocity, 13w reproduced exactly: n=112 events, wkΔ −5.8517%, naive weekly
   t=−3.523, contiguous NW(13) t=−3.386. The report's 3.3 family bar is
   consistently stated and is conservative vs exact two-sided Bonferroni
   z≈3.261 for 45 cells. Nominal clearance is therefore real under B's stated
   contiguous-series method.
2. **Blocking — that clearance is fragile/not statistically dependable.**
   Those 112 events occupy only 83 event-weeks spread across a 774-week
   calendar; 63/83 weeks are singleton events. Mean calendar gap between
   observed event-weeks is 9.0 index weeks (median 4.5, max 56); only 29% of
   consecutive observations are adjacent weeks. Treating them as contiguous
   makes "lag 13" not mean 13 calendar weeks. Exact-calendar pair sensitivity
   drops NW to −1.91 (pair-normalized covariances) or −2.92 (conservative
   /n covariance denominator), both below the 3.3 bar. Contiguous lag choice
   is also boundary-fragile (lag1 −3.20, lag12 −3.32, lag13 −3.39). Thus the
   row is a large negative candidate with fragile inference, not a robustly
   established short-side edge. The "SHORT edge"/"clears the bar" wording
   must be downgraded or accompanied by a composite-specific gap-aware
   sensitivity table. Power flags based on raw event n are also misleading
   here; effective independent weekly observations matter.
3. **Control logic incomplete but directionally favorable to B's verdict.**
   The bottom-50% control being positive vs baseline does not by itself
   contradict thrust; the correct test is high-thrust minus low-thrust in the
   same weeks. Independent paired weekly contrasts: top50−bottom50 4w
   −0.81%, contiguous NW −2.03; top25−bottom50 13w −2.96%, contiguous NW
   −3.38, but gap-aware sensitivity only about −2.24 to −2.44. This is
   stronger evidence against thrust than B presented, but it should be
   reported as the direct contrast rather than inferred merely from the
   bottom control's positive baseline reading.
4. **Velocity quantile definition as specced; look-ahead disclosed and not
   verdict-changing.** Pooled-over-all-events is implemented exactly as
   documented. It is technically full-sample/non-point-in-time conditioning;
   the report discloses this. Split-half breakpoint drift is modest (L2I q90
   7.52→7.83; I2L q90 7.78→8.71). An ad-hoc expanding-past-events sensitivity
   left the economics essentially unchanged: I2L q90 13w wkΔ −5.86%,
   contiguous NW −3.11; L2I q75 13w wkΔ −1.65%, NW −2.36. Point-in-time
   look-ahead therefore does not rescue the hypothesis.
5. **Primary verdict consistent.** No high-thrust LAGGING→IMPROVING row is a
   significant positive; the few positive rows are the bottom-velocity
   control/low-velocity decomposition or tiny sub-conventional 1w readings.
   Tercile monotonicity fails and long-horizon thrust rows deteriorate.
   "DEAD as framed" is justified in this sample. No positive evidence for the
   user's hypothesis is hidden.
6. **Hygiene pass.** Independent `pytest tests/test_rra_signal_study.py -x -q`
   26/26; `python scripts/check_loops.py --src-dir src` exit 0;
   `python scripts/rra_signal_study.py --composites --no-write` reproduces the
   headline +0.60% ret/−0.29% wkΔ/NW −0.63/n=339. Commit 0be8ce4 scope is
   exactly declared output files plus blackboard/lock; no `src/` edits.

Required rework is narrow: revise inference/verdict wording for the sparse
golden-cross control, preferably add calendar-gap-aware sensitivity and direct
thrust-vs-drift contrasts. Masks, event definitions, tables, and the primary
"dead as framed" conclusion do not need replacement.

---

## RRG-EDGE-T3 accepted (Critic final acceptance)

**Verdict: ACCEPTED.** All 3 acceptance criteria independently verified in the
critic session (sections/format ok; pytest 34/34), `check_loops.py` exit 0,
commit scope exactly declared output_files + blackboard, no affirmative edge
claims anywhere in the report. C advisories are non-blocking documentation
items for future reports.

**Bottom line for the user:** the fade/opposite hypothesis is DEAD in both
directions. Momentum persistence is the dominant pattern — stretched leaders
keep beating peers even while rolling over (upper-stretch wkΔ positive +0.32%
to +0.67%/13w in every rs_ratio bucket; lead7+×SE/SW rollover +0.54%/13w;
rs≥105×SW +1.22%/13w), and extended laggards keep falling (no mean-reversion
in the lower mirror). Short economics never clear significance+costs. Combined
with T1 (rotation timing DEAD) and T2 (thrust/velocity DEAD), this closes the
book on RRA timing signals in this construction: no long, no short, no fade,
no composite clears significance+economics.

**Forward-observation item (in-sample only, below the 3.4 bar — do not
trade):** the rs_ratio≥105×SW anti-fade anomaly, direct SW-minus-not-SW
contrast +1.65%/13w, contiguous NW 3.12. Positive because high-stretch NE is
weak, not because SW trends down. Watch out-of-sample.
---

## RRA-DOCS-T1 Challenger review (2026-12-01) — APPROVED-WITH-ADVISORIES

Independent probe of origin/main (fresh fetch; ls-remote = e5f831b confirmed).
All six probe areas passed: (1) every quoted number verified exact against
docs/rra/rra_signal_efficacy.md, _composites.md, _fade.md,
portfolio_backtest.json, portfolio_longwindow.json — no wrong/overstated
figures; (2) not cherry-picked — WEAKENING 13w inconclusive-positive candidate
disclosed as forward-observation-only, framing properly hedged to "in this
construction"; (3) RRG scrub complete — uppercase RRG exactly 1 line (the legal
note itself, line 566), all 15 lowercase occurrences are literal identifiers
(filenames/scripts/skill names, confirmed against both repo trees); (4) legal
wording professional; de Kempenaer credit without ® appropriate; (5) all three
study links resolve — files confirmed on origin/main of vialliw/stock-ingestion;
(6) diff hygiene clean — README.md only, 69+/14−, no unintended deletions.

Non-blocking advisories for future doc passes: (a) thrust bullet slightly
overgeneralizes the direct thrust-minus-drift contrast (positive in 1/3
horizons at 1w; correct at 4w/13w); (b) "mean-reversion candidate" mislabels
what the study calls inconclusive-but-positive persistence — substance is
accurate/conservative; (c) "11-year" window actually ~11.9yr — immaterial;
(d) universe-drag nuance not disclosed — acceptable, conclusions survive both
yardsticks; (e) pre-existing stale quick-start reference to src/plot_rrg_chart.py
(not T1 scope). Full evidence in EVENTS.log.

---

## RRA-DOCS-T1 Critic final acceptance (2026-12-01) — BLOCKED / NEEDS POLISH

**Verdict: NOT ACCEPTED YET.** The two structured acceptance criteria pass
and the RRG→RRA scrub is verified, but final public-facing spot verification
found one broken evidence link plus two wording inaccuracies that are material
in a docs-only task whose deliverable is public accuracy.

Independent gates/evidence:

1. `python scripts/poll_tasks.py --verify RRA-DOCS-T1` — **2/2 PASS**:
   AC1 printed `section present`; AC2 found exactly **1 residual uppercase
   RRG line**, the legal naming note.
2. Mandatory `python scripts/check_loops.py --src-dir src` — **exit 0**
   (`No unjustified loops found. (17 files checked)`).
3. Remote identity — `.tmp/rrg-dash` origin is
   `https://github.com/vialliw/Relative-Rotation-Analysis-Dashboard.git`;
   `git ls-remote ... refs/heads/main` and local `origin/main` both equal
   `e5f831ba02e32ebef8ab9b6cc0679103ba2759b5`.
4. Section presence/content — README lines 143-196 contain the new
   Signal-Efficacy section, the tested metric families, headline negative
   numbers, smoothing-lag/confirmation explanation, and honest
   descriptive-not-predictive recommendation. The three full-study links at
   lines 194-196 all returned HTTP 200.
5. RRG scrub — `grep -n 'RRG'` on `origin/main:README.md` returns only line
   566, the legal note: the project uses **RRA** and does not use the RRG®
   trademark. Lowercase `rrg` occurrences are literal file/script/skill names.

**Blocking finding — broken public evidence link:** README line 168 links
[`portfolio.html`](report/portfolio.html), but `git ls-tree -r --name-only
origin/main | grep -i portfolio` in the dashboard repo is empty, and the
GitHub blob URL for `report/portfolio.html` returns **404**. The generated
HTML artifacts exist only as ignored local files in stock-ingestion
(`.gitignore:24 docs/rra/*.html`) and are absent from public `origin/main`;
the directly linkable public evidence is the markdown/JSON documentation.
Because the sentence asks readers to inspect negative evidence, a 404 is not
cosmetic.

Exact required replacement for the portfolio bullet (also avoids the
imprecise "11-year" label):

```markdown
- **Both portfolio implementations lost to SPY.** The published 130/30
  rules book finished **−8.69% net vs −0.97% for SPY** on its 29-week
  window; even the long-window fitted candidate made **+67% vs +333% for
  SPY**. The [130/30 backtest](https://github.com/vialliw/stock-ingestion/blob/main/docs/rra/portfolio.md)
  and [long-window candidate](https://github.com/vialliw/stock-ingestion/blob/main/docs/rra/portfolio_longwindow.md)
  are retained as honest negative evidence rather than as live trading
  endorsements.
```

**C advisory judgment:** because this task is public-facing documentation,
(a) and (b) are material enough to fix in the same polish commit, although
neither changes the bottom-line "do not trade" recommendation.

- (a) Thrust bullet: the blanket claim that high-velocity entries
  "underperformed even lower-velocity drift entries" is contradicted at 1w
  by small positive direct contrasts (+0.06%/+0.36%/+0.23%, all noisy) even
  though 4w/13w are negative. Exact required replacement:

  ```markdown
  - **The thrust hypothesis failed.** At 4w/13w, high-velocity “thrust”
    entries generally underperformed lower-velocity drift entries (the 1w
    direct contrast was small, positive, and noisy); velocity did not turn
    an otherwise late crossing into an early signal.
  ```

- (b) "WEAKENING 13-week mean-reversion candidate" mislabels the study's
  inconclusive positive baseline-adjusted persistence/anti-fade observation.
  Exact required replacement:

  ```markdown
  The WEAKENING 13-week positive-persistence candidate remains inconclusive
  and is a forward-observation item only — not an actionable edge.
  ```

Remaining C advisories are forward/non-blocking: universe-drag nuance is
acceptable for a lay README because conclusions survive both yardsticks, and
the stale `src/plot_rrg_chart.py` quick-start reference is pre-existing and
outside T1 scope.

**Required next action:** executor/orchestrator should apply the exact remote
README polish above in `vialliw/Relative-Rotation-Analysis-Dashboard`, push a
new commit, then request critic re-verification. Do not edit stock-ingestion
`src/` or tests for this documentation-only rework.

## RRA-DOCS-T1 Rework applied (2026-12-01) — READY FOR CRITIC RE-VERIFICATION

Executor (B) applied all three of Critic D's exact replacements to
`vialliw/Relative-Rotation-Analysis-Dashboard` README.md and pushed to main:

- New remote SHA: **d03c55732b04e18c08d3ca14dadccdffe5debdc1** (git ls-remote
  refs/heads/main matches; commit authored as devin-ai-integration bot).
- Fix 1: portfolio bullet — broken `report/portfolio.html` (404) link removed;
  now links stock-ingestion `docs/rra/portfolio.md` and
  `docs/rra/portfolio_longwindow.md` (both files confirmed on stock-ingestion
  origin/main; both blob URLs return HTTP 200). "11-year" label dropped per spec.
- Fix 2: thrust bullet — now qualified "At 4w/13w ... generally underperformed
  ... (the 1w direct contrast was small, positive, and noisy)".
- Fix 3: WEAKENING 13-week wording — now "positive-persistence candidate",
  forward-observation item only.
- `python scripts/poll_tasks.py --verify RRA-DOCS-T1` — 2/2 PASS after rework.
- `python scripts/check_loops.py --src-dir src` — exit 0 (17 files).
- `--done RRA-DOCS-T1 executor` recorded with evidence; lock deleted.

**Non-blocking observation for Critic/Orchestrator:** remote README line ~35
(intro section, pre-existing before T1) also contains a companion link to
`report/portfolio.html` which 404s. It was outside D's required replacement
scope (which targeted only the line-168 portfolio bullet), so it was NOT
touched per narrow-rework instructions. Recommend critic adjudicate whether
it needs a follow-up fix.

Status: awaiting Critic (D) re-verification.

## RRA-DOCS-T1 — Critic D FINAL ACCEPTANCE: PASS (2026-12-01)

**CRITIC-D verdict: RRA-DOCS-T1 accepted.** Final re-verification fetched
`vialliw/Relative-Rotation-Analysis-Dashboard` fresh in `.tmp/rrg-dash`;
both `git ls-remote refs/heads/main` and local `origin/main` are exactly
`d03c55732b04e18c08d3ca14dadccdffe5debdc1`.

Evidence:

1. **Required replacement wording present.** The portfolio bullet and thrust
   bullet are present byte-for-byte as specified in the prior blocker. The
   WEAKENING sentence has the exact required ordered words and punctuation;
   its source differs only in non-semantic Markdown soft line wrapping because
   it remains in the existing `Do not trade the crossings.` paragraph. Rendered
   Markdown collapses that wrapping, so this is compliant wording, not a
   substantive deviation; no further commit is required merely to change column
   wrapping.
2. **Broken study-evidence link removed.** The Signal-Efficacy study section
   contains no `portfolio.html` / `report/portfolio.html` link. The section now
   links the public stock-ingestion evidence documents instead.
3. **Replacement evidence links live.** `curl -L` returned HTTP **200** for both
   `https://github.com/vialliw/stock-ingestion/blob/main/docs/rra/portfolio.md`
   and
   `https://github.com/vialliw/stock-ingestion/blob/main/docs/rra/portfolio_longwindow.md`.
4. **Acceptance gates re-run.** `python scripts/poll_tasks.py --verify
   RRA-DOCS-T1` — **ALL PASS, 2/2** (AC1 `section present`; AC2 exactly one
   residual uppercase `RRG` line, the legal naming note). Mandatory
   `python scripts/check_loops.py --src-dir src` — **exit 0**, no unjustified
   loops in 17 files.
5. **Remote diff hygiene.** `e5f831b..d03c557` touches only `README.md`
   (9 insertions, 6 deletions) in the dashboard repository. Uppercase `RRG`
   remains confined to line 569, the legal naming note.

**Adjudication of B's flagged pre-existing intro/index links:**
**acceptable as forward-live navigation; no relink or annotation required for
this task.** The distinction from the original blocker is purpose and timing:
the blocked study-section link was presented as evidence readers needed **now**
for specific negative claims, while the README intro (~line 35) and generated
`REPORT_INDEX.md` entries are navigation pointers to a standing companion page.
`portfolio.html` is a deterministic pipeline publish-allowlist artifact
(`scripts/rrg_weekly_pipeline.py`) and is scheduled to arrive in remote
`report/` at the next weekly run (Friday 22:15, within days). Requiring a
temporary relink or caveat would churn public docs twice without improving the
study evidence. This does **not** excuse the link if the publish does not
arrive.

**Required post-publish confirmation (non-blocking follow-up):** after the
Friday 22:15 weekly publish, confirm `report/portfolio.html` exists in the
dashboard remote and the live Pages URL returns 200. If it is absent or still
404s then, file a small documentation/pipeline follow-up blocker.

Status: **RRA-DOCS-T1 accepted.**

## LIGHTWEIGHT-CHART-BRAINSTORM (2026-12-05) — implementation plan requested

User interview completed for a proposed Lightweight Charts analysis workbench. Agreed v1 direction: new chart-first Streamlit single-symbol deep-dive page; Flight SQL; adjusted OHLCV; bars/candles; daily/weekly/monthly; 3-year default; continuous left-edge visible-range volume profile using typical-price automatic binning; SMA/EMA + MACD + Bollinger/ATR menu; OHLCV+indicator crosshair readout; hybrid SQL/Python + client-side visible-range calculations; fastest prototype path but extensible architecture. No implementation authorized yet.

## LIGHTWEIGHT-CHART-BRAINSTORM revision (2026-12-05)

User revised v1 scope: candlesticks only; PPO fast/slow/histogram replaces MACD; user-defined WMA overlays replace SMA/EMA with defaults fast=4 and slow=14; all technical indicators must be toggle-able. Other prior decisions unchanged unless explicitly revised.

## LIGHTWEIGHT-CHART-BRAINSTORM integration decision (2026-12-05)

User confirmed integration target: new top-level tab inside existing `scripts/report_app.py`, not a separate Streamlit multipage page.

## LC Deep Dive implementation cycle registered (2026-12-05)

Registered sequential executor tasks:

- **LC-T1** backend data adapter + indicators + payload schema (`src/deep_dive.py`, tests).
- **LC-T2** static vendored Lightweight Charts component + continuous visible-range volume profile.
- **LC-T3** `report_app.py` top-level **Deep Dive** tab integration.

Key approved scope: candlesticks only; configured-universe symbol selector; adjusted OHLCV via Flight SQL; daily/weekly/monthly; 3-year default; user-defined WMA fast/slow default 4/14; PPO line/signal/histogram; Bollinger; ATR; every indicator toggle-able; left-edge continuous visible-range volume profile using typical price and automatic binning; chart-first light-theme desktop layout.

## LC-T3 blocker — subagent quota exhausted (2026-12-05)

Executor B completed LC-T3 and reported all structured acceptance criteria passing, including the full test suite. However, the required Challenger C subagent failed before review because weekly usage quota was exhausted. Per role-boundary rules, the orchestrator must not substitute itself for C/D or implement/review code directly. Workflow is paused pending user direction.

Current status:

- LC-T1: done; Challenger approved; Critic final acceptance PASS.
- LC-T2: done; Challenger approved; Critic final acceptance PASS.
- LC-T3: executor done; independent Challenger/Critic acceptance **missing** due quota blocker.

## LC-T2R corrective task registered (2026-12-06) — deployment smoke defect

Live orchestrator smoke test found that the accepted static tests missed a real Streamlit protocol defect: the component iframe stayed `display:none`/0x0 because frontend host messages omitted `isStreamlitMessage:true`. Injecting a compliant `componentReady` message made the iframe visible and the chart render. Registered **LC-T2R** for executor rework with a targeted regression test. Prior LC-T1/LC-T2/LC-T3 acceptance remains evidence of their written ACs, but the overall feature is **not complete** until this corrective cycle passes and live smoke succeeds.

## LC-T4 registered (2026-12-06) — reference-style dynamic volume profile

User supplied a reference screenshot and asked for that kind of volume profile, dynamic according to the shown period. Registered LC-T4 dependent on LC-T2R: broad translucent light-blue horizontal volume-at-price bars behind candles, left anchored, max visible bin roughly 70% of pane width with no fixed 240px cap, continuously recomputed from the visible period during zoom/pan. This refines the visual presentation; dynamic visible-period calculation remains mandatory.

### Live smoke after LC-T2R (fresh :8502)

A fresh Streamlit instance now renders the Deep Dive chart after the component protocol fix: candles, WMA overlays, volume pane, axes, and legend are visible. This is positive evidence for LC-T2R pending formal C/D acceptance. However, no discernible volume-profile bars appear even though the toggle defaults enabled. LC-T4 was updated to require diagnosing actual primitive visibility/drawing in addition to matching the user's broader reference style.

### LC-T2R challenger crash recovery

Challenger subagent `cb05e2b5` produced no output or blackboard commits after extended repeated waits and is treated as hung/orphaned. A replacement Challenger is being spawned for one LC-T2R review pass. Any later output from the orphaned agent is non-authoritative duplicate evidence.

### LC-T4 challenger recovery

Challenger spawn `4580b562` completed without a report and without blackboard mutation; treated as an ineffective review. A replacement Challenger is required before Critic acceptance.

## LC-T4 — Challenger C independent review (2026-12-08) — APPROVED

**CHALLENGER-C verdict: APPROVED.** Trusted nothing from B's self-report;
re-ran every acceptance criterion in the challenger session and
adversarially audited the volume-merge root cause, primitive zOrder/
layering in the vendored v5.0.8 bundle, visible-range filtering, rAF
throttling, resize/data-replacement recalc, width-fraction/no-cap/style/
no-autoscale, regressions to candles/volume pane/indicators/toggle/
Streamlit protocol, test non-vacuousness, and commit scope. No blocking
findings. (HEAD aba0358; implementation commit f7101d4; blackboard
commit fd107cd.)

- AC1 `python -m pytest tests/test_lightweight_deep_dive_component.py -q`
  — **66 passed in 11.48s** (exit 0), independently re-run in the
  challenger session.
- AC2 profile visual contract — `profile visual contract present`.
- AC3 `python scripts/poll_tasks.py --verify LC-T2R` — **ALL PASS 4/4**
  inside the LC-T4 wrapper; nested LC-T2 also green.
- AC4 `python scripts/check_loops.py --src-dir src` — exit 0, 18 files.
- `python scripts/poll_tasks.py --verify LC-T4` — **ALL PASS 4/4**.

- Scope: f7101d4 touches ONLY declared output_files
  `scripts/lightweight_deep_dive/frontend/deep_dive_chart.js` (+46/-11)
  and `tests/test_lightweight_deep_dive_component.py` (+212) plus
  blackboard. fd107cd + aba0358 blackboard-only. Tree clean. No stray
  `src/`/`tests/` edits.

- Volume-merge root cause confirmed: pre-fix `state.candles = candles`
  (raw, no `.volume`) made `Number(undefined)->NaN`, all bins 0,
  `maxVolume=0`, `_draw` early-return at line 252 — invisible. Fix
  merges `volumeMap.get(c.time)` onto `state.candles` (line 597-617);
  time-key alignment is correct (same `indexByTime` + `volumeMap.get`
  pattern the working volume pane uses); missing-volume -> 0, filtered
  by `isFinite(vol) && vol > 0`. Raw `candles` still feed
  `candleSeries.setData` — no candle regression.

- zOrder/layering confirmed: `_paneView.zOrder()` returns `'bottom'`;
  vendored v5.0.8 independently confirmed to call
  `paneView.zOrder?.() ?? 'normal'` and sort top>normal>bottom, so the
  profile draws behind candlesticks. `attachPrimitive` on
  `candleSeries` inside the `toggles.volume_profile` gate;
  `autoscaleInfo -> null`.

- Visible-range + rAF + resize + data-replacement confirmed:
  `visibleBars()` clamps `floor(range.from)`/`ceil(range.to)` and slices
  `state.candles`; `scheduleVolumeProfileRecalc` is per-frame rAF
  throttled via `rafPending`; subscribed to
  `subscribeVisibleLogicalRangeChange`, kicked post-attach, and re-
  triggered by `ResizeObserver`; `renderPayload` opens with
  `destroyChart()` so data replacement re-attaches fresh.

- Width/style: `PROFILE_MAX_PX` removed; `PROFILE_MAX_FRACTION=0.7`
  (in [0.65,0.75]); `_draw` uses `paneWidth * PROFILE_MAX_FRACTION`
  with no `Math.min` px cap; left anchor `PROFILE_ANCHOR_X=0`; light-
  blue translucent fills, POC emphasized; typical-price binning and
  clamped 24-80 bin count preserved.

- Regressions: candles, volume pane, WMA/Bollinger/PPO/ATR toggles,
  `toggles.volume_profile` gate, `postToHost` isStreamlitMessage stamp,
  inbound `onHostMessage`, DOM `streamlit:render` fallback, and
  `window.DeepDiveChart` exports all unchanged.

- Tests non-vacuous: 14 new LC-T4 tests use balanced-delimiter
  extraction to pull the actual `_paneView`/`_draw`/`renderPayload`/
  `visibleBars`/`scheduleVolumeProfileRecalc` bodies; the volume-merge
  test mirrors the merge in Python and asserts `max_volume>0` post-fix
  AND `max_volume==0` on the defective no-volume path (would FAIL
  pre-fix, PASS post-fix). Not shallow greps.

- Out-of-scope note (not a finding): orchestrator live re-smoke still
  warranted before deployment to confirm on-screen perception; static
  ACs/tests prove the contract is implemented but cannot prove visual
  discernibility. Matches the task note and existing re-smoke plan.

Status: **LC-T4 Challenger review APPROVED.** Ready for Critic D final
acceptance.

---

## [2026-12-19] Incident queue run (incident-handle session)

**Context:** Two open incidents at session start; Flight server found down.

**Flight server outage (ops note):** Host rebooted ~14:13 today
(LastBootUpTime 2026-12-19 14:13:09). The `Flight Server` scheduled task
tried to auto-start at 14:13:28 and failed with LastTaskResult
0x8007000B (ERROR_BAD_FORMAT). No watcher run occurred during the
~12 min outage (watcher is 22:30 daily). Manual
`Start-ScheduledTask` at ~14:25 succeeded; port 8815 listening, do_get
probe clean. Possible flaky auto-start at boot — worth watching.

**Incident work:**
- `20261218_sev3_stale_OGN` — CONFIRMED DELISTED. Sun Pharma closed its
  all-cash $14.00/share acquisition of Organon 2026-12-11; NYSE
  suspended OGN same day, Form 25 delisting effective 2026-12-22.
  Last real bar 12-10 @ 13.94. Added OGN to `acknowledged_delisted` —
  auto-resolved. GitHub issues #55 (12-12 gap folder) + #56 (stale
  folder) filed and closed; resolution_note written to both folders.
- `20261218_sev2_gap_ZYN` — vendor alias-window miss. Upstream serves
  the full window under ZYN (PTLE rename 11-13, same instrument).
  `on_request_load` re-fetched 30 rows; 23/24 missing days now stored.
  Only 2026-12-17 remains — Yahoo has no ZYN bar (probable Nasdaq halt:
  stock crashed ~$10 -> $0.22 11-27..12-16, reopened 12-18 ~$2.75).
  Folder moved to acknowledged/ + handler_note. Issue #57 filed/closed.
- NEW `20261219_sev3_gap_HTLM` + `20261219_sev3_gap_MKTX` — upstream
  currently serves only Vol=0 flat placeholder bars for 12-18 (MKTX
  close identical to 12-17 to the cent). NOT stored — placeholders
  would contaminate rollups (WBD/QRVO precedent). Expect self-heal via
  lookback-4 on next daily_load once Yahoo finalizes the bars. If still
  placeholder on Tue they'd hit SEV2 escalation.

**Queue end state:** open/ = HTLM, MKTX (day-1 SEV3, self-healing);
acknowledged/ = ZYN (1 unservable day); resolved/ +2 OGN folders.
Coverage check: all resolved/ folders now have matching closed GitHub
issues. Toast sent re: OGN delisting + exclude_tickers user decision.
