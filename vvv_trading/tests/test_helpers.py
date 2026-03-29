"""
Unit tests for utility helpers.
"""

import numpy as np
import pandas as pd
import pytest

from vvv_trading.utils.helpers import (
    sma,
    ema,
    adr_pct,
    is_above_sma,
    pct_from_low,
    pct_from_high,
    safe_pct_change,
    compute_smас,
)


class TestSMA:
    def test_sma_basic(self):
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
        result = sma(s, 3)
        assert result.iloc[-1] == pytest.approx(4.0)

    def test_sma_returns_nan_when_insufficient(self):
        s = pd.Series([1.0, 2.0])
        result = sma(s, 5)
        assert result.dropna().empty

    def test_sma_length_preserved(self):
        s = pd.Series(range(20), dtype=float)
        result = sma(s, 5)
        assert len(result) == 20


class TestEMA:
    def test_ema_returns_series(self):
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
        result = ema(s, 5)
        assert isinstance(result, pd.Series)
        assert not result.dropna().empty

    def test_ema_higher_than_sma_in_uptrend(self):
        s = pd.Series(range(1, 51), dtype=float)  # 1, 2, ..., 50
        ema_val = float(ema(s, 10).dropna().iloc[-1])
        sma_val = float(sma(s, 10).iloc[-1])
        # In an uptrend, EMA reacts faster so should be >= SMA
        assert ema_val >= sma_val


class TestADR:
    def test_returns_float(self):
        dates = pd.date_range("2023-01-01", periods=30, freq="B")
        df = pd.DataFrame(
            {
                "High": np.full(30, 105.0),
                "Low": np.full(30, 95.0),
                "Close": np.full(30, 100.0),
            },
            index=dates,
        )
        result = adr_pct(df, window=20)
        assert isinstance(result, float)
        assert result == pytest.approx(10.526315789, rel=1e-4)  # (105-95)/95 * 100

    def test_empty_df_returns_zero(self):
        assert adr_pct(pd.DataFrame()) == 0.0


class TestHelperFunctions:
    def test_is_above_sma_true(self):
        assert is_above_sma(105.0, 100.0) is True

    def test_is_above_sma_false(self):
        assert is_above_sma(95.0, 100.0) is False

    def test_pct_from_low(self):
        assert pct_from_low(130.0, 100.0) == pytest.approx(30.0)

    def test_pct_from_low_zero_low(self):
        assert pct_from_low(100.0, 0.0) == 0.0

    def test_pct_from_high(self):
        assert pct_from_high(80.0, 100.0) == pytest.approx(20.0)

    def test_safe_pct_change_normal(self):
        result = safe_pct_change(120.0, 100.0)
        assert result == pytest.approx(20.0)

    def test_safe_pct_change_zero_prior(self):
        assert safe_pct_change(100.0, 0.0) is None

    def test_safe_pct_change_none_inputs(self):
        assert safe_pct_change(None, 100.0) is None
        assert safe_pct_change(100.0, None) is None


class TestComputeSMAs:
    def test_adds_sma_columns(self):
        dates = pd.date_range("2020-01-01", periods=250, freq="B")
        close = pd.Series(range(1, 251), dtype=float, index=dates)
        df = pd.DataFrame(
            {
                "Open": close * 0.99,
                "High": close * 1.01,
                "Low": close * 0.99,
                "Close": close,
                "Volume": np.full(250, 100_000),
            }
        )
        result = compute_smас(df)
        for col in ["SMA10", "SMA20", "SMA50", "SMA150", "SMA200"]:
            assert col in result.columns
