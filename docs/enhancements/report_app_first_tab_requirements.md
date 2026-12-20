Enhance the weekly combined regime tab in report_app.py to an executive/trader dashboard. 

Here is a comprehensive brainstorm to transform this into a high-density, actionable financial dashboard, broken down by UI/UX, data visualization, and analytical features.

---

### 1. Layout & Information Architecture
Currently, the parameters take up a massive chunk of vertical real estate, pushing the charts below the fold.

*   **Collapse Parameters into a Sidebar or Top Drawer:** Move the "Parameters" panel into a collapsible left sidebar or a compact top filter bar with inline inputs. This immediately surfaces the data and charts above the fold.
*   **KPI Summary Strip:** Replace the plain `7 row(s)` text with a row of **KPI cards** at the top:
    *   *Total Screened:* 7
    *   *Regime Split:* 6 Acceleration | 1 Deceleration (visual pill badges)
    *   *Avg. Pct Change:* +11.65%
    *   *Total Dollar Volume:* $X.XB
    *   *Top Performer:* ORCL (+23.96%)
*   **Master-Detail Split View:** Clicking a row in the table (or a bar in the chart) should open a right-hand detail card showing a mini sparkline, key stats, and the raw numbers for that ticker without leaving the page.

### 2. Table Enhancements
The table is clean, but raw numbers and repeated dates make it hard to scan quickly.

*   **Color-Coded Regimes & Values:** 
    *   Add green/red badges for `volume_regime` (`Acceleration` = green/amber, `Deceleration` = red/blue).
    *   Apply conditional formatting (green/red heatmap bars) to `pct_change` and `rvol`.
*   **Format Numbers for Humans:** 
    *   Convert `19150918425` to `$19.15B` (keep exact numbers in a tooltip).
    *   Round volume to `1.16B` instead of `115747356`.
    *   Strip `00:00:00` from `week_start` and hide redundant date columns (`latest_week_end` is identical for all rows—move it to a global header: *"Week Ending Dec 18, 2026"*).
*   **Add Sparklines / Micro-Charts:** Include a tiny 30-week trend sparkline column inside the table showing volume or price trajectory.
*   **Interactive Sorting & Filtering:** Allow sorting by any column (currently looks static) and add a quick search/pill filter for regime type.

### 3. Visualization Upgrades (Currently just a single bar chart)
The bottom chart is cut off and lacks context. Replace/augment it with:

*   **Top Bar Chart (Interactive):** Show `RVOL` by Ticker, color-coded by `volume_regime`, with horizontal threshold lines drawn at `1.80` (Acceleration) and `2.50` (Strong Acceleration).
*   **Scatter / Quadrant Plot (High Value):** 
    *   X-axis: `pct_change` (Price Momentum)
    *   Y-axis: `relative_dollar_vol` (Liquidity/Volume Surge)
    *   Bubble size: `latest_dollar_volume`
    *   This instantly separates true breakouts (high price + high dollar volume) from low-liquidity traps.
*   **Volume vs. Average Volume Grouped Bars:** Show `latest_volume` next to `avg_week_volume` for each ticker to visually highlight the surge.
*   **Regime Distribution Donut:** A small chart showing the proportion of Acceleration vs. Deceleration in the filtered universe.

### 4. Analytical & Functional Features
*   **Explain the Metrics Inline:** Add small `?` tooltips next to column headers (`rvol`, `relative_dollar_vol`, `pct_change`) so users don't have to open the "About" accordion every time.
*   **Watchlist / Export Actions:** Add an "Export CSV" button, plus a checkbox column to "Pin to Watchlist" or copy tickers as a comma-separated list.
*   **Anomaly / Alert Callouts:** Automatically highlight the top 1–2 tickers meeting "Strong Acceleration" criteria in a dedicated callout box (e.g., *"SHOP is in Strong Acceleration with 2.81x relative dollar volume"*).

### 5. Visual Polish (Theme & Typography)
*   **Dark Mode / High-Contrast Finance Theme:** A dark slate theme (or clean light theme with subtle borders) with monospace fonts for numeric columns so digits align vertically.
*   **Fix the Cut-off Chart:** Ensure the chart container has fixed height/padding and a clear title, axis labels, and legend.
*   **Global Context Header:** Next to the title "Stock Reports," display the data timestamp (*"Data as of 2026-12-18"*), lookback window (*"30W"*), and active filter summary (*"Liquidity Top 50"*).