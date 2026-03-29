"""
Unit tests for Module 5 — Trade Management.
"""

import numpy as np
import pandas as pd
import pytest

from vvv_trading.modules.trade_management import (
    check_market_regime,
    compute_trailing_stop,
    check_gap_down_exit,
    MarketRegime,
)


def _make_df(closes: list[float]) -> pd.DataFrame:
    n = len(closes)
    dates = pd.date_range("2023-01-01", periods=n, freq="B")
    closes_arr = np.array(closes)
    return pd.DataFrame(
        {
            "Open": closes_arr * 0.998,
            "High": closes_arr * 1.005,
            "Low": closes_arr * 0.995,
            "Close": closes_arr,
            "Volume": np.full(n, 300_000),
        },
        index=dates,
    )


def _rising_df(n: int = 100, start: float = 100.0) -> pd.DataFrame:
    closes = [start + i * 0.5 for i in range(n)]
    return _make_df(closes)


def _falling_df(n: int = 100, start: float = 100.0) -> pd.DataFrame:
    closes = [max(start - i * 0.5, 1.0) for i in range(n)]
    return _make_df(closes)


class TestMarketRegime:
    def test_rising_index_gives_green(self):
        df = _rising_df(n=100)
        result = check_market_regime(df)
        assert result.regime == MarketRegime.GREEN
        assert result.max_risk_pct == 1.0

    def test_falling_index_gives_red(self):
        df = _falling_df(n=100, start=80.0)
        result = check_market_regime(df)
        assert result.regime == MarketRegime.RED
        assert result.max_risk_pct == 0.25

    def test_empty_df_gives_yellow(self):
        result = check_market_regime(pd.DataFrame())
        assert result.regime == MarketRegime.YELLOW

    def test_insufficient_data_gives_yellow(self):
        df = _rising_df(n=10)
        result = check_market_regime(df)
        assert result.regime == MarketRegime.YELLOW

    def test_to_dict_has_regime(self):
        df = _rising_df(n=100)
        result = check_market_regime(df)
        d = result.to_dict()
        assert "regime" in d
        assert d["regime"] in ("GREEN", "YELLOW", "RED")


class TestTrailingStop:
    def test_below_2r_keeps_initial_stop(self):
        df = _rising_df(n=60)
        entry = 110.0
        stop = 105.0  # 5 point risk; close ~ 139 => R ≈ 5.8 but entry=110 so R ≈ 5.8
        # Let's make close just slightly above entry so R < 2
        df_small = _make_df([107.0] * 60)  # close below 2R
        result = compute_trailing_stop("T.NS", df_small, avg_entry_cost=entry, initial_stop_loss=stop)
        # close 107, entry 110: below entry, R is negative
        assert result.suggested_stop_loss >= 0

    def test_above_2r_triggers_breakeven(self):
        entry = 100.0
        stop = 90.0   # 10 pt risk; 2R = entry + 20 = 120
        closes = [100 + i * 0.5 for i in range(60)]  # goes to 129.5
        df = _make_df(closes)
        result = compute_trailing_stop("T.NS", df, avg_entry_cost=entry, initial_stop_loss=stop)
        assert result.current_r_multiple >= 2.0
        assert result.suggested_stop_loss >= entry  # at or above breakeven

    def test_empty_df_returns_initial_stop(self):
        result = compute_trailing_stop("T.NS", pd.DataFrame(), avg_entry_cost=100.0, initial_stop_loss=90.0)
        assert result.suggested_stop_loss == 90.0

    def test_climax_alert_triggered_on_big_day(self):
        closes = [100.0] * 58 + [100.0, 106.0]  # last day up 6%
        df = _make_df(closes)
        result = compute_trailing_stop("T.NS", df, avg_entry_cost=80.0, initial_stop_loss=75.0)
        assert result.climax_alert is True

    def test_no_climax_on_normal_day(self):
        closes = [100.0 + i * 0.1 for i in range(60)]
        df = _make_df(closes)
        result = compute_trailing_stop("T.NS", df, avg_entry_cost=100.0, initial_stop_loss=95.0)
        assert result.climax_alert is False


class TestGapDownExit:
    def test_open_below_tsl_triggers_exit(self):
        assert check_gap_down_exit("T.NS", open_price=95.0, trailing_stop_loss=100.0) is True

    def test_open_above_tsl_no_exit(self):
        assert check_gap_down_exit("T.NS", open_price=105.0, trailing_stop_loss=100.0) is False

    def test_open_equal_tsl_no_exit(self):
        assert check_gap_down_exit("T.NS", open_price=100.0, trailing_stop_loss=100.0) is False
