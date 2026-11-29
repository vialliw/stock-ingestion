# RRA Portfolio Backtest — 130/30 RRG rules book

Generated: 2026-11-29T23:34:53 · rules version `seed-0.1` · calibrated_through: None

## Methodology

- Weekly Friday-close rebalance over the dated RRA report weeks; signal = same-bar close (lookahead-free, mildly optimistic vs Monday execution).
- 10 long seats × 10% base + 0.6%×#shorts each (proceeds-funded: long gross = 100% + short gross); 5 short seats × 6%.
- Long entry: `rs_ratio` cross ≥100; exits: ratio <100 / heading ↙ / rank decay 2w. Shorts mirror.
- Rank score = 1.0·velocity + 0.0·consistency; incumbent hysteresis δ = 0.5; one name per ETF family per book, family never both sides.
- Unfilled long seats park in SPY (SGOV when bearish: SPY < 30w SMA).
- Costs (IBKR Pro Fixed): $0.005/sh min $1.0 cap 1% of trade + 5.0 bps slippage + 50.0 bps/yr short borrow. Headline = net-of-cost.
- Universe: 99 ETFs (the dashboard preset); Close = adjusted total-return from `weekly_close`.

## Headline stats (net of costs)

| Series | Cum | Ann | Vol | Sharpe | MaxDD | Hit vs SPY | Turnover/rebal | Cost drag |
|---|---|---|---|---|---|---|---|---|
| RRA-130/30 (net) | -21.9% | -36.8% | 13.2% | -3.09 | -25.2% | 32% | 109.1% | $1,998 |
| RRA-130/30 (gross) | -18.5% | -31.6% | 13.2% | -2.79 | -22.2% | 32% | — | — |
| SPY 100% | -1.0% | -1.8% | 18.0% | -0.01 | -11.4% | 0% | — | — |

~28 weekly intervals — illustrative; seed (uncalibrated) parameters until T2 calibration lands.

## Weekly book

| Date | Longs | Shorts | Park | Ret (net) | SPY | NAV net |
|---|---|---|---|---|---|---|
| 2026-05-15 | CLOU,CIBR,CANE | EWZ,NANR,XLB,EWA,XTN | SPY 91% | 1.57% | 0.88% | 99,904 |
| 2026-05-22 | CIBR,CLOU,IWF | EWZ,EWA,XLB,NANR,IFRA | SPY 91% | 2.95% | 1.45% | 101,432 |
| 2026-05-29 | CIBR,XSW,CLOU,ARKK,IWF | EWZ,EWA,XLB,IFRA,VDE | SPY 65% | -4.13% | -2.50% | 104,382 |
| 2026-06-05 | CIBR,XSW,CLOU | REMX,EWA,WEAT,GRID,FCG | SPY 91% | -1.35% | 0.57% | 100,004 |
| 2026-06-12 | XTN,CIBR,SLX,GRID,EEM,CLOU,XSW,IWM | WEAT,XOP,BCD,IEO,REMX | SPY 26% | 0.10% | 0.93% | 98,557 |
| 2026-06-19 | JETS,XTN,KRE,EEM,IWM,SLX,GRID | COMT,WEAT,XOP,IEO,XSW | SPY 39% | -0.86% | -2.38% | 98,588 |
| 2026-06-26 | JETS,XTN,XPH,XBI,KRE,EEM,EWJ,IWM,SLX,VXUS | USO,COMT,XOP,WEAT,TAN | — | 0.19% | 2.17% | 97,653 |
| 2026-07-03 | JETS,XTN,XBI,XPH,SLX,AWAY,ARKK,KRE,XSW,EWJ | USO,COMT,XOP,TAN,LIT | — | -0.41% | 1.37% | 97,778 |
| 2026-07-10 | JETS,XPH,XSW,XBI,XTN,AWAY,ARKK,KRE | USO,XOP,COMT,LIT,SLX | SPY 26% | -3.28% | -1.54% | 97,329 |
| 2026-07-17 | XSW,JETS,ARKK,XPH,XBI,AWAY | LIT,PBW,USO,XOP,SLX | SPY 52% | -3.10% | -0.59% | 94,092 |
| 2026-07-24 | WEAT,XSW,KBWP,XLV,VTV,XLF,IAI,XPH | QCLN,ARKK,LIT,AWAY,EEM | SPY 26% | -0.17% | 1.10% | 91,058 |
| 2026-07-31 | IEO,AMLP,WEAT,XLV,SCHD,KBWP,XSW,VTV,XLF,VOE | QCLN,ARKK,XTN,EEM | — | -0.49% | 3.51% | 90,832 |
| 2026-08-07 | IEO,AMLP,XLV,SCHD,EWJ,VTV,VOE,KBWP,CPER,XLI | QCLN,EWY,QQQ,XTN | — | 1.75% | 0.40% | 90,323 |
| 2026-08-14 | XAR,IHI,XLV,IEO,EWJ,EFA,AMLP,SCHD,KBWP,XLI | EWY,QQQ | — | -0.24% | -1.37% | 91,843 |
| 2026-08-21 | COPX,IHI,ITB,NANR,ARKK,XAR,XLV,HERO,EFA,XRT | — | — | -1.59% | 0.47% | 91,534 |
| 2026-08-28 | GDX,ITB,IHI,NANR,XOP,COPX,VDE,WEAT,XLB,EWA | SMH,CPER | — | -1.39% | 0.11% | 89,990 |
| 2026-09-04 | GDX,ITB,CORN,XOP,NANR,XLB,VDE,EWA,COPX,IHI | XAR,XLK,SMH | — | -1.96% | -0.77% | 88,698 |
| 2026-09-11 | GDX,EWZ,PALL,USO,CORN,XOP,COMT,VDE,NANR,EWA | JETS,XAR,XLK,IYT,VOT | — | -1.55% | -0.09% | 86,886 |
| 2026-09-18 | USO,GDX,COMT,EWZ,PALL,CORN,XOP | JETS,XAR,IYT,XRT,VOT | SPY 39% | -1.95% | 1.27% | 85,487 |
| 2026-09-25 | USO,COMT,CORN,XOP,GDX,EWZ | JETS,AWAY,XRT,KRE,XAR | SPY 52% | -0.37% | -0.22% | 83,783 |
| 2026-10-02 | USO,COMT,XOP,CORN,PLTM,XLK | JETS,AWAY,XRT,KRE,IYF | SPY 52% | 0.78% | 1.16% | 83,430 |
| 2026-10-09 | USO,COMT,XOP,CORN,FXI,XLK,CPER | XBI,XPH,JETS,AWAY,KRE | SPY 39% | 0.63% | -1.97% | 84,029 |
| 2026-10-16 | USO,COMT,XOP,FXI,SLX,CPER,SCHD | XBI,XPH,JETS,AWAY | SPY 37% | -0.30% | -0.43% | 84,517 |
| 2026-10-23 | USO,SLX,XOP,COMT,IHI,SCHD,EWJ,IWD | WEAT,XBI,XPH,JETS | SPY 25% | -0.92% | -0.56% | 84,206 |
| 2026-10-30 | IHI,XLP,KBWP,VIG,IWD,VOE,EWC | WEAT | SPY 32% | -0.66% | -2.70% | 83,348 |
| 2026-11-06 | XBI,XLY,XLB,KBWP,XLP,VIG,VOE,EWC | WEAT,EWZ,CPER | SGOV 24% | 1.56% | 2.59% | 82,730 |
| 2026-11-13 | VNM,XLY,INDA,XBI,XRT,XLF,XLB | EWZ,WEAT,CPER | SPY 35% | -5.75% | -8.56% | 83,930 |
| 2026-11-20 | UNG,INDA,XLU,SCHH,TLT,VNM,ITB,HYG,CORN,XRT | GDX,CLOU,EWZ,ARKK | — | -1.12% | 5.58% | 78,995 |
| 2026-11-27 | UNG,XLU,SCHH,INDA,TLT,HYG,ITB,XLC,DIA | GDX,ARKK,NANR,CLOU,EWZ | SGOV 13% |  |  | 78,052 |

## Caveats

- Backtest over adjusted closes; no dividends/corporate-action friction beyond the adjustment already in `weekly_close`.
- Seed parameters are the design defaults — calibration (RRG-PORT-T2) refits on the Jan-2026+ computed series.
- Short-borrow 50 bps assumes general-collateral liquidity; HTB risk disclosed, not modeled.
- Flags: none
