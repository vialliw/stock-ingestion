# RRA Portfolio Backtest — 130/30 RRG rules book

Generated: 2026-12-19T14:22:24 · rules version `cal-1.0` · calibrated_through: 2026-11-27

## Methodology

- Weekly Friday-close rebalance over the dated RRA report weeks; signal = same-bar close (lookahead-free, mildly optimistic vs Monday execution).
- 10 long seats × 10% base + 0.6%×#shorts each (proceeds-funded: long gross = 100% + short gross); 5 short seats × 6%.
- Long entry: `rs_ratio` cross ≥100 (+momentum-cross alt); exits: ratio <100 / heading ↙ / rank decay 1w. Shorts mirror.
- Rank score = 0.0·velocity + 1.0·consistency; incumbent hysteresis δ = 0.0; one name per ETF family per book, family never both sides.
- Unfilled long seats park in SPY (SGOV when bearish: SPY < 20w SMA; SGOV pre-IPO weeks fall back to SPY).
- Costs (IBKR Pro Fixed): $0.005/sh min $1.0 cap 1% of trade + 5.0 bps slippage + 50.0 bps/yr short borrow. Headline = net-of-cost.
- Universe: 99 ETFs (the dashboard preset); Close = adjusted total-return from `weekly_close`.

## Headline stats (net of costs)

| Series | Cum | Ann | Vol | Sharpe | MaxDD | Hit vs SPY | Turnover/rebal | Cost drag |
|---|---|---|---|---|---|---|---|---|
| RRA-130/30 (net) | -11.2% | -18.0% | 6.5% | -2.25 | -12.5% | 39% | 153.0% | $2,996 |
| RRA-130/30 (gross) | -5.7% | -9.3% | 6.5% | -1.47 | -8.4% | 45% | — | — |
| SPY 100% | -1.1% | -1.8% | 18.0% | -0.01 | -11.4% | 0% | — | — |

~31 weekly intervals — illustrative; parameters per the rules file version above (seed until T2 calibration, calibrated thereafter).

## Weekly book

| Date | Longs | Shorts | Park | Ret (net) | SPY | NAV net |
|---|---|---|---|---|---|---|
| 2026-05-15 | CANE,CIBR,CLOU,PBW | EWC,EWZ,IWD,IYT,NANR | SGOV 78% | 1.34% | 0.88% | 99,899 |
| 2026-05-22 | IWF | IFRA,IWM,SCHH | SGOV 106% | 0.17% | 1.45% | 101,147 |
| 2026-05-29 | ARKK,XSW | AMLP,EEM,SMOG,VDE,CANE | SGOV 104% | -1.42% | -2.50% | 101,257 |
| 2026-06-05 | — | ARKK,BATT,FCG,GRID,SLX | SGOV 130% | -0.62% | 0.57% | 99,748 |
| 2026-06-12 | GRID,EEM,IWM,XTN,SLX | BCD,IEO,XES | SGOV 59% | 1.06% | 0.93% | 99,022 |
| 2026-06-19 | GRID,EEM,IWM,IYT,KRE,JETS | XSW,IWF,COMT | SGOV 47% | 1.20% | -2.38% | 100,007 |
| 2026-06-26 | GRID,EEM,IWM,EWJ,IWD,VBR,VXUS,XTN,JETS,VOT | TAN,USO | — | 0.01% | 2.17% | 101,099 |
| 2026-07-03 | GRID,IWM,EEM,XSW,XTN,ARKK,AWAY,XBI,XPH | ICLN,LIT | SGOV 11% | 0.51% | 1.37% | 101,009 |
| 2026-07-10 | IWM,XSW,XTN,ARKK,EEM,IBB | GRID,SLX | SGOV 45% | -1.29% | -1.54% | 101,446 |
| 2026-07-17 | XSW,ARKK | PBW | SGOV 85% | -0.64% | -0.59% | 100,079 |
| 2026-07-24 | XSW,WEAT,IAI,IYF,KBWP,VHT,VTV | AWAY,EEM,QCLN,VBK,ARKK | SGOV 39% | -0.37% | 1.10% | 99,334 |
| 2026-07-31 | XSW,AWAY,WEAT,IAI,IEO,IYF,KBWP,DIA,IBB,SCHH | XTN | — | 1.51% | 3.51% | 98,863 |
| 2026-08-07 | AWAY,IAI,IYF,KBWP,IWD,VIG,CPER,EWJ,XLI | EWY,QQQ | SGOV 11% | -0.01% | 0.40% | 100,261 |
| 2026-08-14 | AWAY,VOT,IAI,XTN,CPER,IHI,VBR,VGK,VTV,XAR | — | — | -1.51% | -1.37% | 100,145 |
| 2026-08-21 | AWAY,VOT,IAI,IWM,ARKK,CANE,COPX,EFA,HERO,ITB | — | — | -0.75% | 0.47% | 98,538 |
| 2026-08-28 | AWAY,VOT,EWA,EWC,GDX,NANR,SCHD,VXUS,XLB,AMLP | CPER,SMH | — | -0.72% | 0.11% | 97,679 |
| 2026-09-04 | AWAY,CPER,CORN,IEO,FCG,FTGC | XAR,XLK | SPY 45% | -0.83% | -0.77% | 96,839 |
| 2026-09-11 | AMLP,EWZ,PALL,VDE,WEAT,XOP,BCD,USO | CPER,IWM,IYT,JETS,VOT | SPY 26% | -1.41% | -0.09% | 95,896 |
| 2026-09-18 | BCD,FCG | XLB,VBR,VIG,XRT | SPY 99% | 0.64% | 1.27% | 94,411 |
| 2026-09-25 | COMT | EWA,VXUS,DIA,VOE,AWAY | SPY 117% | -0.10% | -0.22% | 94,947 |
| 2026-10-02 | XLK,PLTM,USO | EWC,IHI,SCHD,KBWP,VTV | SPY 91% | 0.37% | 1.16% | 94,770 |
| 2026-10-09 | CPER,FXI,IWF | EWJ,XPH,XBI | SPY 83% | -1.87% | -1.97% | 95,042 |
| 2026-10-16 | SCHD,SLX | — | SPY 80% | -0.36% | -0.43% | 93,221 |
| 2026-10-23 | EWJ,IHI,IWD | WEAT | SPY 74% | -0.44% | -0.56% | 92,848 |
| 2026-10-30 | IHI,VTV,KBWP,EWC,VIG,VOE,XLP | CORN | SGOV 32% | -0.15% | -2.70% | 92,335 |
| 2026-11-06 | XBI,XLB,XLY | EWZ,CPER | SGOV 78% | 0.25% | 2.59% | 92,103 |
| 2026-11-13 | XLF,XRT,INDA,VNM | — | SGOV 60% | -1.36% | -8.56% | 92,276 |
| 2026-11-20 | CORN,IYF,ITB,VBR,HYG,TLT,UNG,XLU,IYR | CLOU,ARKK,GDX | SGOV 12% | 0.49% | 5.58% | 90,902 |
| 2026-11-27 | KBWP,DIA,IYR,XLC | XBI,EWC,NANR | SGOV 71% | -0.97% | -0.03% | 91,216 |
| 2026-12-04 | IWD,XBI,IFRA,IYT,JETS | VNM,BCD,FCG | SGOV 59% | -1.35% | -3.13% | 90,245 |
| 2026-12-11 | XPH,XLI,XTN | IYF,FTGC,IEO | SGOV 83% | -0.14% | 3.13% | 88,943 |
| 2026-12-18 | CLOU,CIBR,IYT,JETS,VOT | VDE,COMT | SGOV 56% |  |  | 88,740 |

## Caveats

- Backtest over adjusted closes; no dividends/corporate-action friction beyond the adjustment already in `weekly_close`.
- Parameters come from the rules file shown above — seed defaults were refit by the RRG-PORT-T2 calibration on the Jan-2026+ computed series (see portfolio_calibration.md).
- Short-borrow 50 bps assumes general-collateral liquidity; HTB risk disclosed, not modeled.
- Flags: family_conflict_dropped_short:CORN
