# RRA Portfolio Tracker — Design

Status: PROPOSAL v2.2 — all open questions answered by user
2026-11-29 (see Decisions confirmed); design complete, awaiting
go-ahead to decompose into implementation tasks. No code written yet.
Author: Orchestrator (A). Drafted 2026-11-29; v2 incorporates the
130/30 long-short spec, seat limits, RS-100 entry rule, SPY default,
ETF-family dedup, Jan-2026 rule calibration, and IBKR cost model.
v2.1: SGOV allowed as the park instrument in bearish regimes.
v2.2: open questions Q1–Q6 resolved — see Decisions confirmed.

A weekly-rebalanced **130/30 long-short** portfolio page on the GitHub
Pages site, driven by the RRA reports / RRG metrics, backtested vs a
standing 100%-SPY benchmark over the existing 29 weekly reports
(2026-05-15 → 2026-11-27) plus a deeper Jan-2026+ training window, and
auto-updating inside the existing weekly pipeline.

---

## Goal

- One published page: `report/portfolio.html` — equity curve(s) vs SPY,
  net-of-cost stats, and the weekly position list.
- Portfolio = **130/30**: ≤10 long seats + ≤5 short seats selected by
  documented rules; entries triggered on RS crossing 100; unfilled long
  seats default to SPY — or SGOV in a flagged bearish regime.
- Rules are **calibrated on historical RRG data from Jan 2026** —
  explicitly acknowledged as likely overfit; re-evaluated on a cadence.
- Costs modeled on the **IBKR fee table** (commissions + regulatory +
  spread slippage + short borrow); headline curve is net-of-cost.
- A plain **100% SPY** line is always on the chart for comparison.

## Inputs already in place

| Input | Where | Role |
|---|---|---|
| `*_YYYY-MM-DD_analysis_prompt.json` | `docs/rra/` (29 files) | Per-ticker quadrant, `velocity_1w`, `vel_dir`, `heading`, `delta_*`, `consistency`, `lag_w`/`lead_w` for the report window |
| `*_YYYY-MM-DD_analysis_report.md` | `docs/rra/` | §8 tilt buckets + `**Net call:**` (overlay sleeve + human context) |
| `weekly_close` | DuckDB via Flight `grpc://127.0.0.1:8815`, `do_get {"sql": ...}` | Weekly OHLCV; `Close` = **adjusted** total-return. Verified: all 29 report dates present; SGOV since 2020; deep history back to 2016 for warm-up |
| `daily_close` | same | Optional next-session execution variant |
| `compute_rrg` | `scripts/rrg_dashboard.py:285-354` | The metric formulas the trainer replicates exactly: `rs = close/SPY_close`; `rs_ratio = 100 + rs.pct_change(14).rolling(3).mean()*100`; `rs_momentum = 100 + rs_ratio.pct_change(14).rolling(3).mean()*100`; velocity = weekly Δ(ratio, momentum) euclidean; heading = sign(Δratio, Δmom); quadrant = sign(ratio−100, mom−100). **period=14, benchmark=SPY** — so the full Jan-2026+ RRG series is reproducible from `weekly_close` alone, no prompt JSONs needed |
| `THEME_MAP` | `.devin/skills/analyze_rra/analyze_rra.py` | Existing 10-theme ticker grouping — basis for the ETF-family dedup rule |
| Pipeline + publish contract | `scripts/rrg_weekly_pipeline.py`, remote `report/` + `auto_index.yaml` | Rides unchanged (see Decision 3) |

---

## Decision 1 — Portfolio construction (the 130/30 rule book)

### Sleeves and chart lines

| Series | What it is |
|---|---|
| **RRA-130/30** (headline, net-of-cost) | The rule portfolio defined below |
| **SPY 100%** (always present) | Benchmark — also the default park for unfilled long seats outside bearish regimes |
| **Net-call overlay** (secondary, CONFIRMED keep) | The `portfolio_overlay.yaml` distilled-Net-call sleeve — "what the analyst actually said". Long-only (no shorts — Net calls never short); SGOV allowed per the cash override |
| ~~velocity-scaled variant~~ | Parked — adds a 4th line and a 2nd weighting scheme; revisit if the rule sleeve underwhelms |

### Book mechanics

- **Long book:** 10 seats. Each filled seat = `10% + 0.6%·(# filled short seats)` of NAV — i.e. long gross = 100% + short gross, so the book is **proceeds-funded, never a margin loan**. With all 5 short seats filled: long seat = 13.0%, long gross = 130%.
- **Short book:** 5 seats × 6.0% of NAV each. Unfilled short seats = 0 (never force a short — short gross floats 0–30%).
- **Unfilled long seats → park instrument:** **SPY normally, SGOV in a
  bearish regime** (regime flag below). Degenerate cases: no long
  qualifiers → 100% park (+ whatever shorts qualified); no qualifiers at
  all → 100% SPY or 100% SGOV by regime — the "default hold" rule falls
  out naturally.

### Bearish-regime flag (the SPY→SGOV switch)

Weekly boolean that decides the park instrument:

- **Mechanical (primary, CONFIRMED):** `bearish = SPY weekly close <
  SMA_w(SPY)` — classic trend filter, `w` default 30 weeks, trainable.
  The LAGGING-breadth term (`share ≥ θ`) is OFF by default — retained
  only as a trainable option in the calibration grid (the census
  publishes it; May–Jul ran 55–71% LAGGING).
- **Overlay override:** the week's Net call explicitly parks cash
  ("SGOV/cash", "capital preservation", "de-risk") → forces SGOV that
  week regardless of the mechanical flag. This is what the reports
  themselves did on 11-13 ("plus SGOV") and 11-20 ("the next stop is
  SGOV/cash").
- The flag selects the park instrument only — it does not change seat
  sizing, and SGOV never occupies a rule-selected seat. Shorts continue
  normally (bearish regimes are when they earn).
- Rebalance weekly at the report-date Friday close (see Decision 2).
- NAV convention: $100k starting NAV (clean share counts for the fee model); curves indexed to 100.

### Long-side rules

**Entry — requires an RS cross this week OR incumbent status:**

- **L-enter (cross):** `rs_ratio` crosses ≥100 this week (prior <100 →
  current ≥100). This is the user's "open upon RS crossed 100" — the
  IMPROVING→LEADING boundary event, which the report taxonomy already
  labels "possible rotation into leadership".
- **L-enter (alt, trainable):** `rs_momentum` crosses ≥100 while
  ratio ≥100 — earlier entry, weaker confirmation. Calibration decides
  whether it earns a seat.
- **L-confirm filter (trainable):** heading ∈ {↗, ↘} (reject ↙ —
  moving toward LAGGING, the reports' own bar); optional min
  cross-depth `ratio−100 ≥ d` (deadband, default 0 — the reports use
  1.0 for crossing_status).
- **L-stay:** incumbents keep seats while the thesis holds (below).

**Seat competition (>10 qualifiers):** rank score
`score = w_v·velocity_1w + w_c·consistency` (weights trainable;
v1 candidate = velocity only). **Incumbent hysteresis δ:** a challenger
must outscore an incumbent by δ points to take its seat — the anti-churn
rule; δ is trainable.

**Exit (any one fires):**

- **L-exit (thesis):** rs_ratio crosses <100.
- **L-exit (heading):** heading = ↙ (both deltas negative — the SW bar).
- **L-exit (rank decay):** falls out of top-`10+δ_band` for `N` consecutive
  weeks (N trainable, default 2 — survives one noisy week).

### Short-side rules (mirror, 5 seats)

**Entry:**

- **S-enter (ratio break):** rs_ratio crosses <100 from above —
  LEADING→IMPROVING "regime break", the reports' own bearish signal.
- **S-enter (momentum, trainable):** rs_momentum crosses <100 while
  ratio <100 — entering LAGGING outright.
- **S-confirm filter:** heading = ↙ (continuation confirmed); optional
  min depth below 100.

**Seat competition (>5 qualifiers):** rank by velocity desc, tiebreak
`lag_w` desc; same hysteresis δ.

**Exit:**

- **S-exit:** crossed axis recovers ≥100.
- **S-exit (squeeze):** heading = ↗ for `M` consecutive weeks (cover,
  don't fight squeezes — the reports repeatedly tag ↗-in-LAGGING as
  squeezes, i.e. *they rally*).
- **S-exit (rank decay):** out of bottom-5 for N weeks.

### ETF-family dedup (the XLE/VDE rule)

Two layers, using a curated **`FAMILY` map** (sub-grouping of THEME_MAP
— near-duplicate exposures only, e.g. `{XLE,VDE,IEO?}`, `{GLD,SLV?}` —
built at implementation time and listed on the page):

1. **One name per family per book** — among family-mate qualifiers keep
   the highest-ranked (prefer the more liquid/primary ticker on ties:
   XLE over VDE).
2. **No family on both sides** — if a family produces qualifiers on both
   books in the same week, the lower-ranked side yields; a family may
   never be long XLE *and* short VDE simultaneously.
3. Same-name long+short is trivially impossible (single position set).

### Cash

Residual is 0 by construction: unfilled long seats → the park
instrument (SPY, or **SGOV when the bearish-regime flag is on**);
unfilled short seats → nothing. SGOV appears only as the bearish-regime
park — it is a cash proxy, not a rule-selected position (its `Close` is
adjusted, so holding it accrues yield correctly).

---

## Decision 2 — Rule calibration + backtest

### Training window (the "since Jan 2026" set)

- Compute the weekly RRG series for the full universe from
  `weekly_close`, replicating `compute_rrg` verbatim (period=14, 3-week
  smoothing, vs SPY). Warm-up needs ~18 weeks pre-Jan → data pull from
  ~Sep 2025; **evaluation window = 2026-01-02 → latest (~48 weeks)**.
- Jan–Apr 2026 has no prompt JSONs — metrics are *computed*, not
  reported. That is fine (same formula, same data source); the 29 report
  weeks are a subset check: computed metrics must reproduce the JSON
  values to rounding — an AC for the trainer.

### Calibration protocol

- Discrete rule-space search over: entry set (ratio-only vs +momentum),
  confirm filters (heading set, deadband d), rank weights
  (w_v, w_c), hysteresis δ, patience N/M, bearish-regime params
  (window w, breadth term θ on/off).
- Objective: **net-of-cost Sharpe** vs SPY (weekly series), tiebroken by
  max-drawdown sanity and turnover. Small space → exhaustive grid, not
  ML.
- Honesty controls (explicitly requested overfit framing):
  - Prefer parsimonious rules: ≤ ~6 free params; prefer in-report
    conventions (deadband 1.0, the ↙-bar) over novel params.
  - Report train (Jan–Aug) vs validate (Sep–Nov) split so the fit's
    fragility is visible on the page.
  - Rules locked in `docs/rra/portfolio_rules.yaml` with a
    `calibrated_through` date + parameter table; **re-eval cadence:
    quarterly re-fit** (or when challenger flags 4-week degradation),
    versioned stanzas, page shows which version produced which weeks.
- Output artifacts: `portfolio_rules.yaml` (locked rules) +
  `portfolio_calibration.md` (grid results top-k, chosen params, split
  performance — internal doc).

### Backtest engine — `scripts/rrg_portfolio.py`

Same skeleton as v1: one `do_get` pull for the ticker set over the
window; interval returns via SQL weighted join preferred, pandas/numpy
blend acceptable (documented at impl time); no explicit loops without
`# justified:`.

- **Execution:** signal-Friday-close (same bar as the signal —
  lookahead-free, mildly optimistic vs real Monday execution;
  disclosed). `--exec next-session` via `daily_close` specced as a
  follow-up flag.
- **Curve:** NAV path per series; **headline = net of the cost model**.
- **Stats per series:** cumulative + annualized return, ann. vol,
  net Sharpe, max DD, hit-rate vs SPY, turnover/rebalance, avg seats
  filled, cost drag total, best/worst week. ~48 weekly obs → labeled
  illustrative.
- **Edge cases:** missing bar → carry flat + flag; position absent from
  `weekly_close` entirely → excluded + flagged; overlay date/report
  mismatch → loud flag.

### Cost model (IBKR) — `costs` block in `portfolio_rules.yaml`

Default = **IBKR Pro Fixed** (all-in, simplest to model honestly):

| Component | Rate (verify at impl; as-of Nov 2026) |
|---|---|
| Commission | $0.005/share, min $1.00/order, max 1% of trade value — bundled, covers exchange/clearing/regulatory |
| Spread slippage | parameterized half-spread, default **5 bps/side** (liquid-ETF estimate — disclosed) |
| Short borrow | parameterized annualized bps on short notional, default **50 bps** (general-collateral liquid ETFs; all 99 universe names are liquid — HTB risk disclosed) |
| Tiered alternative | $0.0035/sh min $0.35 + SEC $0.0000206×sell value + NSCC $0.00020/sh + FINRA/CAT pass-throughs — config-swappable, not modeled in v1 |

Short-sale proceeds earn no interest assumption; no margin loan by
construction (proceeds-funded book). Trade $ → shares → commissions
computed per rebalance; both gross and net curves stored in the JSON.

---

## Decision 3 — Publishing (unchanged from v1, adjusted)

**`report/portfolio.html`** — pre-rendered inside the existing
`report/` mirror-sync (rejected: Jekyll `.md` styling + same-stem
collision; separate top-level dir = new sync logic for no benefit).

- Internal source `docs/rra/portfolio.md` (methodology + stats digest) —
  marker-free, gives remote `portfolio.html` same-stem parity protection.
- Page: inline-SVG chart (130/30 net, overlay, SPY; gross toggle in
  stats table), stats table, per-week positions table (date → long
  seats, short seats, park fill % (SPY or SGOV), week return, link to
  report `.html`),
  rules-version footer, caveats/disclaimer.
- `plan_publish` allowlists `portfolio.html` as a deterministic
  artifact (like `report_index.md`); `portfolio.md` excluded from the
  marker gate.
- Link surface: one static line added to `report_index.md` output in
  `summarize_rra.py --index`; optional remote `action_update_index.py` /
  README link as a separate remote-repo sub-task.

## Decision 4 — Automation (unchanged shape)

- Compute in **Phase C `--publish`**, before the render step: the
  overlay stanza for the new week exists only post-enrichment (Phase
  B′), and prices are stable by then.
- **Degrade, don't fail:** Flight down or `rrg_portfolio.py` non-zero →
  warn + ship existing `portfolio.html`; missing/malformed
  `portfolio_rules.yaml` or overlay → drop that sleeve with a flag,
  render the rest.
- New enrichment contract step: append the week's overlay stanza (if the
  overlay sleeve is kept). Rules re-fit is a scheduled quarterly task,
  not part of the weekly path.
- Rides existing triggers; no new scheduling.

## Component / file map

| File | Status |
|---|---|
| `scripts/rrg_portfolio.py` — metrics replication, weights engine, backtest, cost model, JSON+md emit | new |
| `scripts/rrg_portfolio_calibrate.py` — rule-space grid search → `portfolio_rules.yaml` + `portfolio_calibration.md` | new |
| `scripts/rrg_portfolio_html.py` — page renderer (or `rra_html.py` portfolio mode — pick at impl) | new/extend |
| `scripts/rrg_weekly_pipeline.py` — `plan_publish` allowlist, Phase C hook, failure fallback | modify |
| `docs/rra/portfolio_rules.yaml` — locked rule set, cost table, calibration version | new |
| `docs/rra/portfolio_overlay.yaml` — Net-call stanzas (sleeve A, if kept) | new |
| `docs/rra/portfolio_backtest.json`, `portfolio.md`, `portfolio.html`, `portfolio_calibration.md` | generated |
| `tests/test_rrg_portfolio.py`, pipeline tests | new |
| SKILL.md contracts + enrich prompt (overlay step, if kept); `summarize_rra.py` index link | modify |
| Remote `action_update_index.py` / README | optional sub-task |

## Proposed task decomposition (on approval)

- **RRG-PORT-T1** — engine: metric replication (incl. AC: reproduces
  prompt-JSON values on the 29 report weeks), rules engine, cost model,
  backtest + tests.
- **RRG-PORT-T2** — calibration: grid search, `portfolio_rules.yaml`,
  `portfolio_calibration.md`, split results.
- **RRG-PORT-T3** — page + pipeline plumbing + link + tests.
- **RRG-PORT-T4** — overlay backfill + enrichment contract step (if
  sleeve A kept).
- **RRG-PORT-T5** (optional, remote repo): index/README link.
- C review → D acceptance per workflow; first live publish ships
  `report/portfolio.html`; quarterly rule re-fit task registered after.

## Decisions confirmed (user, 2026-11-29)

1. **Seat sizing — proceeds-funded.** Long gross = 100% + short gross;
   no margin loan. (Rejected: fixed 13%/6% + modeled margin loan.)
2. **Entry axis — RS-Ratio cross, momentum trainable.** Longs: ratio
   ≥100 cross; shorts: ratio <100 cross. Calibration may additionally
   test RS-Momentum cross entries and keep them only if net Sharpe
   improves.
3. **Bearish regime — SPY < 30w SMA + Net-call override.** Breadth term
   off by default (trainable option only).
4. **Net-call overlay — KEEP.** Third curve stays: long-only distilled
   stanzas in `portfolio_overlay.yaml` (29-week backfill + weekly
   enrichment stanza).
5. **Cost model — IBKR Pro Fixed.** $0.005/sh min $1 cap 1% + 5 bps
   slippage + 50 bps short borrow; tiered/lite variants parked.
6. **Calibration — full rule space.** Grid may tune entry types,
   filters, rank weights, hysteresis δ, patience N/M, regime window w —
   parsimony-biased, train/validate split reported.
