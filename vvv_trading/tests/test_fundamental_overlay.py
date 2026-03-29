"""
Unit tests for Module 2 — Fundamental Overlay.
"""

import pytest

from vvv_trading.modules.fundamental_overlay import (
    check_fundamentals,
    FundamentalResult,
    EPS_GROWTH_MIN_PCT,
    REVENUE_GROWTH_MIN_PCT,
    TURNAROUND_REVENUE_MIN_PCT,
)


def _make_fund(
    eps_growth: float | None = 25.0,
    rev_growth: float | None = 25.0,
    is_turnaround: bool = False,
    error: str | None = None,
) -> dict:
    return {
        "eps_growth_pct": eps_growth,
        "revenue_growth_pct": rev_growth,
        "is_turnaround": is_turnaround,
        "error": error,
    }


class TestFundamentalsPass:
    def test_strong_growth_passes(self):
        r = check_fundamentals("A.NS", _make_fund(eps_growth=30.0, rev_growth=35.0))
        assert r.passed is True

    def test_exactly_at_threshold_passes(self):
        r = check_fundamentals(
            "A.NS",
            _make_fund(eps_growth=EPS_GROWTH_MIN_PCT, rev_growth=REVENUE_GROWTH_MIN_PCT),
        )
        assert r.passed is True

    def test_turnaround_with_high_revenue_passes(self):
        r = check_fundamentals(
            "A.NS",
            _make_fund(eps_growth=-5.0, rev_growth=35.0, is_turnaround=True),
        )
        assert r.passed is True
        assert r.is_turnaround is True
        assert "Turnaround" in r.reason


class TestFundamentalsFail:
    def test_low_eps_fails(self):
        r = check_fundamentals("A.NS", _make_fund(eps_growth=10.0, rev_growth=30.0))
        assert r.passed is False
        assert not r.passes_eps

    def test_low_revenue_fails(self):
        r = check_fundamentals("A.NS", _make_fund(eps_growth=30.0, rev_growth=5.0))
        assert r.passed is False
        assert not r.passes_revenue

    def test_none_eps_fails(self):
        r = check_fundamentals("A.NS", _make_fund(eps_growth=None, rev_growth=30.0))
        assert r.passed is False

    def test_none_revenue_fails(self):
        r = check_fundamentals("A.NS", _make_fund(eps_growth=30.0, rev_growth=None))
        assert r.passed is False

    def test_error_in_data_fails(self):
        r = check_fundamentals("A.NS", _make_fund(error="Fetch failed"))
        assert r.passed is False
        assert "error" in r.reason.lower()

    def test_turnaround_with_low_revenue_fails(self):
        r = check_fundamentals(
            "A.NS",
            _make_fund(eps_growth=-5.0, rev_growth=25.0, is_turnaround=True),
        )
        assert r.passed is False

    def test_negative_eps_no_turnaround_flag_fails(self):
        r = check_fundamentals("A.NS", _make_fund(eps_growth=-10.0, rev_growth=30.0))
        assert r.passed is False


class TestFundamentalsToDict:
    def test_to_dict_returns_required_keys(self):
        r = check_fundamentals("A.NS", _make_fund())
        d = r.to_dict()
        for k in [
            "ticker", "fundamental_passed", "eps_growth_pct",
            "revenue_growth_pct", "is_turnaround",
        ]:
            assert k in d
