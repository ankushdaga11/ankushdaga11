"""
Module 4 — Risk & Position Sizing Calculator (Qullamaggie Rules).

Hard constraints:
- Max Risk Per Trade: 1% of total portfolio equity.
- Max Position Size: 20% of total portfolio equity (max 5 positions).
- Stop loss = low of the breakout candle (supplied by user/caller).
- Pyramiding: Tranche 1 = 30%, Tranche 2 = 70% of calculated total shares.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────────────────
MAX_RISK_PCT = 1.0          # % of portfolio
MAX_POSITION_PCT = 20.0     # % of portfolio per trade
TRANCHE1_PCT = 0.30         # 30% of total shares on initial breakout
TRANCHE2_PCT = 0.70         # 70% of total shares on confirmation


@dataclass
class PositionSizeResult:
    """Output of the position size calculation."""

    ticker: str
    portfolio_equity: float
    entry_price: float
    stop_loss_price: float

    capital_at_risk: float = 0.0       # portfolio * 1%
    risk_per_share: float = 0.0        # entry - stop
    raw_shares: float = 0.0            # capital_at_risk / risk_per_share
    capped: bool = False               # True if max-position-size cap was applied
    total_shares: float = 0.0          # final share count
    position_value: float = 0.0        # total_shares * entry_price
    actual_risk_pct: float = 0.0       # actual risk as % of portfolio
    actual_position_pct: float = 0.0   # position as % of portfolio
    tranche1_shares: float = 0.0       # 30% tranche
    tranche2_shares: float = 0.0       # 70% tranche
    tranche1_value: float = 0.0
    tranche2_value: float = 0.0
    valid: bool = False
    error: str = field(default="")

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "portfolio_equity": self.portfolio_equity,
            "entry_price": self.entry_price,
            "stop_loss_price": self.stop_loss_price,
            "capital_at_risk": round(self.capital_at_risk, 2),
            "risk_per_share": round(self.risk_per_share, 4),
            "total_shares": int(self.total_shares),
            "capped_to_max_position": self.capped,
            "position_value": round(self.position_value, 2),
            "actual_risk_pct": round(self.actual_risk_pct, 3),
            "actual_position_pct": round(self.actual_position_pct, 2),
            "tranche1_shares": int(self.tranche1_shares),
            "tranche2_shares": int(self.tranche2_shares),
            "tranche1_value": round(self.tranche1_value, 2),
            "tranche2_value": round(self.tranche2_value, 2),
            "valid": self.valid,
            "error": self.error,
        }


def calculate_position_size(
    ticker: str,
    portfolio_equity: float,
    entry_price: float,
    stop_loss_price: float,
) -> PositionSizeResult:
    """
    Calculate position size using Qullamaggie risk rules.

    Parameters
    ----------
    ticker : str
    portfolio_equity : float  Total account equity in INR.
    entry_price : float       Planned entry price per share.
    stop_loss_price : float   Stop-loss price (low of breakout candle).

    Returns
    -------
    PositionSizeResult
    """
    result = PositionSizeResult(
        ticker=ticker,
        portfolio_equity=portfolio_equity,
        entry_price=entry_price,
        stop_loss_price=stop_loss_price,
    )

    # ── Input validation ───────────────────────────────────────────────────────
    if portfolio_equity <= 0:
        result.error = "Portfolio equity must be positive"
        return result
    if entry_price <= 0:
        result.error = "Entry price must be positive"
        return result
    if stop_loss_price <= 0:
        result.error = "Stop loss price must be positive"
        return result
    if stop_loss_price >= entry_price:
        result.error = "Stop loss must be BELOW entry price"
        return result

    # ── Core calculation ───────────────────────────────────────────────────────
    capital_at_risk = portfolio_equity * (MAX_RISK_PCT / 100.0)
    risk_per_share = entry_price - stop_loss_price
    raw_shares = capital_at_risk / risk_per_share

    result.capital_at_risk = capital_at_risk
    result.risk_per_share = risk_per_share
    result.raw_shares = raw_shares

    # ── Cap at max position size ───────────────────────────────────────────────
    max_position_value = portfolio_equity * (MAX_POSITION_PCT / 100.0)
    max_shares_by_position = max_position_value / entry_price

    if raw_shares * entry_price > max_position_value:
        total_shares = max_shares_by_position
        result.capped = True
    else:
        total_shares = raw_shares

    total_shares = max(int(total_shares), 0)
    result.total_shares = float(total_shares)

    if total_shares == 0:
        result.error = "Calculated position size is zero shares"
        return result

    # ── Position metrics ───────────────────────────────────────────────────────
    position_value = total_shares * entry_price
    result.position_value = position_value
    result.actual_risk_pct = (total_shares * risk_per_share) / portfolio_equity * 100
    result.actual_position_pct = position_value / portfolio_equity * 100

    # ── Pyramiding tranches ────────────────────────────────────────────────────
    tranche1 = int(total_shares * TRANCHE1_PCT)
    tranche2 = total_shares - tranche1

    result.tranche1_shares = float(tranche1)
    result.tranche2_shares = float(tranche2)
    result.tranche1_value = tranche1 * entry_price
    result.tranche2_value = tranche2 * entry_price

    result.valid = True
    return result
