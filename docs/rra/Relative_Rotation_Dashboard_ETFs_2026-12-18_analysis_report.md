# RRA Analysis Report — 2026-12-18

- **Data as-of:** 2026-12-18
- **Benchmark:** SPY | **Lookback:** 12 weeks | **Universe:** 99 tickers
- **Source:** `Relative_Rotation_Dashboard_ETFs_2026-12-18_analysis_prompt.json`
- **Query:** Analyze the RRA data to identify consistent leaders, high-velocity improvers, decaying momentum, and actionable portfolio tilts.
- **Quadrant rules:** lead: Strong RS and momentum - overweight; improving: Building momentum - tactical entry watch; weakening: Fading momentum - reduce exposure; lagging: Weak RS and momentum - avoid

## 1. Quadrant Census

**LEADING: 32** | **IMPROVING: 9** | **WEAKENING: 11** | **LAGGING: 47**

| RS-Momentum ↓ / RS-Ratio → | **< 100** | **≥ 100** |
|---|---|---|
| **≥ 100** | **IMPROVING (9)**<br>• Energy/commodity: `COMT`↙ `DBC`↙<br>• Metals/hard-asset: `SMOG`↘<br>• Clean energy: `ICLN`↖ `PBW`↗ `QCLN`↗ `TAN`↗<br>• EM/Intl: `VNM`↘<br>• Transports/infra/industrials: `GRID`↗ | **LEADING (32)**<br>• Energy/commodity: `SOYB`↙ `UNG`↘ `USO`↙<br>• Healthcare: `IHI`↗ `VHT`↗ `XLV`↗<br>• Defensive/rate-sensitive: `HYG`↙ `ITB`↖ `JNK`↘ `SGOV`↙ `TLT`↙ `XLP`↙ `XLU`↙<br>• Value/dividend/consumer: `VBR`↖ `VOE`↙ `VTV`↖ `XLB`↙ `XLY`↗ `XRT`↖<br>• Financials/REITs: `IYR`↗ `SCHH`↗<br>• Growth/mega-cap tech: `CIBR`↗ `HERO`↘ `XLC`↘<br>• EM/Intl: `INDA`↘<br>• Transports/infra/industrials: `IFRA`↗ `IYT`↗ `JETS`↗ `XTN`↗<br>• Other: `KBWP`↙ `SCHD`↙ `VIG`↗ |
| **< 100** | **LAGGING (47)**<br>• Energy/commodity: `BCD`↙ `CORN`↙ `FCG`↙ `FTGC`↙ `IEO`↙ `NANR`↙ `VDE`↙ `WEAT`↙ `XES`↙ `XOP`↙<br>• Metals/hard-asset: `BATT`↘ `COPX`↘ `CPER`↙ `DBB`↙ `GDX`↘ `GLD`↘ `LIT`↘ `PALL`↘ `PLTM`↘ `REMX`↗ `SLV`↘ `SLX`↙ `XME`↘<br>• Financials/REITs: `IAI`↘ `IYF`↙ `KRE`↙<br>• Growth/mega-cap tech: `ARKK`↘ `AWAY`↗ `DIA`↖ `IWF`↗ `IWM`↗ `QQQ`↗ `SMH`↗ `VBK`↗ `XLK`↗<br>• EM/Intl: `EEM`↙ `EFA`↙ `EWA`↙ `EWC`↘ `EWJ`↙ `EWY`↙ `EWZ`↙ `FXI`↙ `VGK`↖ `VXUS`↙<br>• Transports/infra/industrials: `XAR`↗<br>• Other: `AMLP`↙ | **WEAKENING (11)**<br>• Energy/commodity: `CANE`↙ `XLE`↙<br>• Healthcare: `IBB`↘ `XBI`↗ `XPH`↗<br>• Value/dividend/consumer: `IWD`↙<br>• Financials/REITs: `XLF`↙<br>• Growth/mega-cap tech: `CLOU`↗ `VOT`↗ `XSW`↗<br>• Transports/infra/industrials: `XLI`↗ |

> Weekly read: Break-resolution week — the energy exit list completed itself: COMT, the 12/12 flagship, confirmed LEADING->IMPROVING on Δratio -13.95 (the week's biggest move), XLE confirmed LEADING->WEAKENING, VDE provisional diagonal LEADING->LAGGING; LAGGING edges 46→47, still the high since mid-October.
> The counter-flow turned real: five WEAKENING->LEADING re-accelerations (CIBR/XTN confirmed; JETS/IYT/VBR provisional) plus confirmed LAGGING->WEAKENING squeezes VOT/CLOU — last week's en-masse ↗ flip in the deep-lag growth cohort is converting, not fading, with DIA's provisional slip to LAGGING the lone dissent.
> The defensive core held LEADING a fourth week but reads as stale occupants — TLT/XLU/XLP/HYG/JNK/SGOV all ↙ for a second week and four of them on the deceleration board — while dead money tripled to 25 names and healthcare re-accelerated ↗ (VHT/XLV/IHI).

## 2. Leadership Regime

Consistent leaders (consistency ≥ 75%), ranked by consistency then velocity:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| USO | LEADING | 101.32 | 113.25 | 14.9 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| SOYB | LEADING | 102.46 | 100.08 | 5.5 | ACCELERATING | ↙ | CONFIRMED | 12 | 0 | 100.0 |
| VHT | LEADING | 112.85 | 100.38 | 0.8 | DECELERATING | ↗ | CONFIRMED | 12 | 0 | 100.0 |
| XLV | LEADING | 114.11 | 102.09 | 0.8 | DECELERATING | ↗ | CONFIRMED | 12 | 0 | 100.0 |
| HERO | LEADING | 113.28 | 107.94 | 0.6 | DECELERATING | ↘ | CONFIRMED | 12 | 0 | 100.0 |
| SCHD | LEADING | 107.31 | 103.06 | 0.9 | DECELERATING | ↙ | CONFIRMED | 10 | 0 | 83.3 |
| IHI | LEADING | 112.42 | 103.64 | 3.1 | ACCELERATING | ↗ | CONFIRMED | 9 | 0 | 75.0 |

> Read: Seven names ≥75%, down from ten — the energy exits resolved exactly as flagged: COMT/VDE/XLE are gone, leaving USO and SOYB as the last energy streaks, both accelerating ↙ (USO +14.9, still the fastest name on the board, mom down to 113.3 from 127.3 — the distribution print continues). For the first time in weeks the roster has a genuinely up-right cluster: healthcare — VHT/XLV back-to-back 12/12s heading ↗, IHI 9/12 accelerating +3.1 ↗ — converting last week's stale-occupant flag into the new spine. HERO↘ (dead-money 0.55) and SCHD↙ remain the consolidator/eroder pair.

## 3. Improving Trends

Top 10 IMPROVING tickers by 1-week velocity:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| COMT | IMPROVING | 87.22 | 100.52 | 18.2 | ACCELERATING | ↙ | TEMPORARY | 11 | 0 | 91.7 |
| TAN | IMPROVING | 84.00 | 115.03 | 8.2 | ACCELERATING | ↗ | CONFIRMED | 0 | 8 | 0.0 |
| QCLN | IMPROVING | 91.46 | 115.22 | 7.9 | ACCELERATING | ↗ | CONFIRMED | 0 | 8 | 0.0 |
| DBC | IMPROVING | 97.40 | 100.38 | 7.4 | DECELERATING | ↙ | PENDING | 10 | 0 | 83.3 |
| PBW | IMPROVING | 76.38 | 100.04 | 7.2 | ACCELERATING | ↗ | TEMPORARY | 0 | 11 | 0.0 |
| VNM | IMPROVING | 94.23 | 103.88 | 5.6 | DECELERATING | ↘ | CONFIRMED | 3 | 3 | 25.0 |
| ICLN | IMPROVING | 88.95 | 115.25 | 2.4 | DECELERATING | ↖ | CONFIRMED | 0 | 6 | 0.0 |
| GRID | IMPROVING | 93.30 | 100.98 | 2.0 | DECELERATING | ↗ | TEMPORARY | 0 | 11 | 0.0 |
| SMOG | IMPROVING | 94.55 | 105.57 | 0.9 | DECELERATING | ↘ | CONFIRMED | 0 | 4 | 0.0 |

> Read: Bench held at 9 and split like last week — the headline velocities are wreckage in transit (COMT +18.2 ↙, 12.78 pts past the ratio boundary; DBC +7.4 ↙; VNM +5.6 ↘) while the honest ↗ cluster is now the majority: TAN +8.2 and QCLN +7.9 both CONFIRMED occupants at mom ~115, PBW +7.2 fresh off its LAGGING->IMPROVING cross, GRID +2.0 provisional, ICLN +2.4 ↖ (mom 115.25, ratio still eroding). Clean energy owns four of nine seats and velocities rose a third straight week (TAN 2.0→6.1→8.2, QCLN 3.1→6.6→7.9) — the probe is graduating; the open question is whether ratio-100 follows the momentum prints. No ↗ succession theme outside clean energy + GRID yet.

## 4. Weakening Momentum

WEAKENING quadrant:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| CANE | WEAKENING | 100.87 | 93.22 | 5.5 | DECELERATING | ↙ | PENDING | 10 | 0 | 83.3 |
| XLE | WEAKENING | 101.41 | 97.64 | 5.4 | DECELERATING | ↙ | TEMPORARY | 11 | 0 | 91.7 |
| VOT | WEAKENING | 102.56 | 99.40 | 4.2 | ACCELERATING | ↗ | TEMPORARY | 0 | 11 | 0.0 |
| CLOU | WEAKENING | 101.35 | 83.98 | 3.9 | ACCELERATING | ↗ | TEMPORARY | 6 | 4 | 50.0 |
| XPH | WEAKENING | 104.50 | 85.72 | 3.8 | ACCELERATING | ↗ | PENDING | 1 | 9 | 8.3 |
| XLI | WEAKENING | 101.64 | 99.87 | 3.6 | ACCELERATING | ↗ | PENDING | 0 | 10 | 0.0 |
| XBI | WEAKENING | 105.68 | 87.78 | 2.3 | ACCELERATING | ↗ | CONFIRMED | 1 | 4 | 8.3 |
| IBB | WEAKENING | 113.84 | 94.38 | 2.1 | DECELERATING | ↘ | CONFIRMED | 9 | 0 | 75.0 |
| XLF | WEAKENING | 101.95 | 94.95 | 1.9 | ACCELERATING | ↙ | CONFIRMED | 0 | 4 | 0.0 |
| XSW | WEAKENING | 107.44 | 89.71 | 1.8 | ACCELERATING | ↗ | CONFIRMED | 7 | 0 | 58.3 |
| IWD | WEAKENING | 104.64 | 99.44 | 1.0 | ACCELERATING | ↙ | PENDING | 1 | 2 | 8.3 |

Decelerating LEADING tickers (distribution watch), top 10 by velocity:

| Ticker | Quadrant | RS-Ratio | RS-Mom | Vel 1w | Dir | Heading | Persist | Lead wks | Lag wks | Consist % |
|---|---|---|---|---|---|---|---|---|---|---|
| JETS | LEADING | 105.98 | 100.44 | 7.2 | DECELERATING | ↗ | TEMPORARY | 1 | 9 | 8.3 |
| KBWP | LEADING | 111.19 | 103.59 | 2.0 | DECELERATING | ↙ | CONFIRMED | 4 | 1 | 33.3 |
| XLC | LEADING | 105.28 | 109.41 | 1.6 | DECELERATING | ↘ | CONFIRMED | 4 | 0 | 33.3 |
| IFRA | LEADING | 103.63 | 108.88 | 1.6 | DECELERATING | ↗ | CONFIRMED | 3 | 8 | 25.0 |
| SGOV | LEADING | 106.68 | 109.94 | 1.1 | DECELERATING | ↙ | CONFIRMED | 6 | 0 | 50.0 |
| INDA | LEADING | 114.13 | 115.02 | 1.0 | DECELERATING | ↘ | CONFIRMED | 6 | 2 | 50.0 |
| SCHD | LEADING | 107.31 | 103.06 | 0.9 | DECELERATING | ↙ | CONFIRMED | 10 | 0 | 83.3 |
| HYG | LEADING | 103.00 | 105.89 | 0.9 | DECELERATING | ↙ | CONFIRMED | 5 | 0 | 41.7 |
| JNK | LEADING | 102.80 | 105.51 | 0.8 | DECELERATING | ↘ | CONFIRMED | 5 | 0 | 41.7 |
| XLP | LEADING | 114.51 | 116.76 | 0.8 | DECELERATING | ↙ | CONFIRMED | 8 | 0 | 66.7 |

> Read: Third straight week a streak leader cracks — XLE, 91.7% consistency / 11 lead weeks, confirmed LEADING->WEAKENING on Δmom -5.10, completing the flagship unwind (IBB 12-04 → CANE 12-11 → XLE now). IBB holds CONFIRMED WEAKENING ↘ at 75% — healthcare's unwind is unresolved even as the majors re-accelerate. The rest is squeeze traffic — VOT/CLOU/XPH/XBI/XLI/XSW all ↗ arrivals off the lagging floor (exits into strength, not entries); the genuinely deteriorating side (CANE/XLE/XLF/IWD, all ↙) is energy plus financials/value. The decel board's tell deepened: SGOV/HYG/JNK/XLP all ↙ — a second week of core-defensive deceleration alongside KBWP/INDA/XLC — so trim-into-strength applies to the core itself, and JETS' provisional re-entry already tops the decel list.

## 5. Quadrant Crossings

16 crossings this week: **9 confirmed / 7 provisional** (geometric deadband 1.0 pt past the crossed boundary). By type: 5x WEAKENING->LEADING, 3x IMPROVING->LAGGING, 2x LAGGING->IMPROVING, 2x LAGGING->WEAKENING, 1x LEADING->IMPROVING, 1x LEADING->LAGGING, 1x LEADING->WEAKENING, 1x WEAKENING->LAGGING. 1 diagonal/discontinuous transition.

### Counter-clockwise — abrupt reversals

**LEADING->IMPROVING** — potential regime break / RS breakdown warning

- `COMT` CONFIRMED — ↙, Δratio -13.95, Δmom -11.75 (landed ratio 87.22, 12.78 past boundary); quadrant_persistence TEMPORARY

**IMPROVING->LAGGING** — failed recovery / bearish continuation

- `EWZ` CONFIRMED — ↙, Δratio -5.87, Δmom -8.44 (landed mom 94.73, 5.27 past boundary); quadrant_persistence TEMPORARY
- `BCD` CONFIRMED — ↙, Δratio -1.27, Δmom -4.87 (landed mom 97.87, 2.13 past boundary); quadrant_persistence TEMPORARY
- `FXI` CONFIRMED — ↙, Δratio -0.19, Δmom -2.91 (landed mom 97.31, 2.69 past boundary); quadrant_persistence TEMPORARY

**LAGGING->WEAKENING** — possible squeeze / counter-trend rally — not a buy signal

- `VOT` CONFIRMED — ↗, Δratio +2.58, Δmom +3.36 (landed ratio 102.56, 2.56 past boundary); quadrant_persistence TEMPORARY
- `CLOU` CONFIRMED — ↗, Δratio +2.78, Δmom +2.71 (landed ratio 101.35, 1.35 past boundary); quadrant_persistence TEMPORARY

**WEAKENING->LEADING** — possible re-acceleration — verify follow-through

- `CIBR` CONFIRMED — ↗, Δratio +7.06, Δmom +10.63 (landed mom 104.40, 4.40 past boundary); quadrant_persistence TEMPORARY
- `XTN` CONFIRMED — ↗, Δratio +0.44, Δmom +5.03 (landed mom 104.17, 4.17 past boundary); quadrant_persistence TEMPORARY
- `JETS` PROVISIONAL_CROSSING — ↗, Δratio +0.75, Δmom +7.13 (landed mom 100.44, only 0.44 past boundary — whipsaw watch); quadrant_persistence TEMPORARY
- `IYT` PROVISIONAL_CROSSING — ↗, Δratio +0.17, Δmom +2.26 (landed mom 100.54, only 0.54 past boundary — whipsaw watch); quadrant_persistence TEMPORARY
- `VBR` PROVISIONAL_CROSSING — ↖, Δratio -0.50, Δmom +0.48 (landed mom 100.19, only 0.19 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

### Clockwise — normal rotation

**LEADING->WEAKENING** — potential distribution / early reversal — watch

- `XLE` CONFIRMED — ↙, Δratio -1.68, Δmom -5.10 (landed mom 97.64, 2.36 past boundary); quadrant_persistence TEMPORARY

**WEAKENING->LAGGING** — potential bearish continuation — confirm persistence

- `DIA` PROVISIONAL_CROSSING — ↖, Δratio -0.43, Δmom +0.22 (landed ratio 99.82, only 0.18 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

**LAGGING->IMPROVING** — early recovery attempt — unconfirmed

- `PBW` PROVISIONAL_CROSSING — ↗, Δratio +2.55, Δmom +6.73 (landed mom 100.04, only 0.04 past boundary — whipsaw watch); quadrant_persistence TEMPORARY
- `GRID` PROVISIONAL_CROSSING — ↗, Δratio +1.04, Δmom +1.67 (landed mom 100.98, only 0.98 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

### Diagonal — discontinuous

**LEADING->LAGGING** — discontinuous regime change — investigate

- `VDE` PROVISIONAL_CROSSING — ↙, Δratio -1.80, Δmom -5.27 (landed ratio 99.48, mom 96.23, only 0.52/3.77 past boundary — whipsaw watch); quadrant_persistence TEMPORARY

> Read: Two clean flows. Outbound — the energy break resolved top-down (COMT confirmed LEADING->IMPROVING on Δratio -13.95, XLE confirmed LEADING->WEAKENING, VDE provisional diagonal LEADING->LAGGING) plus the failed-recovery lane (EWZ/BCD/FXI confirmed IMPROVING->LAGGING). Inbound — five WEAKENING->LEADING re-accelerations, the week's real signal: CIBR confirmed on +12.8-velocity, XTN confirmed; JETS/IYT/VBR all provisional inside 0.54 of the line; plus confirmed LAGGING->WEAKENING squeezes VOT/CLOU and provisional LAGGING->IMPROVING recoveries PBW/GRID. Last week's six provisionals resolved — DBC held IMPROVING, XLI/IYF held, IWD whipsawed back to WEAKENING, FCG/IEO stayed down. This week's seven — JETS/IYT/VBR/DIA/PBW/GRID/VDE — get their verdict on next week's print.

## 6. Velocity Analysis

Fastest movers (top 10 by |velocity_1w|):

| Ticker | Quadrant | Vel 1w | Dir | Heading | Persist | RS-Mom |
|---|---|---|---|---|---|---|
| COMT | IMPROVING | 18.2 | ACCELERATING | ↙ | TEMPORARY | 100.52 |
| USO | LEADING | 14.9 | ACCELERATING | ↙ | CONFIRMED | 113.25 |
| FTGC | LAGGING | 13.1 | DECELERATING | ↙ | PENDING | 88.57 |
| CIBR | LEADING | 12.8 | ACCELERATING | ↗ | TEMPORARY | 104.40 |
| XAR | LAGGING | 11.8 | ACCELERATING | ↗ | CONFIRMED | 98.25 |
| EWZ | LAGGING | 10.3 | ACCELERATING | ↙ | TEMPORARY | 94.73 |
| CORN | LAGGING | 8.3 | DECELERATING | ↙ | PENDING | 89.82 |
| XOP | LAGGING | 8.2 | DECELERATING | ↙ | PENDING | 87.79 |
| TAN | IMPROVING | 8.2 | ACCELERATING | ↗ | CONFIRMED | 115.03 |
| QCLN | IMPROVING | 7.9 | ACCELERATING | ↗ | CONFIRMED | 115.22 |

Dead money (velocity < 1.0): `EWC` 0.22, `VTV` 0.23, `VGK` 0.33, `XLU` 0.35, `DIA` 0.48, `EFA` 0.54, `HERO` 0.55, `VIG` 0.56, `XLB` 0.58, `CPER` 0.61, `XME` 0.66, `VBR` 0.69, `TLT` 0.70, `VOE` 0.75, `XLV` 0.75, `XRT` 0.75, `VHT` 0.77, `XLP` 0.79, `JNK` 0.82, `HYG` 0.86, `SCHD` 0.90, `SLX` 0.92, `SMOG` 0.92, `INDA` 0.97, `IWD` 0.97

> Read: The polarity split clean: the ↙ sell-side is energy wreckage plus one new distressed print — COMT +18.2, USO +14.9 accelerating at mom 113.3 (down from 127.3), FTGC +13.1, CORN/XOP decelerating — and EWZ +10.3 accelerating deeper into LAGGING. The inbound side is real re-acceleration for the first time in weeks — CIBR +12.8 ↗ into LEADING, TAN/QCLN ↗ confirmed — while XAR +11.8 ↗ off the LAGGING floor remains squeeze flow (sell into it, not a buy). Dead money exploded 12→25 — nearly the whole defensive/value spine (TLT/XLU/XLP/HYG/JNK/SGOV/VTV/VIG/XLV/VHT/DIA/EFA) frozen while the tape resolves around it.

## 7. Structural Laggards

Top 10 LAGGING by lag-weeks:

| Ticker | RS-Ratio | RS-Mom | Vel 1w | Lag wks | Consist % |
|---|---|---|---|---|---|
| EEM | 90.61 | 92.32 | 1.8 | 12 | 0.0 |
| EWY | 79.46 | 85.76 | 3.8 | 12 | 0.0 |
| IAI | 93.72 | 89.76 | 1.6 | 12 | 0.0 |
| IWM | 97.58 | 95.88 | 1.7 | 12 | 0.0 |
| KRE | 91.19 | 89.67 | 4.4 | 12 | 0.0 |
| QQQ | 97.68 | 99.77 | 1.8 | 12 | 0.0 |
| SMH | 84.27 | 87.32 | 3.3 | 12 | 0.0 |
| VBK | 99.89 | 98.59 | 4.6 | 12 | 0.0 |
| XAR | 97.92 | 98.25 | 11.8 | 12 | 0.0 |
| AWAY | 92.55 | 80.21 | 3.9 | 11 | 0.0 |

> Read: 47 LAGGING — highest since mid-October — in four buckets: the ten 12-week structurals (cap-weighted growth/semis QQQ/SMH/IWM/VBK plus XLK/IWF, EM-Asia EEM/EWY, financials IAI/KRE, aerospace XAR); the completed metals liquidation (thirteen names, GLD through REMX); energy's discards now ten deep after BCD/VDE landed; and the broad EM/international tail (EWZ/FXI confirmed in this week, EFA/EWA/EWC/EWJ/VGK/VXUS). The live tell held: the ↗ growth cohort kept its heading a second week — QQQ/SMH/XLK/IWF/IWM/VBK/XAR all still up-right — and VOT/CLOU converted to WEAKENING; the counter-trend bid in the market's biggest funding pool is now a two-week trend, one confirmed LAGGING->IMPROVING crossing away from naming the successor.

## 8. Actionable Portfolio Tilts

- **Overweight** (17): `CIBR`, `HERO`, `IHI`, `ITB`, `IYR`, `IYT`, `PBW`, `QCLN`, `SCHH`, `TAN`, `UNG`, `VBR`, `VHT`, `VIG`, `XLV`, `XLY`, `XTN`
- **Hold-but-trim** — decelerating leaders (1): `JETS`
- **Reduce** — weakening (11): `CANE`, `CLOU`, `IBB`, `IWD`, `VOT`, `XBI`, `XLE`, `XLF`, `XLI`, `XPH`, `XSW`
- **Avoid** — structural laggards (16): `AWAY`, `DIA`, `EEM`, `EWY`, `IAI`, `IWM`, `KRE`, `QQQ`, `REMX`, `SLX`, `SMH`, `VBK`, `VGK`, `VXUS`, `XAR`, `XLK`
- **Watch** — improving, RS-mom ≥ 110 but RS-ratio < 100 (1): `ICLN`

**Net call:** The energy exit list resolved itself — XLE/VDE/COMT all broke; only SOYB remains of the streak names (trailing stop) and USO's +14.9 ↙ is still a distribution print, not a hold. Rotate toward what confirmed: healthcare is the new spine (VHT/XLV 12/12 and IHI 9/12, all ↗), the clean-energy cluster earns a full sleeve (TAN/QCLN, PBW on its fresh crossing, ICLN on watch), and CIBR's confirmed re-acceleration is the first growth-tilt add since October. The defensive core (TLT/XLU/XLP/HYG/JNK/SGOV) stays hold-don't-add — a second ↙ week and a 25-name dead-money pile say the bid is stalling. Trigger: TLT or XLU losing LEADING → rotate to SGOV/cash; a confirmed LAGGING->IMPROVING crossing in the ↗ cohort (QQQ/SMH/XLK/IWM) next week graduates the successor regime from watch to allocation.

## 9. Data Caveats

- `consistency_score` = lead_weeks_3m / lookback (12) — share of the window spent in LEADING. lead+lag < lookback is normal (IMPROVING/WEAKENING weeks are uncounted); it is NOT insufficient history.
- Minimal extreme-quadrant history (lead+lag ≤ 2 — score can't distinguish "new to universe" from "always middling"): `CIBR` (1/0), `DBB` (0/2), `EWA` (0/2), `GLD` (0/2)
- `angle_deg` convention is not defined in the prompt; do not infer rotation direction from it alone — use quadrant + `heading` (or, on legacy payloads without a prior file, quadrant + velocity_direction).
- `crossing_status` = geometric deadband on the actually-crossed axis (ratio for L<->I & W<->L; momentum for L<->W & I<->L; diagonals both) — PROVISIONAL_CROSSING within 1.0 pt of 100, CONFIRMED beyond; whipsaw-verdict needs a second week. `quadrant_persistence` = consecutive weeks occupying the current quadrant (TEMPORARY/PENDING/CONFIRMED) — occupancy duration only, NOT crossing validity; `heading` FLAT reserved for |Δ|<0.05 on both axes (0 occurrences this week).
- Tilt buckets are rule-generated; review before acting.
