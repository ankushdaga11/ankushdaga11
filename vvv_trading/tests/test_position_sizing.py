"""
Unit tests for Module 4 — Position Sizing.
"""

import pytest

from vvv_trading.modules.position_sizing import (
    calculate_position_size,
    MAX_RISK_PCT,
    MAX_POSITION_PCT,
    TRANCHE1_PCT,
    TRANCHE2_PCT,
)


class TestPositionSizingValid:
    def test_basic_calculation(self):
        r = calculate_position_size(
            ticker="TEST.NS",
            portfolio_equity=1_000_000,
            entry_price=500.0,
            stop_loss_price=475.0,
        )
        assert r.valid is True
        assert r.total_shares > 0
        assert r.capital_at_risk == pytest.approx(10_000.0)  # 1% of 1M
        assert r.risk_per_share == pytest.approx(25.0)
        # raw_shares = 10000 / 25 = 400
        assert r.raw_shares == pytest.approx(400.0)

    def test_tranche_split(self):
        r = calculate_position_size(
            ticker="TEST.NS",
            portfolio_equity=1_000_000,
            entry_price=500.0,
            stop_loss_price=475.0,
        )
        assert r.tranche1_shares + r.tranche2_shares == r.total_shares
        # Tranche 1 ≈ 30%
        assert r.tranche1_shares == pytest.approx(int(r.total_shares * TRANCHE1_PCT), abs=1)

    def test_position_capped_at_20_pct(self):
        """When raw calculation exceeds 20% portfolio, it must be capped."""
        r = calculate_position_size(
            ticker="TEST.NS",
            portfolio_equity=1_000_000,
            entry_price=500.0,
            stop_loss_price=499.0,  # very tight stop => huge share count
        )
        assert r.capped is True
        assert r.position_value <= 200_000 + 500  # max 20% + 1 share rounding

    def test_actual_risk_within_1pct(self):
        r = calculate_position_size(
            ticker="TEST.NS",
            portfolio_equity=1_000_000,
            entry_price=500.0,
            stop_loss_price=475.0,
        )
        assert r.actual_risk_pct <= MAX_RISK_PCT + 0.01  # allow tiny rounding

    def test_position_pct_within_20pct(self):
        r = calculate_position_size(
            ticker="TEST.NS",
            portfolio_equity=1_000_000,
            entry_price=500.0,
            stop_loss_price=400.0,
        )
        assert r.actual_position_pct <= MAX_POSITION_PCT + 0.1

    def test_to_dict_has_all_keys(self):
        r = calculate_position_size("T.NS", 500_000, 200.0, 180.0)
        d = r.to_dict()
        for k in [
            "ticker", "portfolio_equity", "entry_price", "stop_loss_price",
            "total_shares", "tranche1_shares", "tranche2_shares",
            "position_value", "actual_risk_pct", "actual_position_pct",
        ]:
            assert k in d


class TestPositionSizingInvalid:
    def test_stop_above_entry_invalid(self):
        r = calculate_position_size("T.NS", 1_000_000, 500.0, 550.0)
        assert r.valid is False
        assert "below" in r.error.lower()

    def test_stop_equal_entry_invalid(self):
        r = calculate_position_size("T.NS", 1_000_000, 500.0, 500.0)
        assert r.valid is False

    def test_negative_portfolio_invalid(self):
        r = calculate_position_size("T.NS", -1000, 500.0, 475.0)
        assert r.valid is False

    def test_zero_entry_invalid(self):
        r = calculate_position_size("T.NS", 1_000_000, 0.0, 0.0)
        assert r.valid is False

    def test_zero_stop_invalid(self):
        r = calculate_position_size("T.NS", 1_000_000, 500.0, 0.0)
        assert r.valid is False
