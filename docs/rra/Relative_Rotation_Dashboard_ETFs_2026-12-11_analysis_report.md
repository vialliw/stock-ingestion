# RRA Analysis Report — 2026-12-11

- **Data as-of:** 2026-12-11
- **Benchmark:** SPY | **Lookback:** 12 weeks | **Universe:** 99 tickers
- **Source:** `Relative_Rotation_Dashboard_ETFs_2026-12-11_analysis_prompt.json`
- **Query:** Analyze the RRA data to identify consistent leaders, high-velocity improvers, decaying momentum, and actionable portfolio tilts.
- **Quadrant rules:** lead: Strong RS and momentum - overweight; improving: Building momentum - tactical entry watch; weakening: Fading momentum - reduce exposure; lagging: Weak RS and momentum - avoid

## 1. Quadrant Census

**LEADING: 30** | **IMPROVING: 9** | **WEAKENING: 14** | **LAGGING: 46**

| RS-Momentum ↓ / RS-Ratio → | **< 100** | **≥ 100** |
|---|---|---|
| **≥ 100** | **IMPROVING (9)**<br>• Energy/commodity: `BCD`↙ `DBC`↙<br>• Metals/hard-asset: `SMOG`↘<br>• Clean energy: `ICLN`↗ `QCLN`↗ `TAN`↗<br>• EM/Intl: `EWZ`↙ `FXI`↙ `VNM`↙ | **LEADING (30)**<br>• Energy/commodity: `COMT`↙ `SOYB`↙ `UNG`↖ `USO`↙ `VDE`↙ `XLE`↙<br>• Healthcare: `IHI`↘ `VHT`↙ `XLV`↙<br>• Defensive/rate-sensitive: `HYG`↙ `ITB`↘ `JNK`↙ `SGOV`↙ `TLT`↙ `XLP`↙ `XLU`↖<br>• Value/dividend/consumer: `VOE`↙ `VTV`↙ `XLB`↘ `XLY`↗ `XRT`↙<br>• Financials/REITs: `IYR`↗ `SCHH`↗<br>• Growth/mega-cap tech: `HERO`↘ `XLC`↘<br>• EM/Intl: `INDA`↙<br>• Transports/infra/industrials: `IFRA`↗<br>• Other: `KBWP`↙ `SCHD`↙ `VIG`↖ |
| **< 100** | **LAGGING (46)**<br>• Energy/commodity: `CORN`↙ `FCG`↙ `FTGC`↙ `IEO`↙ `NANR`↙ `WEAT`↙ `XES`↙ `XOP`↙<br>• Metals/hard-asset: `BATT`↘ `COPX`↙ `CPER`↙ `DBB`↙ `GDX`↘ `GLD`↘ `LIT`↘ `PALL`↙ `PLTM`↙ `REMX`↘ `SLV`↘ `SLX`↙ `XME`↘<br>• Financials/REITs: `IAI`↙ `IYF`↙ `KRE`↙<br>• Growth/mega-cap tech: `ARKK`↙ `AWAY`↘ `CLOU`↗ `IWF`↗ `IWM`↗ `QQQ`↗ `SMH`↗ `VBK`↗ `VOT`↗ `XLK`↗<br>• Clean energy: `PBW`↗<br>• EM/Intl: `EEM`↘ `EFA`↙ `EWA`↙ `EWC`↘ `EWJ`↗ `EWY`↘ `VGK`↙ `VXUS`↙<br>• Transports/infra/industrials: `GRID`↗ `XAR`↗<br>• Other: `AMLP`↙ | **WEAKENING (14)**<br>• Energy/commodity: `CANE`↙<br>• Healthcare: `IBB`↙ `XBI`↘ `XPH`↘<br>• Value/dividend/consumer: `IWD`↙ `VBR`↙<br>• Financials/REITs: `XLF`↙<br>• Growth/mega-cap tech: `CIBR`↗ `DIA`↙ `XSW`↘<br>• Transports/infra/industrials: `IYT`↗ `JETS`↗ `XLI`↗ `XTN`↗ |

> Weekly read: Break-at-the-top week — the energy regime broke where last week's break started: FTGC diagonal LEADING->LAGGING on Δratio -10.72, CANE confirmed LEADING->WEAKENING, IEO/DBC provisional breaks, and last week's second-tier names (XOP/FCG) transited IMPROVING straight to LAGGING — LAGGING swells 40→46, highest since mid-October.
> The defensive regime stalled without breaking — TLT/XLP/HYG/JNK/SGOV/ITB flipped ↗→↙ in one week while holding LEADING, and IWD's widening re-cross failed back to WEAKENING; only XLU ↖ and the REIT/value ↗ names (IYR/SCHH/XLY/IFRA) still rotate up-right.
> The counter-signal is real for the first time: the deep-lag growth complex flipped ↗ en masse (QQQ/SMH/XLK/IWF/IWM/VBK/VOT/CLOU) and the clean-energy trio accelerated — capital is probing the funded cohort while the old regime liquidates.

## 2. Leadership Regime

Consistent leaders (consistency ≥ 75%), ranked by consistency then velocity:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| COMT | LEADING | 101.17 | 112.27 | 8.8 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| VDE | LEADING | 101.28 | 101.51 | 5.9 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| XLE | LEADING | 103.09 | 102.74 | 5.8 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| SOYB | LEADING | 103.89 | 105.42 | 5.3 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| HERO | LEADING | 112.75 | 108.08 | 3.5 | DECELERATING | ↘ | CONFIRMED | 12 | 0 | 100.0 |
| XLV | LEADING | 113.37 | 102.00 | 3.2 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| VHT | LEADING | 112.14 | 100.07 | 2.7 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| USO | LEADING | 106.27 | 127.32 | 12.7 | ACCELERATING | ↙ | CONFIRMED | 11 | 0 | 91.7 |
| SCHD | LEADING | 107.82 | 103.81 | 2.1 | ACCELERATING | ↙ | CONFIRMED | 10 | 0 | 83.3 |
| IHI | LEADING | 109.97 | 101.80 | 2.7 | DECELERATING | ↘ | CONFIRMED | 9 | 0 | 75.0 |

> Read: Ten names ≥75% again but the roster churned — CANE and IEO broke out (WEAKENING / diagonal LAGGING), DBC slipped to provisional IMPROVING, and SCHD/IHI filled the seats — and for a second straight week not one consistent leader heads ↗. USO +12.7 accelerating is the fastest name on the board and it's accelerating ↙ at mom 127.3 — the streak is liquidating, not consolidating; COMT/VDE/XLE/SOYB all accelerating ↙ behind it. XLV/VHT hold 12/12 streaks while heading ↙ — the same stale-occupant posture IBB and CANE carried into their breaks.

## 3. Improving Trends

Top 10 IMPROVING tickers by 1-week velocity:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| VNM | IMPROVING | 94.06 | 109.49 | 7.7 | ACCELERATING | ↙ | PENDING | 3 | 3 | 25.0 |
| DBC | IMPROVING | 99.71 | 107.39 | 7.5 | ACCELERATING | ↙ | TEMPORARY | 11 | 0 | 91.7 |
| QCLN | IMPROVING | 88.53 | 107.86 | 6.6 | ACCELERATING | ↗ | CONFIRMED | 0 | 9 | 0.0 |
| TAN | IMPROVING | 81.58 | 107.21 | 6.1 | ACCELERATING | ↗ | CONFIRMED | 0 | 9 | 0.0 |
| BCD | IMPROVING | 96.75 | 102.73 | 5.9 | ACCELERATING | ↙ | PENDING | 10 | 0 | 83.3 |
| EWZ | IMPROVING | 92.81 | 103.17 | 5.1 | ACCELERATING | ↙ | CONFIRMED | 6 | 0 | 50.0 |
| FXI | IMPROVING | 93.76 | 100.23 | 3.8 | ACCELERATING | ↙ | CONFIRMED | 2 | 0 | 16.7 |
| ICLN | IMPROVING | 89.23 | 112.87 | 3.1 | ACCELERATING | ↗ | CONFIRMED | 0 | 7 | 0.0 |
| SMOG | IMPROVING | 94.16 | 106.40 | 2.0 | DECELERATING | ↘ | CONFIRMED | 0 | 5 | 0.0 |

> Read: The bench thinned again (14→9) and inverted for a second week — the top improvers are broken former leaders accelerating ↙ (VNM +7.7, DBC +7.5, BCD +5.9, EWZ +5.1, FXI +3.8): transit traffic toward LAGGING, not fresh money. The honest cluster is unchanged and strengthening — QCLN +6.6/TAN +6.1/ICLN +3.1 all ↗, velocities roughly doubling week-over-week (QCLN 3.1→6.6, TAN 2.0→6.1) — now the fastest genuinely up-right group on the board, though still a probe at ratios 81-89. SMOG ↘ decelerating is the metals leftover. No successor regime at scale — but for the first time the probe is out-accelerating the wreckage.

## 4. Weakening Momentum

WEAKENING quadrant:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| CIBR | WEAKENING | 116.47 | 93.77 | 11.0 | ACCELERATING | ↗ | CONFIRMED | 0 | 0 | 0.0 |
| JETS | WEAKENING | 105.23 | 93.30 | 7.9 | ACCELERATING | ↗ | PENDING | 0 | 9 | 0.0 |
| CANE | WEAKENING | 103.42 | 98.07 | 6.2 | ACCELERATING | ↙ | TEMPORARY | 11 | 0 | 91.7 |
| IBB | WEAKENING | 111.78 | 94.50 | 4.0 | DECELERATING | ↙ | PENDING | 10 | 0 | 83.3 |
| XTN | WEAKENING | 101.31 | 99.14 | 3.8 | DECELERATING | ↗ | TEMPORARY | 0 | 11 | 0.0 |
| XLI | WEAKENING | 100.10 | 96.63 | 3.5 | ACCELERATING | ↗ | TEMPORARY | 0 | 10 | 0.0 |
| XBI | WEAKENING | 103.68 | 86.69 | 2.3 | DECELERATING | ↘ | PENDING | 2 | 4 | 16.7 |
| XLF | WEAKENING | 103.21 | 96.37 | 1.8 | ACCELERATING | ↙ | CONFIRMED | 1 | 4 | 8.3 |
| XSW | WEAKENING | 106.04 | 88.58 | 1.7 | DECELERATING | ↘ | CONFIRMED | 8 | 0 | 66.7 |
| XPH | WEAKENING | 101.21 | 83.90 | 1.5 | DECELERATING | ↘ | TEMPORARY | 2 | 9 | 16.7 |
| IYT | WEAKENING | 101.97 | 98.28 | 1.1 | DECELERATING | ↗ | PENDING | 0 | 10 | 0.0 |
| IWD | WEAKENING | 105.46 | 99.96 | 0.9 | ACCELERATING | ↙ | TEMPORARY | 2 | 2 | 16.7 |
| DIA | WEAKENING | 100.25 | 97.40 | 0.3 | ACCELERATING | ↙ | CONFIRMED | 0 | 7 | 0.0 |
| VBR | WEAKENING | 103.71 | 99.71 | 0.3 | DECELERATING | ↙ | CONFIRMED | 0 | 7 | 0.0 |

Decelerating LEADING tickers (distribution watch), top 10 by velocity:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| HERO | LEADING | 112.75 | 108.08 | 3.5 | DECELERATING | ↘ | CONFIRMED | 12 | 0 | 100.0 |
| IHI | LEADING | 109.97 | 101.80 | 2.7 | DECELERATING | ↘ | CONFIRMED | 9 | 0 | 75.0 |
| KBWP | LEADING | 112.79 | 104.80 | 2.6 | DECELERATING | ↙ | CONFIRMED | 4 | 1 | 33.3 |
| IFRA | LEADING | 103.29 | 107.31 | 2.1 | DECELERATING | ↗ | PENDING | 2 | 9 | 16.7 |
| TLT | LEADING | 105.56 | 112.49 | 1.8 | DECELERATING | ↙ | CONFIRMED | 4 | 1 | 33.3 |
| SGOV | LEADING | 106.92 | 111.00 | 1.4 | DECELERATING | ↙ | CONFIRMED | 5 | 0 | 41.7 |
| UNG | LEADING | 107.16 | 124.10 | 1.3 | DECELERATING | ↖ | CONFIRMED | 4 | 0 | 33.3 |
| ITB | LEADING | 106.43 | 101.27 | 1.1 | DECELERATING | ↘ | CONFIRMED | 4 | 5 | 33.3 |
| XLY | LEADING | 108.15 | 112.25 | 1.1 | DECELERATING | ↗ | CONFIRMED | 6 | 4 | 50.0 |
| INDA | LEADING | 113.23 | 115.37 | 1.0 | DECELERATING | ↙ | CONFIRMED | 5 | 2 | 41.7 |

> Read: Headliner is another top-decile regime break: CANE — 91.7% consistency, 11 lead weeks — confirmed LEADING->WEAKENING on Δmom -5.88, the second straight week a streak leader cracked (IBB last week). IWD's provisional re-cross into LEADING failed — it flipped straight back to provisional WEAKENING at 0.04 past the line, so the "bloc is widening" thesis is dead for now. Healthcare's unwind deepens to three names (IBB/XBI/XPH); the transports/industrial cluster (XTN/XLI/IYT/JETS) heading ↗ are LAGGING->WEAKENING squeezes — exits, not entries. The decel board's tell is new: TLT +1.8 ↙ and SGOV +1.4 ↙ appear for the first time — the defensive core is decelerating while still LEADING; trim-into-strength guidance now applies to the core itself, not just the ↗ consolidators (IFRA/XLY).

## 5. Quadrant Crossings

15 crossings this week: **9 confirmed / 6 provisional** (geometric deadband 1.0 pt past the crossed boundary). By type: 6x IMPROVING->LAGGING, 3x LAGGING->WEAKENING, 2x LEADING->LAGGING, 2x LEADING->WEAKENING, 1x LEADING->IMPROVING, 1x WEAKENING->LAGGING. 2 diagonal/discontinuous transitions.

### Counter-clockwise — abrupt reversals

**LEADING->IMPROVING** — potential regime break / RS breakdown warning

- `DBC` PROVISIONAL_CROSSING — ↙, Δratio -3.87, Δmom -6.41 (landed ratio 99.71, only 0.29 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

**IMPROVING->LAGGING** — failed recovery / bearish continuation

- `XOP` CONFIRMED — ↙, Δratio -4.93, Δmom -7.27 (landed mom 95.55, 4.45 past boundary); quadrant_persistence TEMPORARY
- `CORN` CONFIRMED — ↙, Δratio -4.11, Δmom -7.51 (landed mom 97.72, 2.28 past boundary); quadrant_persistence TEMPORARY
- `GLD` CONFIRMED — ↘, Δratio +0.33, Δmom -6.30 (landed mom 93.86, 6.14 past boundary); quadrant_persistence TEMPORARY
- `DBB` CONFIRMED — ↙, Δratio -1.80, Δmom -2.17 (landed mom 98.71, 1.29 past boundary); quadrant_persistence TEMPORARY
- `EWA` CONFIRMED — ↙, Δratio -0.85, Δmom -2.12 (landed mom 98.48, 1.52 past boundary); quadrant_persistence TEMPORARY
- `FCG` PROVISIONAL_CROSSING — ↙, Δratio -4.51, Δmom -6.27 (landed mom 99.81, only 0.19 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

**LAGGING->WEAKENING** — possible squeeze / counter-trend rally — not a buy signal

- `XTN` CONFIRMED — ↗, Δratio +1.89, Δmom +3.26 (landed ratio 101.31, 1.31 past boundary); quadrant_persistence TEMPORARY
- `XPH` CONFIRMED — ↘, Δratio +1.34, Δmom -0.63 (landed ratio 101.21, 1.21 past boundary); quadrant_persistence TEMPORARY
- `XLI` PROVISIONAL_CROSSING — ↗, Δratio +2.51, Δmom +2.37 (landed ratio 100.10, only 0.10 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

### Clockwise — normal rotation

**LEADING->WEAKENING** — potential distribution / early reversal — watch

- `CANE` CONFIRMED — ↙, Δratio -1.81, Δmom -5.88 (landed mom 98.07, 1.93 past boundary); quadrant_persistence TEMPORARY
- `IWD` PROVISIONAL_CROSSING — ↙, Δratio -0.77, Δmom -0.51 (landed mom 99.96, only 0.04 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

**WEAKENING->LAGGING** — potential bearish continuation — confirm persistence

- `IYF` PROVISIONAL_CROSSING — ↙, Δratio -1.55, Δmom -1.57 (landed ratio 99.93, only 0.07 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

### Diagonal — discontinuous

**LEADING->LAGGING** — discontinuous regime change — investigate

- `FTGC` CONFIRMED — ↙, Δratio -10.72, Δmom -7.52 (landed ratio 89.29, mom 98.43, 10.71/1.57 past boundary); quadrant_persistence TEMPORARY
- `IEO` PROVISIONAL_CROSSING — ↙, Δratio -4.76, Δmom -7.33 (landed ratio 99.09, mom 95.82, only 0.91/4.18 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

> Read: Two flows and a resolution. (1) The energy break went top-down — FTGC's confirmed diagonal LEADING->LAGGING (Δratio -10.72) is the week's signature move, IEO's diagonal is provisional at 0.91 past, CANE confirmed LEADING->WEAKENING, DBC provisional LEADING->IMPROVING — and last week's second-tier breaks resolved bearishly: XOP confirmed and FCG provisional straight through IMPROVING into LAGGING. (2) GLD's confirmed IMPROVING->LAGGING completes the metals liquidation — the last metal above the ratio boundary is gone. The only inbound flow is squeeze traffic — XTN/XPH confirmed and XLI provisional LAGGING->WEAKENING, sells into strength. Last week's provisionals resolved: BCD held IMPROVING (now PENDING), JETS held WEAKENING, IWD whipsawed back to WEAKENING. This week's six provisionals — DBC/FCG/IEO/XLI/IWD/IYF — get their verdict on next week's print.

## 6. Velocity Analysis

Fastest movers (top 10 by |velocity_1w|):

| Ticker | Quadrant | Vel 1w | Dir | Heading | Persist | RS-Mom |
|---|---|---|---|---|---|---|
| FTGC | LAGGING | 13.1 | ACCELERATING | ↙ | TEMPORARY | 98.43 |
| USO | LEADING | 12.7 | ACCELERATING | ↙ | CONFIRMED | 127.32 |
| GDX | LAGGING | 12.7 | DECELERATING | ↘ | PENDING | 80.88 |
| CIBR | WEAKENING | 11.0 | ACCELERATING | ↗ | CONFIRMED | 93.77 |
| XAR | LAGGING | 9.9 | ACCELERATING | ↗ | CONFIRMED | 87.73 |
| COMT | LEADING | 8.8 | ACCELERATING | ↙ | CONFIRMED | 112.27 |
| XOP | LAGGING | 8.8 | ACCELERATING | ↙ | TEMPORARY | 95.55 |
| IEO | LAGGING | 8.7 | ACCELERATING | ↙ | TEMPORARY | 95.82 |
| PLTM | LAGGING | 8.7 | DECELERATING | ↙ | PENDING | 89.78 |
| CORN | LAGGING | 8.6 | ACCELERATING | ↙ | TEMPORARY | 97.72 |

Dead money (velocity < 1.0): `VIG` 0.21, `VBR` 0.28, `SLX` 0.29, `DIA` 0.30, `VTV` 0.60, `EWJ` 0.62, `EFA` 0.73, `VOE` 0.76, `XRT` 0.82, `IWD` 0.93, `VGK` 0.95, `XLU` 0.95

> Read: The polarity is a liquidation ledger — eight of the ten fastest movers head ↙ and six of them are energy (FTGC +13.1, USO +12.7, COMT +8.8, XOP +8.8, IEO +8.7, CORN +8.6): capital leaving the old regime at accelerating speed. USO +12.7 ↙ accelerating at mom 127.3 is the loudest print — a streak leader distributing at full velocity. The ↗ inflow side is squeeze traffic — CIBR +11.0 inside WEAKENING (mom 93.8) and XAR +9.9 off the LAGGING floor: sells, not buys. GDX +12.7 ↘ decelerating extends the crash-cohort exhaustion for a third week. Dead money sits at 12 names — the index/value complex (DIA/VTV/VIG/VOE/XRT/IWD/EFA/EWJ/VGK) frozen while the tape resolves around it.

## 7. Structural Laggards

Top 10 LAGGING by lag-weeks:

| Ticker | RS-Ratio | RS-Mom | Vel 1w | Lag wks | Consist % |
|---|---|---|---|---|---|
| EEM | 91.49 | 93.94 | 1.9 | 12 | 0.0 |
| EWY | 82.88 | 87.34 | 1.8 | 12 | 0.0 |
| GRID | 92.26 | 99.31 | 2.6 | 12 | 0.0 |
| IWM | 97.22 | 94.27 | 1.0 | 12 | 0.0 |
| PBW | 73.82 | 93.31 | 4.4 | 12 | 0.0 |
| QQQ | 96.44 | 98.41 | 1.6 | 12 | 0.0 |
| SMH | 82.80 | 84.38 | 2.9 | 12 | 0.0 |
| VBK | 97.28 | 94.82 | 2.9 | 12 | 0.0 |
| VOT | 99.97 | 96.04 | 3.0 | 12 | 0.0 |
| XAR | 92.64 | 87.73 | 9.9 | 12 | 0.0 |

> Read: 46 LAGGING — highest since mid-October — in four buckets: the ten 12-week structurals (cap-weighted growth/semis SMH/QQQ/IWM/VBK/VOT plus XLK/IWF/CLOU/ARKK, EM-Asia EEM/EWY, infra GRID/XAR, clean-energy PBW); the completed metals liquidation — thirteen names now including GLD; energy's discards, which more than doubled to eight (CORN/FCG/FTGC/IEO/NANR/WEAT/XES/XOP); and the EM/financial tail. The live tell is the ↗ cluster: nearly the whole growth structural cohort — QQQ/SMH/XLK/IWF/IWM/VBK/VOT/CLOU — flipped up-right in one week, an unconfirmed counter-trend bid in the market's biggest funding pool; if it holds into IMPROVING next week, that's the successor-regime candidate.

## 8. Actionable Portfolio Tilts

- **Overweight** (6): `HERO`, `IHI`, `QCLN`, `TAN`, `XLB`, `XLC`
- **Hold-but-trim** — decelerating leaders (0): 
- **Reduce** — weakening (14): `CANE`, `CIBR`, `DIA`, `IBB`, `IWD`, `IYT`, `JETS`, `VBR`, `XBI`, `XLF`, `XLI`, `XPH`, `XSW`, `XTN`
- **Avoid** — structural laggards (16): `AWAY`, `EEM`, `EWY`, `GRID`, `IAI`, `IWM`, `KRE`, `PBW`, `QQQ`, `REMX`, `SLX`, `SMH`, `VBK`, `VOT`, `XAR`, `XLK`
- **Watch** — improving, RS-mom ≥ 110 but RS-ratio < 100 (1): `ICLN`

**Net call:** The energy regime break went top-down this week — exit the remaining streak names (XLE/VDE/COMT/SOYB) rather than trail them, and treat USO's +12.7 ↙ at mom 127.3 as a distribution print, not a hold. Core stays defensive — TLT/XLU/XLP/HYG/JNK/SGOV plus IYR/SCHH/XLY/IFRA — but the bloc's ↗→↙ flip and IWD's failed re-cross mean hold-don't-add; the clean-energy trio (TAN/QCLN, ICLN on watch) earns a starter sleeve as the only accelerating ↗ cluster. Trigger: TLT or XLU losing LEADING → rotate to SGOV/cash; a confirmed LAGGING->IMPROVING crossing in the ↗ growth cohort (QQQ/SMH/XLK/IWM) next week names the first real successor regime.

## 9. Data Caveats

- `consistency_score` = lead_weeks_3m / lookback (12) — share of the window spent in LEADING. lead+lag < lookback is normal (IMPROVING/WEAKENING weeks are uncounted); it is NOT insufficient history.
- Minimal extreme-quadrant history (lead+lag ≤ 2 — score can't distinguish "new to universe" from "always middling"): `CIBR` (0/0), `DBB` (0/2), `EWA` (0/1), `FXI` (2/0), `GLD` (0/1), `SLV` (0/2)
- `angle_deg` convention is not defined in the prompt; do not infer rotation direction from it alone — use quadrant + `heading` (or, on legacy payloads without a prior file, quadrant + velocity_direction).
- `crossing_status` = geometric deadband on the actually-crossed axis (ratio for L<->I & W<->L; momentum for L<->W & I<->L; diagonals both) — PROVISIONAL_CROSSING within 1.0 pt of 100, CONFIRMED beyond; whipsaw-verdict needs a second week. `quadrant_persistence` = consecutive weeks occupying the current quadrant (TEMPORARY/PENDING/CONFIRMED) — occupancy duration only, NOT crossing validity; `heading` FLAT reserved for |Δ|<0.05 on both axes (0 occurrences this week).
- Tilt buckets are rule-generated; review before acting.
