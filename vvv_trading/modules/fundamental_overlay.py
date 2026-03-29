"""
Module 2 — Fundamental Overlay (CANSLIM rules).

Checks quarterly EPS and Revenue/Sales YoY growth.
Handles the turnaround edge case.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# ── Thresholds ────────────────────────────────────────────────────────────────
EPS_GROWTH_MIN_PCT = 20.0
REVENUE_GROWTH_MIN_PCT = 20.0
TURNAROUND_REVENUE_MIN_PCT = 30.0  # bypass EPS rule if turnaround + revenue > 30%


@dataclass
class FundamentalResult:
    """Result object for fundamental filter."""

    ticker: str
    passed: bool = False

    eps_growth_pct: float | None = None
    revenue_growth_pct: float | None = None
    is_turnaround: bool = False

    passes_eps: bool = False
    passes_revenue: bool = False

    reason: str = field(default="")

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "fundamental_passed": self.passed,
            "eps_growth_pct": self.eps_growth_pct,
            "revenue_growth_pct": self.revenue_growth_pct,
            "is_turnaround": self.is_turnaround,
            "passes_eps": self.passes_eps,
            "passes_revenue": self.passes_revenue,
            "fundamental_reason": self.reason,
        }


def check_fundamentals(ticker: str, fundamental_data: dict) -> FundamentalResult:
    """
    Apply CANSLIM fundamental checks.

    Parameters
    ----------
    ticker : str
        Stock ticker.
    fundamental_data : dict
        Output of ``vvv_trading.data.fundamental.get_quarterly_financials()``.

    Returns
    -------
    FundamentalResult
    """
    result = FundamentalResult(ticker=ticker)

    if fundamental_data.get("error"):
        result.reason = f"Data error: {fundamental_data['error']}"
        return result

    eps_growth = fundamental_data.get("eps_growth_pct")
    rev_growth = fundamental_data.get("revenue_growth_pct")
    is_turnaround = fundamental_data.get("is_turnaround", False)

    result.eps_growth_pct = eps_growth
    result.revenue_growth_pct = rev_growth
    result.is_turnaround = is_turnaround

    # ── EPS check ────────────────────────────────────────────────────────────
    if is_turnaround:
        # Turnaround stocks bypass the 20% EPS rule
        result.passes_eps = True
    elif eps_growth is None:
        result.passes_eps = False
    else:
        result.passes_eps = eps_growth >= EPS_GROWTH_MIN_PCT

    # ── Revenue check ─────────────────────────────────────────────────────────
    if rev_growth is None:
        result.passes_revenue = False
    elif is_turnaround:
        # For turnarounds, require at least 30% revenue growth
        result.passes_revenue = rev_growth >= TURNAROUND_REVENUE_MIN_PCT
    else:
        result.passes_revenue = rev_growth >= REVENUE_GROWTH_MIN_PCT

    result.passed = result.passes_eps and result.passes_revenue

    # ── Reason message ────────────────────────────────────────────────────────
    if result.passed:
        if is_turnaround:
            result.reason = (
                f"Turnaround story — Revenue growth {rev_growth:.1f}% (>30%)"
            )
        else:
            result.reason = (
                f"EPS +{eps_growth:.1f}%, Revenue +{rev_growth:.1f}%"
            )
    else:
        reasons = []
        if not result.passes_eps:
            val = f"{eps_growth:.1f}%" if eps_growth is not None else "N/A"
            reasons.append(f"EPS growth {val} < {EPS_GROWTH_MIN_PCT}%")
        if not result.passes_revenue:
            threshold = TURNAROUND_REVENUE_MIN_PCT if is_turnaround else REVENUE_GROWTH_MIN_PCT
            val = f"{rev_growth:.1f}%" if rev_growth is not None else "N/A"
            reasons.append(f"Revenue growth {val} < {threshold}%")
        result.reason = "; ".join(reasons) if reasons else "Data missing"

    return result
