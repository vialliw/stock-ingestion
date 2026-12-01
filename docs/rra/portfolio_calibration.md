# RRA-PORT Rule Calibration — `portfolio_calibration.md`

Generated: 2026-12-01T09:09:30 · candidate `cal-2.0` — rules.yaml left at `cal-1.0` · calibrated_through `2026-12-04`

Internal doc. Engine: `scripts/rrg_portfolio.py` — the sweep reuses its exact metric/rules/cost/backtest machinery via the calibration hooks (no duplicated backtest code).

## Protocol

- Evaluation window: **2015-01-02 → 2026-12-04** (623 weekly obs, 622 intervals) — metrics computed from `weekly_close` only (prompt JSONs cover only the publish window; allowed by design §Decision 2).
- **Train** 2015-01-02 → 2023-12-29 (470 wks) · **validate** 2024-01-05 → 2026-05-08 (123 wks). Grid scored on train only; validate is a holdout.
- **Publish holdout:** 2026-05-15 → 2026-11-27 (29 report Fridays)
- Clean index: **≥50 of 99 tickers** with valid metrics (relaxed mask — late-IPO names carry NaN metrics and are skipped per date by `build_features`; without it SGOV's 2020-06 IPO would push the index start to ~2021).
- **Pre-SGOV park:** bearish weeks before SGOV's first quote (2020-06-05) park the residual in SPY — engine flag `park_fallback:SGOV->SPY` (else the residual would silently flat-line at 0 via carry-flat).
- Objective: **net-of-cost Sharpe** (weekly, IBKR Pro Fixed costs), tiebreak |maxDD| then turnover; excess-vs-SPY Sharpe reported alongside.
- Parsimony: within 0.10 Sharpe of the train best, prefer fewest effective params — report conventions (deadband 1.0, ↙-bar) and seed defaults count as zero-cost.
- Grid: **818 exhaustive combos** over the discrete rule space below; execution = signal-Friday-close. Breadth term post-checked on the top-50 train leaders (default-off trainable option).
- **Selection-bias disclosure (breadth post-check):** the br=1 variants are scored ONLY on the top-50 train leaders — conditioning on already-good params biases the chosen set toward breadth-on. A non-breadth combo with a slightly lower train Sharpe cannot compete even if it would have validated better; read every `br=1` row with that caveat.
- **Seed baseline:** the `seed-0.1` row is scored on a frozen copy of the T1 seed rules embedded in the calibrator — NOT on the current rules.yaml (which IS the fitted set once T2 has run).

## Grid axes

| dim | values |
|---|---|
| long momentum-cross entry | [False, True] |
| short momentum-cross entry | [False, True] |
| heading-confirm mode | ['report', 'unfiltered'] (report = L[NE,SE]/S[SW], unfiltered = all) |
| min cross depth (deadband d) | [0.0, 1.0] |
| rank weights (w_v, w_c) | [(1.0, 0.0), (1.0, 0.05), (0.0, 1.0)] |
| hysteresis δ | [0.0, 0.5] |
| rank-decay patience N | [1, 2] |
| squeeze patience M | [1, 2] |
| bearish SMA window w | [20, 30] |
| breadth term (LAGGING share ≥ 0.55, OR with SMA) | off-grid: post-check on top-50 train leaders only |

## Top-15 by objective (train)

| # | params | eff | train Sharpe | train cum | maxDD | turn | val Sharpe | val cum | full Sharpe | full cum | hold Sharpe | hold cum |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0) dlt=0.5 N=2 M=2 sma=30 br=0` | 3 | 0.57 | 65.4% | -24.5% | 59% | 0.95 | 33.6% | 0.53 | 80.9% | -1.61 | -11.2% |
| 2 | `momL=0 momS=1 hd=unfiltered d=1.0 w=(1,0.05) dlt=0 N=2 M=2 sma=30 br=0` | 4 | 0.57 | 60.3% | -24.2% | 67% | 1.03 | 37.5% | 0.56 | 83.6% | -1.80 | -11.4% |
| 3 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0) dlt=0.5 N=2 M=1 sma=30 br=0` | 2 | 0.57 | 64.3% | -24.5% | 58% | 0.96 | 34.4% | 0.52 | 79.0% | -1.77 | -11.9% |
| 4 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0.05) dlt=0.5 N=1 M=2 sma=30 br=0` | 5 | 0.56 | 61.6% | -26.5% | 59% | 1.08 | 33.9% | 0.59 | 95.0% | -1.13 | -7.3% |
| 5 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0.05) dlt=0 N=1 M=2 sma=30 br=0` | 4 | 0.56 | 60.5% | -26.5% | 59% | 1.09 | 34.1% | 0.59 | 94.0% | -1.13 | -7.3% |
| 6 | `momL=0 momS=1 hd=unfiltered d=1.0 w=(1,0.05) dlt=0 N=2 M=1 sma=30 br=0` | 3 | 0.55 | 56.8% | -24.2% | 67% | 1.02 | 36.5% | 0.54 | 77.3% | -1.88 | -11.7% |
| 7 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0.05) dlt=0 N=2 M=2 sma=30 br=0` | 3 | 0.55 | 59.4% | -24.8% | 59% | 0.99 | 35.1% | 0.54 | 80.2% | -1.96 | -11.5% |
| 8 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0.05) dlt=0.5 N=1 M=1 sma=30 br=0` | 4 | 0.55 | 60.6% | -26.5% | 59% | 1.08 | 33.8% | 0.59 | 93.6% | -1.13 | -7.3% |
| 9 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0) dlt=0 N=2 M=2 sma=30 br=0` | 2 | 0.55 | 61.4% | -24.5% | 59% | 0.95 | 33.9% | 0.52 | 76.9% | -1.61 | -11.2% |
| 10 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0.05) dlt=0 N=1 M=1 sma=30 br=0` | 3 | 0.55 | 59.5% | -26.5% | 59% | 1.08 | 34.0% | 0.58 | 92.6% | -1.13 | -7.3% |
| 11 | `momL=0 momS=0 hd=report d=1.0 w=(1,0.05) dlt=0.5 N=1 M=2 sma=30 br=0` | 4 | 0.55 | 61.1% | -27.2% | 57% | 1.07 | 33.5% | 0.58 | 93.0% | -1.21 | -7.8% |
| 12 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0) dlt=0 N=2 M=1 sma=30 br=0` | 1 | 0.55 | 60.3% | -24.5% | 59% | 0.96 | 34.3% | 0.51 | 74.7% | -1.76 | -11.9% |
| 13 | `momL=0 momS=1 hd=unfiltered d=1.0 w=(1,0.05) dlt=0.5 N=2 M=2 sma=30 br=0` | 5 | 0.55 | 56.0% | -24.1% | 66% | 1.03 | 36.6% | 0.54 | 78.2% | -1.79 | -11.3% |
| 14 | `momL=0 momS=0 hd=unfiltered d=1.0 w=(1,0.05) dlt=0.5 N=2 M=2 sma=30 br=0` | 4 | 0.55 | 58.3% | -24.8% | 59% | 1.00 | 34.7% | 0.53 | 78.1% | -1.94 | -11.4% |
| 15 | `momL=0 momS=0 hd=report d=1.0 w=(1,0.05) dlt=0.5 N=1 M=1 sma=30 br=0` | 3 | 0.55 | 60.5% | -27.2% | 57% | 1.07 | 33.4% | 0.58 | 92.1% | -1.21 | -7.8% |

## Chosen parameters — `cal-2.0`

`momL=0 momS=0 hd=report d=1.0 w=(1,0) dlt=0 N=2 M=1 sma=30 br=0` — effective-params cost 0 (parsimony pick within 0.10 of train-best Sharpe 0.57; 98 combos in band).

```yaml
params:
  long_seats: 10
  short_seats: 5
  long_seat_base: 0.1
  long_seat_per_short: 0.006
  short_seat_pct: 0.06
  bearish_sma_weeks: 30
  breadth_enabled: false
  breadth_lagging_threshold: 0.55
  entries:
    long_ratio_cross_ge100: true
    long_momentum_cross_ge100: false
    short_ratio_cross_lt100: true
    short_momentum_cross_lt100: false
    long_heading_allow:
    - NE
    - SE
    short_heading_allow:
    - SW
    min_cross_depth: 1.0
  exits:
    long_ratio_below100: true
    long_exit_heading: SW
    short_ratio_ge100: true
    short_squeeze_heading: NE
    squeeze_weeks_m: 1
    rank_decay_weeks_n: 2
    long_rank_band: 5
    short_rank_band: 2
  rank:
    w_velocity: 1.0
    w_consistency: 0.0
    hysteresis_delta: 0.0
```

## Split performance

| series | window | Sharpe | cum | ann | vol | maxDD | hit vs SPY | turnover | cost drag |
|---|---|---|---|---|---|---|---|---|---|
| chosen `cal-2.0` | train | 0.52 | 55.4% | 5.0% | 16.0% | -27.7% | 45% | 57% | $23,296 |
| chosen `cal-2.0` | validate | 0.94 | 33.2% | 13.0% | 16.7% | -12.3% | 54% | 59% | $5,857 |
| chosen `cal-2.0` | full | 0.48 | 67.0% | 4.4% | 16.1% | -27.7% | 47% | 59% | $34,380 |
| chosen `cal-2.0` | holdout | -1.95 | -12.5% | -22.0% | 10.9% | -17.4% | 39% | 87% | $1,659 |
| `cal-1.0` (current rules) | train | 0.17 | -25.1% | -3.1% | 15.5% | -39.1% | 42% | 131% | $34,580 |
| `cal-1.0` (current rules) | validate | 0.88 | 15.8% | 6.5% | 12.8% | -18.4% | 48% | 129% | $10,853 |
| `cal-1.0` (current rules) | full | 0.23 | -24.4% | -2.3% | 14.7% | -39.1% | 43% | 132% | $45,166 |
| `cal-1.0` (current rules) | holdout | -1.77 | -8.7% | -15.5% | 6.6% | -10.4% | 39% | 153% | $2,738 |
| seed-0.1 | train | 0.36 | 10.6% | 1.1% | 17.3% | -40.9% | 47% | 97% | $31,720 |
| seed-0.1 | validate | 0.67 | 16.5% | 6.7% | 16.9% | -16.7% | 48% | 94% | $8,505 |
| seed-0.1 | full | 0.26 | -6.9% | -0.6% | 17.2% | -40.9% | 47% | 97% | $42,822 |
| seed-0.1 | holdout | -3.09 | -21.9% | -36.8% | 13.2% | -25.2% | 32% | 109% | $1,998 |
| SPY 100% | train | 0.73 | 171.9% | 11.7% | 17.2% | -31.8% | 0% | — | — |
| SPY 100% | validate | 1.47 | 62.0% | 22.8% | 14.8% | -16.9% | 0% | — | — |
| SPY 100% | full | 0.82 | 333.0% | 13.0% | 16.7% | -31.8% | 0% | — | — |
| SPY 100% | holdout | -0.01 | -1.0% | -1.8% | 18.0% | -11.4% | 0% | — | — |

## Publish-window holdout & decision

Holdout = **2026-05-15 → 2026-11-27** (29 wks) — the dated report Fridays after `--val-end` (the published backtest window). It enters neither the train scoring nor the validate re-score; it is reported post-hoc only.

- chosen `cal-2.0`: Sharpe -1.95, net cum -12.5%, maxDD -17.4%.
- `cal-1.0` baseline: Sharpe -1.77, net cum -8.7%, maxDD -10.4%.
- Δ vs baseline: cum -3.9%, Sharpe -0.19 — bump gate Δcum ≥ 2% and ΔSharpe ≥ 0 → **NOT MET**.
- **Outcome:** **cal-1.0 retained** — rules.yaml left unchanged; this report records the rejected long-window candidate (gate not met).

## Fragility & overfit framing

- **Train→validate gap:** chosen set Sharpe 0.52 (train) → 0.94 (validate), a gap of -0.42 — expect live performance nearer the validate column than the train column.
- Top-15 cohort mean train→validate Sharpe decay: -0.47 — the grid's best regions are partly noise-mined.
- SPY benchmark (train): Sharpe 0.73, cum 171.9%, maxDD -31.8%.
- SPY benchmark (validate): Sharpe 1.47, cum 62.0%, maxDD -16.9%.
- Parsimony check: mean effective-params cost in top-15 = 3.3 vs field 4.6; chosen = 0.
- Axes swept: long_mom, short_mom, heading_mode, min_cross_depth, rank_weights, hysteresis_delta, rank_decay_weeks_n, squeeze_weeks_m, bearish_sma_weeks, breadth_enabled(post-check) — see top-15 table for which values recur among winners.

## Caveats

- ~623 weekly observations total (train 470, validate 123, holdout 29) — every number above is illustrative, not a forecast.
- Same-bar Friday-close execution (lookahead-free, mildly optimistic vs Monday execution — disclosed in the design).
- Breadth term uses OR semantics with the SMA flag (either signal parks in SGOV); threshold fixed at 0.55 when enabled.
- Short borrow 50 bps assumes general-collateral liquidity; HTB risk disclosed, not modeled.
- Re-fit cadence: quarterly (or on challenger-flagged 4-week degradation) per design; `version` bumps each re-fit.

---

## Appendix — prior calibration report (archived verbatim)

# RRA-PORT Rule Calibration — `portfolio_calibration.md`

Generated: 2026-11-30T00:31:24 · rules version `cal-1.0` · calibrated_through `2026-11-27`

Internal doc. Engine: `scripts/rrg_portfolio.py` — the sweep reuses its exact metric/rules/cost/backtest machinery via the calibration hooks (no duplicated backtest code).

## Protocol

- Evaluation window: **2026-01-02 → 2026-11-27** (48 weekly obs, 47 intervals) — metrics computed from `weekly_close` only (Jan–Apr has no prompt JSONs; allowed by design §Decision 2).
- **Train** 2026-01-02 → 2026-08-28 (35 wks) · **validate** 2026-09-04 → 2026-11-27 (13 wks). Grid scored on train only; validate is a holdout.
- Objective: **net-of-cost Sharpe** (weekly, IBKR Pro Fixed costs), tiebreak |maxDD| then turnover; excess-vs-SPY Sharpe reported alongside.
- Parsimony: within 0.10 Sharpe of the train best, prefer fewest effective params — report conventions (deadband 1.0, ↙-bar) and seed defaults count as zero-cost.
- Grid: **818 exhaustive combos** over the discrete rule space below; execution = signal-Friday-close. Breadth term post-checked on the top-50 train leaders (default-off trainable option).
- **Selection-bias disclosure (breadth post-check):** the br=1 variants are scored ONLY on the top-50 train leaders — conditioning on already-good params biases the chosen set toward breadth-on. A non-breadth combo with a slightly lower train Sharpe cannot compete even if it would have validated better; read every `br=1` row with that caveat.
- **Seed baseline:** the `seed-0.1` row is scored on a frozen copy of the T1 seed rules embedded in the calibrator — NOT on the current rules.yaml (which IS the fitted set once T2 has run).

## Grid axes

| dim | values |
|---|---|
| long momentum-cross entry | [False, True] |
| short momentum-cross entry | [False, True] |
| heading-confirm mode | ['report', 'unfiltered'] (report = L[NE,SE]/S[SW], unfiltered = all) |
| min cross depth (deadband d) | [0.0, 1.0] |
| rank weights (w_v, w_c) | [(1.0, 0.0), (1.0, 0.05), (0.0, 1.0)] |
| hysteresis δ | [0.0, 0.5] |
| rank-decay patience N | [1, 2] |
| squeeze patience M | [1, 2] |
| bearish SMA window w | [20, 30] |
| breadth term (LAGGING share ≥ 0.55, OR with SMA) | off-grid: post-check on top-50 train leaders only |

## Top-15 by objective (train)

| # | params | eff | train Sharpe | train cum | maxDD | turn | val Sharpe | val cum | full Sharpe | full cum |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `momL=1 momS=0 hd=report d=0.0 w=(0,1) dlt=0 N=1 M=1 sma=20 br=1` | 6 | 1.74 | 8.0% | -3.7% | 143% | -3.02 | -5.1% | 0.68 | 0.9% |
| 2 | `momL=1 momS=0 hd=report d=0.0 w=(0,1) dlt=0 N=1 M=2 sma=20 br=1` | 7 | 1.74 | 8.0% | -3.7% | 143% | -3.02 | -5.1% | 0.68 | 0.9% |
| 3 | `momL=1 momS=0 hd=report d=0.0 w=(0,1) dlt=0.5 N=1 M=1 sma=20 br=1` | 7 | 1.74 | 8.0% | -3.7% | 143% | -3.02 | -5.1% | 0.68 | 0.9% |
| 4 | `momL=1 momS=0 hd=report d=0.0 w=(0,1) dlt=0.5 N=1 M=2 sma=20 br=1` | 8 | 1.74 | 8.0% | -3.7% | 143% | -3.02 | -5.1% | 0.68 | 0.9% |
| 5 | `momL=1 momS=0 hd=unfiltered d=0.0 w=(0,1) dlt=0 N=1 M=1 sma=20 br=1` | 7 | 1.72 | 7.8% | -4.4% | 154% | -1.68 | -3.8% | 0.83 | 1.9% |
| 6 | `momL=1 momS=0 hd=unfiltered d=0.0 w=(0,1) dlt=0 N=1 M=2 sma=20 br=1` | 8 | 1.72 | 7.8% | -4.4% | 154% | -1.68 | -3.8% | 0.83 | 1.9% |
| 7 | `momL=1 momS=0 hd=unfiltered d=0.0 w=(0,1) dlt=0.5 N=1 M=1 sma=20 br=1` | 8 | 1.72 | 7.8% | -4.4% | 154% | -1.68 | -3.8% | 0.83 | 1.9% |
| 8 | `momL=1 momS=0 hd=unfiltered d=0.0 w=(0,1) dlt=0.5 N=1 M=2 sma=20 br=1` | 9 | 1.72 | 7.8% | -4.4% | 154% | -1.68 | -3.8% | 0.83 | 1.9% |
| 9 | `momL=0 momS=1 hd=report d=0.0 w=(0,1) dlt=0.5 N=2 M=1 sma=20 br=1` | 6 | 1.70 | 8.5% | -5.6% | 119% | -1.98 | -5.7% | 0.28 | -1.5% |
| 10 | `momL=0 momS=1 hd=report d=0.0 w=(0,1) dlt=0.5 N=2 M=2 sma=20 br=1` | 7 | 1.70 | 8.5% | -5.6% | 119% | -2.04 | -5.8% | 0.27 | -1.7% |
| 11 | `momL=1 momS=1 hd=report d=0.0 w=(0,1) dlt=0 N=2 M=1 sma=20 br=1` | 6 | 1.70 | 11.3% | -6.1% | 121% | -2.24 | -5.8% | 0.49 | 0.9% |
| 12 | `momL=1 momS=1 hd=report d=0.0 w=(0,1) dlt=0 N=2 M=2 sma=20 br=1` | 7 | 1.70 | 11.3% | -6.1% | 121% | -2.29 | -5.9% | 0.47 | 0.8% |
| 13 | `momL=1 momS=1 hd=unfiltered d=0.0 w=(0,1) dlt=0.5 N=2 M=2 sma=20 br=1` | 9 | 1.68 | 11.2% | -6.1% | 128% | -2.42 | -5.9% | 0.50 | 0.8% |
| 14 | `momL=1 momS=1 hd=unfiltered d=0.0 w=(0,1) dlt=0.5 N=2 M=1 sma=20 br=1` | 8 | 1.68 | 11.1% | -6.1% | 128% | -2.40 | -5.9% | 0.50 | 0.8% |
| 15 | `momL=1 momS=1 hd=report d=0.0 w=(0,1) dlt=0.5 N=2 M=1 sma=20 br=1` | 7 | 1.65 | 10.9% | -6.1% | 121% | -2.35 | -5.9% | 0.46 | 0.6% |

## Chosen parameters — `cal-1.0`

`momL=1 momS=0 hd=report d=0.0 w=(0,1) dlt=0 N=1 M=1 sma=20 br=1` — effective-params cost 6 (parsimony pick within 0.10 of train-best Sharpe 1.74; 16 combos in band).

```yaml
params:
  long_seats: 10
  short_seats: 5
  long_seat_base: 0.1
  long_seat_per_short: 0.006
  short_seat_pct: 0.06
  bearish_sma_weeks: 20
  breadth_enabled: true
  breadth_lagging_threshold: 0.55
  entries:
    long_ratio_cross_ge100: true
    long_momentum_cross_ge100: true
    short_ratio_cross_lt100: true
    short_momentum_cross_lt100: false
    long_heading_allow:
    - NE
    - SE
    short_heading_allow:
    - SW
    min_cross_depth: 0.0
  exits:
    long_ratio_below100: true
    long_exit_heading: SW
    short_ratio_ge100: true
    short_squeeze_heading: NE
    squeeze_weeks_m: 1
    rank_decay_weeks_n: 1
    long_rank_band: 5
    short_rank_band: 2
  rank:
    w_velocity: 0.0
    w_consistency: 1.0
    hysteresis_delta: 0.0
```

## Split performance

| series | window | Sharpe | cum | ann | vol | maxDD | hit vs SPY | turnover | cost drag |
|---|---|---|---|---|---|---|---|---|---|
| chosen | train | 1.74 | 8.0% | 12.5% | 9.7% | -3.7% | 53% | 143% | $3,355 |
| chosen | validate | -3.02 | -5.1% | -20.4% | 5.8% | -5.5% | 58% | 156% | $1,235 |
| chosen | full | 0.68 | 0.9% | 1.0% | 9.0% | -10.4% | 51% | 149% | $4,735 |
| seed-0.1 | train | -0.27 | -5.3% | -7.9% | 13.8% | -13.8% | 50% | 104% | $2,479 |
| seed-0.1 | validate | -3.08 | -9.9% | -36.5% | 13.3% | -9.9% | 50% | 101% | $887 |
| seed-0.1 | full | -1.24 | -17.8% | -19.5% | 13.8% | -25.2% | 45% | 104% | $3,333 |
| SPY 100% | train | 1.52 | 13.2% | 20.9% | 13.1% | -8.4% | 0% | — | — |
| SPY 100% | validate | -0.84 | -5.2% | -20.7% | 24.3% | -11.4% | 0% | — | — |
| SPY 100% | full | 0.56 | 7.4% | 8.3% | 16.4% | -11.4% | 0% | — | — |

## Fragility & overfit framing

- **Train→validate gap:** chosen set Sharpe 1.74 (train) → -3.02 (validate), a gap of +4.76 — expect live performance nearer the validate column than the train column.
- Top-15 cohort mean train→validate Sharpe decay: +4.01 — the grid's best regions are partly noise-mined, as expected at ~48 obs.
- SPY benchmark (train): Sharpe 1.52, cum 13.2%, maxDD -8.4%.
- SPY benchmark (validate): Sharpe -0.84, cum -5.2%, maxDD -11.4%.
- Parsimony check: mean effective-params cost in top-15 = 7.3 vs field 4.8; chosen = 6.
- Axes swept: long_mom, short_mom, heading_mode, min_cross_depth, rank_weights, hysteresis_delta, rank_decay_weeks_n, squeeze_weeks_m, bearish_sma_weeks, breadth_enabled(post-check) — see top-15 table for which values recur among winners.

## Caveats

- ~48 weekly observations total (train 35, validate 13) — a tiny sample; every number above is illustrative, not a forecast.
- Same-bar Friday-close execution (lookahead-free, mildly optimistic vs Monday execution — disclosed in the design).
- Breadth term uses OR semantics with the SMA flag (either signal parks in SGOV); threshold fixed at 0.55 when enabled.
- Short borrow 50 bps assumes general-collateral liquidity; HTB risk disclosed, not modeled.
- Re-fit cadence: quarterly (or on challenger-flagged 4-week degradation) per design; `version` bumps each re-fit.
