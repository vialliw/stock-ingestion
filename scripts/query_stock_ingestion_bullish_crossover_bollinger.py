import json
import pyarrow.flight as flight

client = flight.FlightClient("grpc://127.0.0.1:8815")


def query_flight(sql: str):
    payload = json.dumps({"sql": sql}).encode("utf-8")
    ticket = flight.Ticket(payload)
    reader = client.do_get(ticket)
    return reader.read_all().to_pandas()


sql_text = """
WITH daily_clean AS (
    SELECT
        CAST("Date" AS DATE) AS trade_date,
        "Ticker" AS ticker,
        CAST("Open" AS DOUBLE) AS open_px,
        CAST("High" AS DOUBLE) AS high_px,
        CAST("Low" AS DOUBLE) AS low_px,
        CAST("Close" AS DOUBLE) AS close_px
    FROM daily_close
    WHERE CAST("Date" AS DATE) <= CURRENT_DATE
),
weekly_bars AS (
    SELECT
        ticker,
        date_trunc('week', trade_date) AS week_start,
        MAX(trade_date) AS last_trade_date,
        -- First Open and last Close within each week
        arg_min(open_px, trade_date) AS week_open,
        MAX(high_px) AS week_high,
        MIN(low_px) AS week_low,
        arg_max(close_px, trade_date) AS week_close
    FROM daily_clean
    GROUP BY ticker, date_trunc('week', trade_date)
),
weekly_bb AS (
    SELECT
        ticker,
        week_start,
        last_trade_date,
        week_open,
        week_high,
        week_low,
        week_close,
        AVG(week_close) OVER (
            PARTITION BY ticker
            ORDER BY week_start
            ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
        ) AS mid_band,
        STDDEV_SAMP(week_close) OVER (
            PARTITION BY ticker
            ORDER BY week_start
            ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
        ) AS std_20,
        LAG(week_close) OVER (
            PARTITION BY ticker
            ORDER BY week_start
        ) AS prev_week_close
    FROM weekly_bars
),
weekly_signals AS (
    SELECT
        ticker,
        week_start,
        last_trade_date,
        week_open,
        week_high,
        week_low,
        week_close,
        mid_band,
        mid_band + 2.0 * std_20 AS upper_band,
        mid_band - 2.0 * std_20 AS lower_band,
        LAG(mid_band - 2.0 * std_20) OVER (
            PARTITION BY ticker
            ORDER BY week_start
        ) AS prev_lower_band,
        prev_week_close,
        COUNT(*) OVER (
            PARTITION BY ticker
            ORDER BY week_start
            ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
        ) AS n_weeks
    FROM weekly_bb
),
weekly_ranked AS (
    SELECT
        *,
        MAX(week_start) OVER (PARTITION BY ticker) AS latest_week_start
    FROM weekly_signals
)
SELECT
    ticker,
    week_start,
    last_trade_date,
    ROUND(week_open, 4) AS week_open,
    ROUND(week_high, 4) AS week_high,
    ROUND(week_low, 4) AS week_low,
    ROUND(week_close, 4) AS week_close,
    ROUND(lower_band, 4) AS lower_band,
    ROUND(mid_band, 4) AS mid_band
FROM weekly_ranked
WHERE n_weeks >= 20
  -- Latest available week per ticker (reflects run date / latest trading day)
  AND week_start = latest_week_start
  -- Bullish weekly candle
  AND week_close > week_open
  -- Reversal crossover above lower Bollinger Band (was at/below prior lower band, now closed above lower band)
  AND prev_week_close <= prev_lower_band
  AND week_close > lower_band
ORDER BY ticker;
"""

df = query_flight(sql_text)
print(df)