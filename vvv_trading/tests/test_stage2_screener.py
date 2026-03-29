"""
Unit tests for Module 1 — Stage 2 Screener.
Uses synthetic price data to avoid network calls.
"""

import numpy as np
import pandas as pd
import pytest

from vvv_trading.modules.stage2_screener import check_stage2, Stage2Result


def _make_trending_up_df(n: int = 300, start: float = 100.0, slope: float = 0.3) -> pd.DataFrame:
    """Create a steadily rising OHLCV DataFrame."""
    dates = pd.date_range("2023-01-01", periods=n, freq="B")
    close = start + np.arange(n) * slope
    open_ = close * 0.995
    high = close * 1.01
    low = close * 0.99
    volume = np.full(n, 500_000)
    return pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=dates,
    )


def _make_downtrend_df(n: int = 300) -> pd.DataFrame:
    """Create a consistently falling OHLCV DataFrame."""
    dates = pd.date_range("2023-01-01", periods=n, freq="B")
    close = 200.0 - np.arange(n) * 0.3
    close = np.maximum(close, 1.0)
    open_ = close * 1.005
    high = close * 1.01
    low = close * 0.99
    volume = np.full(n, 500_000)
    return pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=dates,
    )


class TestStage2CheckPass:
    def test_trending_up_stock_passes(self):
        df = _make_trending_up_df(n=300, start=50.0, slope=0.5)
        result = check_stage2("TEST.NS", df)
        assert isinstance(result, Stage2Result)
        assert result.passed is True
        assert result.close > 0
        assert result.sma50 > 0
        assert result.sma200 > 0

    def test_result_has_correct_ticker(self):
        df = _make_trending_up_df()
        result = check_stage2("RELIANCE.NS", df)
        assert result.ticker == "RELIANCE.NS"

    def test_sma_alignment(self):
        df = _make_trending_up_df(n=300, start=50.0, slope=0.5)
        result = check_stage2("TEST.NS", df)
        assert result.sma_alignment_correct is True
        # SMA50 > SMA150 > SMA200 for uptrend
        assert result.sma50 >= result.sma150 >= result.sma200


class TestStage2CheckFail:
    def test_downtrend_fails(self):
        df = _make_downtrend_df()
        result = check_stage2("DOWN.NS", df)
        assert result.passed is False

    def test_insufficient_data_fails(self):
        df = _make_trending_up_df(n=50)  # only 50 rows
        result = check_stage2("SHORT.NS", df)
        assert result.passed is False
        assert "Insufficient" in result.reason

    def test_empty_df_fails(self):
        result = check_stage2("EMPTY.NS", pd.DataFrame())
        assert result.passed is False

    def test_none_df_fails(self):
        result = check_stage2("NONE.NS", None)
        assert result.passed is False

    def test_missing_columns_fails(self):
        df = pd.DataFrame({"Close": [100.0] * 250})
        result = check_stage2("NOCOLS.NS", df)
        assert result.passed is False

    def test_low_volume_fails_without_market_cap(self):
        """Stock with very low volume and no market cap should fail liquidity."""
        df = _make_trending_up_df(n=300, start=50.0, slope=0.5)
        df["Volume"] = 1  # very low volume
        result = check_stage2("LOWVOL.NS", df, market_cap_inr_cr=None)
        assert result.passes_liquidity is False

    def test_low_volume_passes_with_high_market_cap(self):
        """Liquidity check should pass via market cap fallback."""
        df = _make_trending_up_df(n=300, start=50.0, slope=0.5)
        df["Volume"] = 1  # very low volume
        result = check_stage2("BIGCAP.NS", df, market_cap_inr_cr=1000)
        assert result.passes_liquidity is True


class TestStage2ToDict:
    def test_to_dict_has_required_keys(self):
        df = _make_trending_up_df()
        result = check_stage2("TEST.NS", df)
        d = result.to_dict()
        required_keys = [
            "ticker", "stage2_passed", "close", "sma50", "sma150", "sma200",
            "week52_low", "week52_high", "avg_volume_50d", "reason",
        ]
        for k in required_keys:
            assert k in d, f"Missing key: {k}"
