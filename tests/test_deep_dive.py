"""Tests for src/deep_dive.py — the Lightweight Charts Deep Dive backend.

Coverage per the LC-T1 contract:

* In-memory DuckDB golden tests for daily/weekly/monthly SQL semantics,
  including the nominal-Friday week key, calendar month-end key and
  partial-period ordering.
* Hand-computed golden tests for WMA / PPO / Bollinger / ATR.
* Payload JSON-serialization tests (required keys, toggles, no NaN).
* Validation tests (symbol token, timeframe whitelist, ISO dates,
  positive parameters, injection safety).
"""

import datetime as dt
import json
import math
import re

import duckdb
import numpy as np
import pandas as pd
import pytest

import src.deep_dive as dd


# ---------------------------------------------------------------------------
# Fixtures — in-memory DuckDB with the real daily_close schema.
# ---------------------------------------------------------------------------

_DAILY_ROWS = [
    # 2026-01-05 (Mon) .. 2026-01-09 (Fri): full ISO week -> key 2026-01-09
    ("2026-01-05", "TEST", 10.0, 11.0, 9.0, 10.5, 100.0, 99.0),
    ("2026-01-07", "TEST", 10.5, 12.0, 10.0, 11.5, 120.0, 99.0),
    ("2026-01-09", "TEST", 11.5, 11.9, 11.0, 11.2, 80.0, 99.0),
    # 2026-01-12 (Mon): short week -> nominal-Friday key 2026-01-16
    ("2026-01-12", "TEST", 11.2, 11.4, 10.9, 11.0, 90.0, 99.0),
    # 2026-02-02 (Mon): new month
    ("2026-02-02", "TEST", 11.0, 11.5, 10.8, 11.4, 110.0, 99.0),
    # Distractor ticker — must never leak into TEST results.
    ("2026-01-06", "OTHER", 1.0, 2.0, 0.5, 1.5, 999.0, 1.5),
]


@pytest.fixture()
def duck():
    con = duckdb.connect()
    con.execute(
        """
        CREATE TABLE daily_close (
            Date DATE NOT NULL,
            Ticker VARCHAR NOT NULL,
            Open DOUBLE,
            High DOUBLE,
            Low DOUBLE,
            Close DOUBLE,
            Volume DOUBLE,
            RawClose DOUBLE,
            PRIMARY KEY (Date, Ticker)
        )
        """
    )
    con.executemany(
        "INSERT INTO daily_close VALUES (?,?,?,?,?,?,?,?)", _DAILY_ROWS
    )

    def fetch(sql: str) -> pd.DataFrame:
        return con.execute(sql).fetchdf()

    yield con, fetch
    con.close()


def _ohlcv_frame(closes, opens=None, highs=None, lows=None, volumes=None):
    """Build a synthetic OHLCV frame on consecutive business days."""
    n = len(closes)
    dates = pd.bdate_range("2026-01-05", periods=n)
    if opens is None:
        opens = closes
    if highs is None:
        highs = [c + 1.0 for c in closes]
    if lows is None:
        lows = [c - 1.0 for c in closes]
    if volumes is None:
        volumes = [100.0] * n
    return pd.DataFrame(
        {
            "Date": dates,
            "Ticker": ["TEST"] * n,
            "Open": opens,
            "High": highs,
            "Low": lows,
            "Close": closes,
            "Volume": volumes,
        }
    )


# ---------------------------------------------------------------------------
# SQL generation — golden strings, whitelist branching, injection safety.
# ---------------------------------------------------------------------------


class TestBuildOhlcvSql:
    def test_daily_sql_exact_shape(self):
        sql = dd.build_ohlcv_sql("AAPL", "daily", "2026-01-01", "2026-03-31")
        assert sql == (
            "SELECT Date, Ticker, Open, High, Low, Close, Volume\n"
            "FROM daily_close\n"
            "WHERE Ticker = 'AAPL' AND Date >= DATE '2026-01-01' "
            "AND Date <= DATE '2026-03-31'\n"
            "ORDER BY Date ASC"
        )

    def test_weekly_sql_uses_nominal_friday_key(self):
        sql = dd.build_ohlcv_sql("TEST", "weekly", "2026-01-01", "2026-12-31")
        assert "date_trunc('week', Date)::DATE + 4" in sql
        assert "arg_min(Open, Date) AS Open" in sql
        assert "arg_max(Close, Date) AS Close" in sql
        assert "max(High) AS High" in sql
        assert "min(Low) AS Low" in sql
        assert "sum(Volume) AS Volume" in sql
        assert sql.endswith("ORDER BY Date ASC")

    def test_monthly_sql_uses_calendar_month_end(self):
        sql = dd.build_ohlcv_sql("TEST", "monthly", "2026-01-01", "2026-12-31")
        assert "last_day(Date) AS Date" in sql
        assert "arg_min(Open, Date) AS Open" in sql
        assert "arg_max(Close, Date) AS Close" in sql

    def test_no_rawclose_anywhere(self):
        for tf in dd.TIMEFRAMES:
            sql = dd.build_ohlcv_sql("TEST", tf, "2026-01-01", "2026-12-31")
            assert "RawClose" not in sql

    def test_symbol_normalized_and_embedded_quoted(self):
        sql = dd.build_ohlcv_sql(" aapl ", "daily", "2026-01-01", "2026-02-01")
        assert "Ticker = 'AAPL'" in sql

    @pytest.mark.parametrize(
        "bad",
        [
            "AAPL' OR '1'='1",
            "AAPL; DROP TABLE daily_close",
            "AAPL UNION SELECT",
            "AAPL'--",
            "A'APL",
            "AAPL\nDELETE",
            "",
            "   ",
            "TICKER WITH SPACE",
            "A" * 21,
        ],
    )
    def test_symbol_injection_rejected(self, bad):
        with pytest.raises(ValueError):
            dd.build_ohlcv_sql(bad, "daily", "2026-01-01", "2026-02-01")

    @pytest.mark.parametrize("ok", ["AAPL", "BRK.B", "RDS-A", "^GSPC", "EURUSD=X", "AVB_1"])
    def test_symbol_real_world_tokens_accepted(self, ok):
        sql = dd.build_ohlcv_sql(ok, "daily", "2026-01-01", "2026-02-01")
        assert "Ticker = '%s'" % ok in sql

    @pytest.mark.parametrize("bad", ["yearly", "minute", "weekly' --", "1", ""])
    def test_timeframe_whitelist_rejects(self, bad):
        with pytest.raises(ValueError):
            dd.build_ohlcv_sql("AAPL", bad, "2026-01-01", "2026-02-01")

    def test_timeframe_case_insensitive(self):
        sql = dd.build_ohlcv_sql("AAPL", "WEEKLY", "2026-01-01", "2026-02-01")
        assert "date_trunc('week'" in sql

    @pytest.mark.parametrize(
        "bad",
        ["2026-1-5", "01/02/2026", "2026-13-01", "2026-02-30",
         "2026-01-05 00:00:00", "yesterday", "20260105"],
    )
    def test_date_must_be_real_iso(self, bad):
        with pytest.raises(ValueError):
            dd.build_ohlcv_sql("AAPL", "daily", bad, "2026-02-01")

    def test_date_objects_accepted(self):
        sql = dd.build_ohlcv_sql(
            "AAPL", "daily", dt.date(2026, 1, 1), pd.Timestamp("2026-02-01")
        )
        assert "DATE '2026-01-01'" in sql and "DATE '2026-02-01'" in sql

    def test_start_after_end_rejected(self):
        with pytest.raises(ValueError):
            dd.build_ohlcv_sql("AAPL", "daily", "2026-03-01", "2026-01-01")


# ---------------------------------------------------------------------------
# load_ohlcv against real DuckDB — golden aggregation semantics.
# ---------------------------------------------------------------------------


class TestLoadOhlcvSqlSemantics:
    def test_daily_rows_ordered_and_filtered(self, duck):
        _, fetch = duck
        df = dd.load_ohlcv("TEST", "daily", "2026-01-06", "2026-01-12", fetch)
        assert list(df["Date"].dt.strftime("%Y-%m-%d")) == [
            "2026-01-07",
            "2026-01-09",
            "2026-01-12",
        ]
        assert list(df.columns) == dd.OHLCV_COLUMNS
        assert (df["Ticker"] == "TEST").all()

    def test_weekly_golden_aggregation(self, duck):
        _, fetch = duck
        df = dd.load_ohlcv("TEST", "weekly", "2026-01-01", "2026-12-31", fetch)
        assert list(df["Date"].dt.strftime("%Y-%m-%d")) == [
            "2026-01-09",  # nominal Friday of the full ISO week
            "2026-01-16",  # nominal Friday of the 1-day partial week
            "2026-02-06",
        ]
        first = df.iloc[0]
        assert first["Open"] == pytest.approx(10.0)   # Mon open
        assert first["Close"] == pytest.approx(11.2)  # Fri close
        assert first["High"] == pytest.approx(12.0)
        assert first["Low"] == pytest.approx(9.0)
        assert first["Volume"] == pytest.approx(300.0)
        second = df.iloc[1]
        assert second["Open"] == pytest.approx(11.2)
        assert second["Close"] == pytest.approx(11.0)
        assert second["Volume"] == pytest.approx(90.0)

    def test_weekly_partial_first_week_when_start_midweek(self, duck):
        _, fetch = duck
        df = dd.load_ohlcv("TEST", "weekly", "2026-01-07", "2026-01-16", fetch)
        assert list(df["Date"].dt.strftime("%Y-%m-%d")) == [
            "2026-01-09",
            "2026-01-16",
        ]
        # Only Wed+Fri rows survive the raw-date filter: Open is the Wed
        # open (arg_min over remaining rows), not the Monday open.
        assert df.iloc[0]["Open"] == pytest.approx(10.5)
        assert df.iloc[0]["Low"] == pytest.approx(10.0)
        assert df.iloc[0]["Volume"] == pytest.approx(200.0)

    def test_monthly_golden_aggregation(self, duck):
        _, fetch = duck
        df = dd.load_ohlcv("TEST", "monthly", "2026-01-01", "2026-12-31", fetch)
        assert list(df["Date"].dt.strftime("%Y-%m-%d")) == [
            "2026-01-31",  # calendar month-end
            "2026-02-28",  # 2026 is not a leap year
        ]
        jan = df.iloc[0]
        assert jan["Open"] == pytest.approx(10.0)
        assert jan["Close"] == pytest.approx(11.0)
        assert jan["High"] == pytest.approx(12.0)
        assert jan["Low"] == pytest.approx(9.0)
        assert jan["Volume"] == pytest.approx(390.0)

    def test_empty_result_returns_contract_frame(self, duck):
        _, fetch = duck
        df = dd.load_ohlcv("TEST", "daily", "2030-01-01", "2030-02-01", fetch)
        assert len(df) == 0
        assert list(df.columns) == dd.OHLCV_COLUMNS

    def test_fetch_none_returns_contract_frame(self):
        df = dd.load_ohlcv("TEST", "daily", "2026-01-01", "2026-02-01", lambda sql: None)
        assert len(df) == 0
        assert list(df.columns) == dd.OHLCV_COLUMNS

    def test_load_normalizes_extra_columns_unsorted_and_dupes(self):
        raw = pd.DataFrame(
            {
                "Date": ["2026-01-09", "2026-01-05", "2026-01-09"],
                "Ticker": ["T", "T", "T"],
                "Open": [1.0, 0.5, 9.9],   # dupe keeps last -> 9.9
                "High": [1.0, 0.5, 9.9],
                "Low": [1.0, 0.5, 9.9],
                "Close": [1.0, 0.5, 9.9],
                "Volume": [1.0, 0.5, 9.9],
                "Extra": ["x", "y", "z"],
            }
        )
        df = dd.load_ohlcv("T", "daily", "2026-01-01", "2026-02-01", lambda sql: raw)
        assert list(df.columns) == dd.OHLCV_COLUMNS
        assert list(df["Date"].dt.strftime("%Y-%m-%d")) == [
            "2026-01-05",
            "2026-01-09",
        ]
        assert df.iloc[1]["Open"] == pytest.approx(9.9)

    def test_non_callable_fetch_rejected(self):
        with pytest.raises(ValueError):
            dd.load_ohlcv("T", "daily", "2026-01-01", "2026-02-01", 42)

    def test_missing_columns_raises(self):
        raw = pd.DataFrame({"Date": ["2026-01-05"], "Close": [1.0]})
        with pytest.raises(ValueError):
            dd.load_ohlcv("T", "daily", "2026-01-01", "2026-02-01", lambda sql: raw)


# ---------------------------------------------------------------------------
# Indicator engine — hand-computed goldens.
# ---------------------------------------------------------------------------


def _ema(values, span):
    """Independent recursive EMA (adjust=False): alpha = 2/(span+1)."""
    alpha = 2.0 / (span + 1.0)
    out = [float(values[0])]
    for v in values[1:]:  # test-only golden recursion
        out.append(alpha * float(v) + (1.0 - alpha) * out[-1])
    return out


class TestIndicators:
    def test_wma_hand_computed(self):
        df = _ohlcv_frame([10.0, 11.0, 12.0, 13.0, 14.0])
        out = dd.add_indicators(df, wma_fast=3)
        wma = out["wma_fast"]
        assert math.isnan(wma.iloc[0]) and math.isnan(wma.iloc[1])
        # weights 1,2,3 (newest heaviest)
        assert wma.iloc[2] == pytest.approx((10 + 22 + 36) / 6)
        assert wma.iloc[3] == pytest.approx((11 + 24 + 39) / 6)
        assert wma.iloc[4] == pytest.approx((12 + 26 + 42) / 6)

    def test_wma_slow_uses_its_own_window(self):
        df = _ohlcv_frame([10.0, 11.0, 12.0, 13.0, 14.0])
        out = dd.add_indicators(df, wma_fast=3, wma_slow=4)
        # window 4, weights 1..4 / 10
        assert out["wma_slow"].iloc[3] == pytest.approx(
            (10 + 22 + 36 + 52) / 10
        )
        assert math.isnan(out["wma_slow"].iloc[2])

    def test_ppo_hand_computed(self):
        closes = [10.0, 11.0, 12.0, 13.0, 14.0, 15.0]
        df = _ohlcv_frame(closes)
        out = dd.add_indicators(
            df, ppo_fast=2, ppo_slow=3, ppo_signal=2
        )
        ef = _ema(closes, 2)
        es = _ema(closes, 3)
        expected_ppo = [100.0 * (f - s) / s for f, s in zip(ef, es)]
        expected_signal = _ema(expected_ppo, 2)
        expected_hist = [p - s for p, s in zip(expected_ppo, expected_signal)]
        np.testing.assert_allclose(out["ppo"].to_numpy(), expected_ppo)
        np.testing.assert_allclose(
            out["ppo_signal"].to_numpy(), expected_signal
        )
        np.testing.assert_allclose(
            out["ppo_histogram"].to_numpy(), expected_hist
        )

    def test_bollinger_population_std_hand_computed(self):
        closes = [10.0, 12.0, 14.0, 16.0, 18.0]
        df = _ohlcv_frame(closes)
        out = dd.add_indicators(
            df, bollinger_window=3, bollinger_std=2.0
        )
        sd_pop = math.sqrt(8.0 / 3.0)  # ddof=0 over {c-2, c, c+2}
        for idx, central in ((2, 12.0), (3, 14.0), (4, 16.0)):
            assert out["bollinger_central"].iloc[idx] == pytest.approx(central)
            assert out["bollinger_upper"].iloc[idx] == pytest.approx(
                central + 2.0 * sd_pop
            )
            assert out["bollinger_lower"].iloc[idx] == pytest.approx(
                central - 2.0 * sd_pop
            )
        # population (ddof=0), not sample (ddof=1 = sqrt(4))
        assert out["bollinger_upper"].iloc[2] != pytest.approx(12.0 + 4.0)
        assert math.isnan(out["bollinger_central"].iloc[1])

    def test_atr_wilder_style_hand_computed(self):
        # highs/lows chosen so |high-prev_close| is the TR driver twice.
        df = _ohlcv_frame(
            closes=[9.5, 11.0, 10.5, 12.0],
            highs=[10.0, 12.0, 11.0, 13.0],
            lows=[9.0, 10.0, 10.0, 11.0],
        )
        out = dd.add_indicators(df, atr_window=2)  # alpha = 0.5
        tr = [1.0, 2.5, 1.0, 2.5]  # hand-computed True Range
        expected = [tr[0]]
        for t in tr[1:]:
            expected.append(0.5 * t + 0.5 * expected[-1])
        np.testing.assert_allclose(
            out["atr"].to_numpy(), [1.0, 1.75, 1.375, 1.9375]
        )
        np.testing.assert_allclose(out["atr"].to_numpy(), expected)

    def test_output_columns_and_no_mutation(self):
        df = _ohlcv_frame([10.0] * 30)
        before = df.copy(deep=True)
        out = dd.add_indicators(df)
        pd.testing.assert_frame_equal(df, before)  # input untouched
        for col in (
            "wma_fast", "wma_slow", "ppo", "ppo_signal", "ppo_histogram",
            "bollinger_upper", "bollinger_central", "bollinger_lower", "atr",
            "willr", "stoch_k", "stoch_d",
        ):
            assert col in out.columns

    def test_ppo_defined_from_first_bar(self):
        df = _ohlcv_frame([10.0, 11.0, 12.0])
        out = dd.add_indicators(df, ppo_fast=2, ppo_slow=3, ppo_signal=2)
        assert out["ppo"].notna().all()

    def test_unsorted_input_is_sorted_before_indicators(self):
        df = _ohlcv_frame([10.0, 11.0, 12.0, 13.0]).iloc[::-1]
        out = dd.add_indicators(df, wma_fast=2)
        assert out["Date"].is_monotonic_increasing

    def test_fast_may_exceed_slow(self):
        df = _ohlcv_frame([10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
        out = dd.add_indicators(df, wma_fast=5, wma_slow=2)
        assert out["wma_fast"].notna().sum() == 2
        assert out["wma_slow"].notna().sum() == 5

    @pytest.mark.parametrize(
        "kw",
        [
            {"wma_fast": 0}, {"wma_fast": -3}, {"wma_fast": 2.5},
            {"wma_fast": "4"}, {"wma_fast": True}, {"wma_slow": 0},
            {"ppo_fast": 0}, {"ppo_slow": -1}, {"ppo_signal": 0},
            {"bollinger_window": 0}, {"bollinger_std": 0.0},
            {"bollinger_std": -2.0}, {"bollinger_std": "x"},
            {"atr_window": 0}, {"atr_window": None},
            {"willr_window": 0}, {"willr_window": -2},
            {"willr_window": True}, {"willr_window": "14"},
            {"stoch_k": 0}, {"stoch_k": False}, {"stoch_k": 2.5},
            {"stoch_slowing": 0}, {"stoch_slowing": -2},
            {"stoch_slowing": True}, {"stoch_slowing": "3"},
            {"stoch_d": -1}, {"stoch_d": None}, {"stoch_d": "3"},
        ],
    )
    def test_non_positive_or_non_numeric_params_rejected(self, kw):
        df = _ohlcv_frame([10.0] * 30)
        with pytest.raises(ValueError):
            dd.add_indicators(df, **kw)

    def test_missing_ohlc_columns_rejected(self):
        with pytest.raises(ValueError):
            dd.add_indicators(pd.DataFrame({"Date": ["2026-01-05"], "Close": [1.0]}))

    def test_willr_hand_computed(self):
        """Williams %R = -100 * (HH - Close) / (HH - LL), window 3."""
        df = _ohlcv_frame(
            closes=[10.0, 11.0, 12.0, 11.0, 10.0],
            highs=[11.0, 12.0, 13.0, 12.0, 11.0],
            lows=[9.0, 10.0, 11.0, 10.0, 9.0],
        )
        out = dd.add_indicators(df, willr_window=3)
        willr = out["willr"]
        assert math.isnan(willr.iloc[0]) and math.isnan(willr.iloc[1])
        # idx2: HH=13, LL=9, C=12 -> -100*(13-12)/4 = -25
        assert willr.iloc[2] == pytest.approx(-25.0)
        # idx3: HH=13, LL=10, C=11 -> -100*(13-11)/3 = -200/3
        assert willr.iloc[3] == pytest.approx(-200.0 / 3.0)
        # idx4: HH=13, LL=9, C=10 -> -100*(13-10)/4 = -75
        assert willr.iloc[4] == pytest.approx(-75.0)

    def test_stochastic_hand_computed(self):
        """Slow stochastic: fast %K smoothed by a slowing-bar SMA."""
        df = _ohlcv_frame(
            closes=[10.0, 11.0, 12.0, 11.0, 10.0],
            highs=[11.0, 12.0, 13.0, 12.0, 11.0],
            lows=[9.0, 10.0, 11.0, 10.0, 9.0],
        )
        out = dd.add_indicators(df, stoch_k=3, stoch_slowing=2, stoch_d=2)
        k, d = out["stoch_k"], out["stoch_d"]
        # Raw fast %K: idx2 = (12-9)/(13-9) = 75;
        # idx3 = (11-10)/(13-10) = 100/3; idx4 = (10-9)/(13-9) = 25.
        # Slowed %K (2-bar SMA of fast %K) starts at idx3.
        assert math.isnan(k.iloc[0]) and math.isnan(k.iloc[1])
        assert math.isnan(k.iloc[2])
        assert k.iloc[3] == pytest.approx((75.0 + 100.0 / 3.0) / 2.0)
        assert k.iloc[4] == pytest.approx((100.0 / 3.0 + 25.0) / 2.0)
        # %D needs two finite slowed %K values: first at idx4.
        assert math.isnan(d.iloc[3])
        assert d.iloc[4] == pytest.approx(
            ((75.0 + 100.0 / 3.0) / 2.0 + (100.0 / 3.0 + 25.0) / 2.0) / 2.0
        )

    def test_stochastic_constant_fast_k_passes_through_slowing(self):
        """A constant fast %K yields the same slowed %K after warm-up."""
        # HH-LL = 2 and Close-LL = 1 on every bar -> fast %K == 50.
        df = _ohlcv_frame(
            closes=[10.0] * 6, highs=[11.0] * 6, lows=[9.0] * 6
        )
        out = dd.add_indicators(df, stoch_k=2, stoch_slowing=3, stoch_d=2)
        k = out["stoch_k"]
        # fast %K defined from idx1; slowed %K needs three of them -> idx3.
        assert math.isnan(k.iloc[2])
        np.testing.assert_allclose(k.iloc[3:].to_numpy(), [50.0, 50.0, 50.0])
        np.testing.assert_allclose(
            out["stoch_d"].iloc[4:].to_numpy(), [50.0, 50.0]
        )

    def test_slow_stoch_k_not_identical_to_willr(self):
        """LC-T6: slowed %K must NOT equal Williams %R + 100 (the user's
        identical-lines complaint); slowing=1 recovers the raw identity."""
        df = _ohlcv_frame(
            closes=[10.0, 11.0, 12.0, 11.0, 10.0],
            highs=[11.0, 12.0, 13.0, 12.0, 11.0],
            lows=[9.0, 10.0, 11.0, 10.0, 9.0],
        )
        out = dd.add_indicators(
            df, willr_window=3, stoch_k=3, stoch_slowing=3, stoch_d=2
        )
        willr_shifted = out["willr"] + 100.0
        both = out["stoch_k"].notna() & willr_shifted.notna()
        assert both.any()
        assert not np.allclose(out["stoch_k"][both], willr_shifted[both])
        # Raw fast %K IS %R + 100 on the same window — slowing=1 (no
        # smoothing) reproduces the old identity exactly.
        fast = dd.add_indicators(
            df, willr_window=3, stoch_k=3, stoch_slowing=1, stoch_d=1
        )
        both_fast = fast["stoch_k"].notna() & willr_shifted.notna()
        assert both_fast.any()
        np.testing.assert_allclose(
            fast["stoch_k"][both_fast].to_numpy(),
            willr_shifted[both_fast].to_numpy(),
        )

    def test_willr_stoch_flat_window_is_nan_not_inf(self):
        """Flat bars (HH == LL) mask to NaN — never divide by zero."""
        df = _ohlcv_frame(
            closes=[10.0] * 5, highs=[10.0] * 5, lows=[10.0] * 5
        )
        out = dd.add_indicators(df, willr_window=3, stoch_k=3, stoch_d=2)
        for col in ("willr", "stoch_k", "stoch_d"):
            assert out[col].isna().all(), col
            assert not np.isinf(out[col].to_numpy(dtype=float, na_value=np.nan)).any()


# ---------------------------------------------------------------------------
# LC-T5 — zero-range oscillator points dropped from the payload.
# ---------------------------------------------------------------------------


class TestOscillatorPayload:
    def test_flat_price_series_emit_no_points(self):
        df = dd.add_indicators(
            _ohlcv_frame(
                closes=[10.0] * 6, highs=[10.0] * 6, lows=[10.0] * 6
            ),
            willr_window=3,
            stoch_k=3,
            stoch_d=2,
        )
        payload = dd.build_chart_payload(df, "TEST", "daily", {})
        for key in ("willr", "stoch_k", "stoch_d"):
            assert payload["series"][key] == [], key
        json.dumps(payload, allow_nan=False)

    def test_oscillator_series_keys_and_points(self):
        df = dd.add_indicators(
            _ohlcv_frame(
                closes=[10.0, 11.0, 12.0, 11.0, 10.0],
                highs=[11.0, 12.0, 13.0, 12.0, 11.0],
                lows=[9.0, 10.0, 11.0, 10.0, 9.0],
            ),
            willr_window=3,
            stoch_k=3,
            stoch_slowing=2,
            stoch_d=2,
        )
        payload = dd.build_chart_payload(df, "TEST", "daily", {})
        willr = payload["series"]["willr"]
        # First two bars are warm-up NaN -> dropped.
        assert [p["time"] for p in willr] == [
            "2026-01-07", "2026-01-08", "2026-01-09"
        ]
        assert willr[0]["value"] == pytest.approx(-25.0)
        k = payload["series"]["stoch_k"]
        # Slowed %K needs k-1 + slowing-1 bars -> starts one bar later
        # than the raw fast %K did.
        assert [p["time"] for p in k] == ["2026-01-08", "2026-01-09"]
        assert k[0]["value"] == pytest.approx((75.0 + 100.0 / 3.0) / 2.0)
        d = payload["series"]["stoch_d"]
        # stoch_d needs two finite slowed %K -> one point fewer than %K.
        assert [p["time"] for p in d] == ["2026-01-09"]
        assert d[0]["value"] == pytest.approx(
            ((75.0 + 100.0 / 3.0) / 2.0 + (100.0 / 3.0 + 25.0) / 2.0) / 2.0
        )

    def test_new_toggle_keys_echoed(self):
        payload = dd.build_chart_payload(
            _ohlcv_frame([10.0]), "TEST", "daily",
            {"willr": True, "stoch": True},
        )
        assert payload["toggles"]["willr"] is True
        assert payload["toggles"]["stoch"] is True
        assert "willr" in dd.TOGGLE_KEYS
        assert "stoch" in dd.TOGGLE_KEYS


# ---------------------------------------------------------------------------
# Chart payload.
# ---------------------------------------------------------------------------


_ALL_TOGGLES = {
    "wma_fast": True,
    "wma_slow": False,
    "ppo": True,
    "bollinger": True,
    "atr": False,
    "volume_profile": True,
    "willr": True,
    "stoch": False,
}


class TestBuildChartPayload:
    def _payload(self):
        df = dd.add_indicators(
            _ohlcv_frame([10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0])
        )
        return dd.build_chart_payload(df, "TEST", "weekly", _ALL_TOGGLES)

    def test_json_serializable_no_nan(self):
        payload = self._payload()
        # allow_nan=False raises on NaN/inf -> proves JSON-safe floats.
        text = json.dumps(payload, allow_nan=False)
        assert len(text) > 0

    def test_meta_and_options_contract(self):
        payload = self._payload()
        assert payload["meta"]["symbol"] == "TEST"
        assert payload["meta"]["timeframe"] == "weekly"
        assert payload["meta"]["price_basis"] == "adjusted"
        assert payload["meta"]["bar_count"] == 8
        assert payload["options"]["theme"] == "light"

    def test_series_keys_complete(self):
        series = self._payload()["series"]
        for key in (
            "candles", "volume", "wma_fast", "wma_slow", "ppo",
            "ppo_signal", "ppo_histogram", "bollinger_upper",
            "bollinger_central", "bollinger_lower", "atr",
            "willr", "stoch_k", "stoch_d",
        ):
            assert key in series

    def test_toggles_echoed_and_default_false(self):
        payload = self._payload()
        assert payload["toggles"] == _ALL_TOGGLES
        partial = dd.build_chart_payload(
            _ohlcv_frame([10.0]), "TEST", "daily", {"ppo": True}
        )
        assert partial["toggles"] == {
            "wma_fast": False,
            "wma_slow": False,
            "ppo": True,
            "bollinger": False,
            "atr": False,
            "volume_profile": False,
            "willr": False,
            "stoch": False,
        }

    def test_candle_shape_and_times(self):
        candles = self._payload()["series"]["candles"]
        assert len(candles) == 8
        times = [c["time"] for c in candles]
        assert times == sorted(times) and len(set(times)) == len(times)
        for candle in candles:
            assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", candle["time"])
            assert set(candle) == {"time", "open", "high", "low", "close"}
            assert all(
                isinstance(candle[k], float)
                for k in ("open", "high", "low", "close")
            )

    def test_nan_indicator_points_dropped(self):
        df = dd.add_indicators(
            _ohlcv_frame([10.0, 11.0, 12.0, 13.0, 14.0]), wma_fast=3
        )
        payload = dd.build_chart_payload(df, "TEST", "daily", {})
        wma = payload["series"]["wma_fast"]
        assert len(wma) == 3  # first two bars are NaN and dropped
        assert wma[0]["time"] == "2026-01-07"

    def test_nan_candle_row_dropped_but_volume_kept(self):
        df = _ohlcv_frame([10.0, 11.0, 12.0])
        df.loc[1, "Close"] = np.nan
        payload = dd.build_chart_payload(df, "TEST", "daily", {})
        times = [c["time"] for c in payload["series"]["candles"]]
        assert times == ["2026-01-05", "2026-01-07"]
        assert len(payload["series"]["volume"]) == 3

    def test_duplicate_dates_deduplicated(self):
        df = _ohlcv_frame([10.0, 11.0, 12.0])
        df = pd.concat([df, df.iloc[[-1]]], ignore_index=True)
        payload = dd.build_chart_payload(df, "TEST", "daily", {})
        times = [c["time"] for c in payload["series"]["candles"]]
        assert len(times) == len(set(times)) == 3

    def test_empty_frame_yields_empty_series(self):
        payload = dd.build_chart_payload(
            pd.DataFrame(columns=dd.OHLCV_COLUMNS), "TEST", "daily", {}
        )
        assert payload["series"]["candles"] == []
        assert payload["meta"]["bar_count"] == 0
        json.dumps(payload, allow_nan=False)

    def test_bare_ohlcv_frame_empty_indicator_series(self):
        payload = dd.build_chart_payload(
            _ohlcv_frame([10.0, 11.0]), "TEST", "daily", {}
        )
        assert len(payload["series"]["candles"]) == 2
        assert payload["series"]["wma_fast"] == []
        assert payload["series"]["atr"] == []

    def test_non_finite_values_dropped(self):
        df = _ohlcv_frame([10.0, np.inf, 12.0])
        payload = dd.build_chart_payload(df, "TEST", "daily", {})
        assert [c["time"] for c in payload["series"]["candles"]] == [
            "2026-01-05",
            "2026-01-07",
        ]

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"symbol": "BAD'SYM"},
            {"timeframe": "yearly"},
            {"toggles": None},
            {"toggles": ["ppo"]},
        ],
    )
    def test_invalid_inputs_rejected(self, kwargs):
        df = _ohlcv_frame([10.0])
        args = {
            "symbol": "TEST",
            "timeframe": "daily",
            "toggles": {},
        }
        args.update(kwargs)
        with pytest.raises(ValueError):
            dd.build_chart_payload(df, args["symbol"], args["timeframe"], args["toggles"])

    def test_missing_ohlcv_columns_rejected(self):
        with pytest.raises(ValueError):
            dd.build_chart_payload(
                pd.DataFrame({"Date": ["2026-01-05"], "Close": [1.0]}),
                "TEST", "daily", {},
            )


# ---------------------------------------------------------------------------
# Public constants (mirrors LC-T1-AC2).
# ---------------------------------------------------------------------------


def test_public_constants():
    assert dd.TIMEFRAMES == ("daily", "weekly", "monthly")
    assert dd.DEFAULT_LOOKBACK_YEARS == 3
    assert dd.DEFAULT_WMA_FAST == 4
    assert dd.DEFAULT_WMA_SLOW == 14
    assert dd.DEFAULT_PPO_FAST == 12
    assert dd.DEFAULT_PPO_SLOW == 26
    assert dd.DEFAULT_PPO_SIGNAL == 9
    assert dd.DEFAULT_BOLLINGER_WINDOW == 20
    assert dd.DEFAULT_BOLLINGER_STD == 2.0
    assert dd.DEFAULT_ATR_WINDOW == 14
    assert dd.DEFAULT_WILLR_WINDOW == 14
    assert dd.DEFAULT_STOCH_K == 14
    assert dd.DEFAULT_STOCH_SLOWING == 3
    assert dd.DEFAULT_STOCH_D == 3
    assert dd.TOGGLE_KEYS == (
        "wma_fast", "wma_slow", "ppo", "bollinger", "atr",
        "volume_profile", "willr", "stoch",
    )
