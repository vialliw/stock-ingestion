# RRA SPY-Core Satellite Portfolio — Design (Idea 3)

Status: PROPOSAL v0.1 — polished draft for user review. No code
written, no tasks registered. Author: Orchestrator (A), 2026-12-01.
Companion to `rrg_portfolio_design.md` v2.2 (the 130/30 book, T1–T7).
Idea-1/idea-2 context was not available in this session; this document
stands alone on the user's spec: **SPY core 60–80%, long satellite of
2–3 ETFs, short overlay of at most 2 ETFs.**

---

## 1. Why this structure (the motivating failure)

The 130/30 book optimizes for capturing rotation, but the evidence to
date says ETF relative performance does not persist long enough to pay
for the switching:

- **Publish window:** cal-1.0 net cum **−8.7%** vs SPY **−1.0%** over the
  29 report weeks (2026-05-15 → 2026-11-27).
- **Long window:** the re-fit cal-2.0 candidate earned Sharpe 0.48 over
  2015–2026 but returned **−12.5% on the 2026 holdout** — worse than the
  incumbent's −8.7%. The historical edge did not survive regime change.
- Rotation signals (RS cross of 100) mark *already-observed* relative
  strength; by the time a sector ETF crosses, much of the move has
  happened, and the exit cross often comes after the give-back. Ten
  long seats amplify that churn into cost drag ($34k on the long-window
  run — ≈3%/yr on $100k NAV).

Idea-3's answer: make underperformance structurally impossible to be
deep. **SPY holds a guaranteed 60–80% floor** so the book is anchored to
buy-and-hold; the RRA edge is expressed only through a small satellite
(≤3 longs) plus a capped short overlay (≤2). If rotation alpha is real,
the satellite harvests it with lower churn; if it is noise, the book
degrades gracefully to ~buy-and-hold plus a bounded drag — not to a
broadly wrong portfolio.

## 2. Construction

### Sleeves

| Sleeve | Size | Role |
|---|---|---|
| **SPY core** | `c` ∈ [0.60, 0.80] guaranteed floor | Buy-and-hold anchor; earns the equity risk premium regardless of signal quality |
| **Long satellite** | 3 seats, equal-split of the satellite budget | The only source of long alpha; small enough to be high-conviction-only |
| **Short overlay** | ≤2 seats × `s` each (default `s = 5–6%`) | Proceeds-funded hedge/alpha on the weakest names; capped so borrow cost and squeeze risk stay bounded |

### Book mechanics (proceeds-funded, same convention as the 130/30)

- **Satellite budget** `B = (1 − c) + short_gross`, split equally across
  the 3 seats: seat size = `B/3`. Shorts fund satellites, never margin —
  net exposure is always exactly 100%.
- **Unfilled satellite slices park in SPY** (SGOV under the bearish-regime
  flag is a trainable option — see §5). The core `c` itself never leaves
  SPY.
- **Resulting SPY weight** = `1 + short_gross − Σ filled seat sizes`,
  which by construction lands in `[c, 1 + short_gross]`:
  - all 3 seats filled → SPY = `c` exactly;
  - no satellite qualifiers, 2 shorts filled → SPY = `1 + 2s` (≈110%)
    short-funded SPY — "short the laggards, own more index". This is a
    deliberate overlay, disclosed on the page; a cap-and-spill-to-SGOV
    variant is offered in the open questions.
- **Gross exposure** ≤ `100% + 2s` (~110–112%) — far tamer than the
  130/30's 160%.

### Parameter mapping — mostly expressible in today's engine

The existing `portfolio_rules.yaml` sizing already implements
"seat = base + per_short·(#filled shorts)". Idea-3 maps directly:

| New concept | Existing param | Mapping |
|---|---|---|
| seats | `long_seats`, `short_seats` | `3`, `2` |
| core `c` | — | derived: `long_seat_base = (1−c)/3` |
| short size `s` | `short_seat_pct` | `s`; and `long_seat_per_short = s/3` |

So v1 needs **no new sizing code** — `c` is enforced by the parameter
identity, not by engine logic. The only engine additions worth making
are (a) an explicit `core_pct` field in the rules YAML for readability
(with a consistency check against `long_seat_base`), and (b) optional
`bearish_park: SPY|SGOV` scoping the SGOV switch to unfilled satellite
slices only.

## 3. Signals (reuse the rule book, tightened)

Same metrics, same event definitions — no new signal research:

- **Entries:** `rs_ratio` cross ≥100 (longs) / <100 (shorts); momentum
  cross stays a trainable alternative; heading-allow lists and
  cross-depth deadband `d` unchanged.
- **Exits:** thesis cross-back, SW-heading exit for longs, squeeze exit
  (↗ for `M` weeks) for shorts, rank-decay `N`-week rule.
- **Seat competition:** top-3 / bottom-2 instead of top-10 / bottom-5 —
  the bar to displace an incumbent is inherently higher. Family dedup
  and the no-family-on-both-sides rule carry over verbatim.
- **Anti-churn defaults worth biasing toward in calibration:** `d = 1.0`
  (the reports' own deadband), `N = 2`, `hysteresis δ > 0`. With only 3
  seats, each swap is ~1/3 of the satellite — churn control matters more
  here, not less.

## 4. What changes vs the 130/30 book

| | 130/30 (cal-1.0) | SPY-core satellite (Idea 3) |
|---|---|---|
| SPY weight | residual park, often small | **floor of 60–80%** |
| Long seats | 10 × ~10–13% | 3 × ~7–17% (equal-split budget) |
| Short seats | ≤5 × 6% | ≤2 × ~5% |
| Gross | up to 160% | up to ~112% |
| Alpha source | breadth of bets | conviction concentration |
| Failure mode | broadly wrong book | degrades to ≈ buy-and-hold |
| Expected turnover/cost | high (10 seats churn) | structurally lower |

## 5. Calibration sketch (if approved → implementation tasks)

- **Grid deltas** (parsimony cap ≤6 free params, same honesty controls
  as cal-1.0): `c` ∈ {0.60…0.80 step 0.05} · `s` ∈ {0.04, 0.05, 0.06} ·
  shorts {on, off} · `bearish_park` ∈ {SPY, SGOV} · existing entry/exit
  knobs subset (`d`, `N`, `δ`).
- **Objective:** net-of-cost Sharpe vs SPY; tiebreak turnover then maxDD.
- **Crux gate — must beat buy-and-hold, not the incumbent:** publish a
  candidate only if holdout net return **> SPY buy-and-hold** (not merely
  "better than cal-1.0"). The 130/30 bump gate compares to the old book;
  this idea's whole premise is judged against SPY itself.
- **Required attribution on the page:** satellite P&L contribution vs
  core, so "did the satellite earn its seats" is always visible; plus a
  turnover counter so the low-churn claim is checkable.

## 6. Recommended evidence pre-check (cheap, before any engine work)

One SQL/pandas study over `weekly_close` 2015–2026, before committing to
implementation:

- For each week, bucket the universe by RS-cross status / quadrant;
  measure forward 1/4/8-week relative returns vs SPY.
- **Decision gate:** if post-cross forward returns show no monotonic
  edge (LEADING persisting, LAGGING persisting down), the satellite has
  no raw material — the honest conclusion is 100% SPY, and this idea
  should be shelved rather than built.
- Side output: empirical half-life of a cross → informs the patience
  `N` and hysteresis defaults.

## 7. Open questions for the user

1. **Core — fixed or band rule?** v0.1 recommends fixed calibrated `c`
   (simplest). Alternative: `c = 0.80` normal / `0.60` when the bearish
   flag is on (core de-risks into satellite+shorts when the tape is
   hostile). Band rule adds one param and a cleaner story.
2. **Idle short proceeds** — keep the >100% SPY overlay (recommended;
   it's the only lever making shorts pay when no long qualifies) or cap
   SPY at 100% and spill to SGOV?
3. **Shorts at all?** `s` small and borrow is cheap on these liquid ETFs,
   but a long-only variant (c + 3 seats, no overlay) is one grid cell
   away. Keep shorts as designed, or default them off?
4. **Publish surface** — separate companion page
   (`portfolio_spycore.html`, like `portfolio_longwindow.html`) or a
   third book on `portfolio.html`? Recommendation: companion page first,
   promote only if the crux gate is met.
5. **Satellite seat sizing** — equal-split (recommended) vs
   score-weighted by rank score? Score-weighting concentrates the
   highest-conviction name; equal-split is the parsimonious default.

## 8. Relationship to existing artifacts (no conflicts)

- Rules YAML: new file `docs/rra/portfolio_rules_spycore.yaml`
  (version `core-0.1`); `portfolio_rules.yaml` untouched.
- Backtest artifacts: `--out-stem portfolio_spycore` →
  `portfolio_spycore.{json,md,html}` local companion, same as the
  long-window page; not publish-allowlisted until the crux gate is met.
- Engine: param-mapping only for sizing; optional `core_pct` +
  `bearish_park` additions are small and backward-compatible.
- The 130/30 book keeps publishing unchanged; this is an A/B companion,
  not a replacement, until evidence says otherwise.

## 9. Task decomposition (only on approval)

- **CS-T0 (evidence, recommended first):** the §6 persistence study —
  read-only analysis, decision gate output.
- **CS-T1:** rules YAML + engine `core_pct`/`bearish_park` additions +
  sizing identity check + tests.
- **CS-T2:** calibration grid run → candidate YAML + calibration doc.
- **CS-T3:** companion page render + attribution block + tests.
- B→C→D cycle per workflow; publish decision deferred to user review of
  CS-T2 results.
