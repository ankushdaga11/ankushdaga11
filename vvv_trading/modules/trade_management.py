"""
Module 5 — Trade Management & Execution Rules.

Covers:
- Market Regime Filter (Master Switch): Nifty SmallCap 100 vs 50 SMA.
- Trailing Stop-Loss (TSL) updates: breakeven trail, MA trail, climax exit alert.
- Exit rule checks: first-tick gap-down rule, climax top detection.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum

import pandas as pd

from vvv_trading.utils.helpers import ema, sma, adr_pct

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────────────────
BREAKEVEN_TRIGGER_R = 2.0     # R-multiple at which to move SL to breakeven
CLIMAX_UPPER_CIRCUIT_PCT = 5.0  # % single-day gain that triggers climax alert
ADR_EMA_FAST_THRESHOLD = 3.0  # ADR% below this: use 20 EMA trail; above: 10 EMA
UPPER_CIRCUIT_EXTENDED_PCT = 20.0  # strong upper circuit limit (NSE circuit)


class MarketRegime(str, Enum):
    GREEN = "GREEN"    # SmallCap 100 above 50 SMA — normal conditions
    YELLOW = "YELLOW"  # SmallCap 100 approaching 50 SMA (within 3%)
    RED = "RED"        # SmallCap 100 below 50 SMA — halt new buys


@dataclass
class RegimeResult:
    regime: MarketRegime = MarketRegime.GREEN
    smallcap100_close: float = 0.0
    smallcap100_sma50: float = 0.0
    pct_vs_sma50: float = 0.0  # + above, - below
    max_risk_pct: float = 1.0  # reduced to 0.25% in RED
    message: str = field(default="")

    def to_dict(self) -> dict:
        return {
            "regime": self.regime.value,
            "smallcap100_close": self.smallcap100_close,
            "smallcap100_sma50": self.smallcap100_sma50,
            "pct_vs_sma50": round(self.pct_vs_sma50, 2),
            "max_risk_pct": self.max_risk_pct,
            "message": self.message,
        }


def check_market_regime(smallcap100_df: pd.DataFrame) -> RegimeResult:
    """
    Evaluate the market regime based on Nifty SmallCap 100 vs its 50 SMA.

    Parameters
    ----------
    smallcap100_df : pd.DataFrame
        OHLCV DataFrame for the Nifty SmallCap 100 index.

    Returns
    -------
    RegimeResult
    """
    result = RegimeResult()

    if smallcap100_df is None or smallcap100_df.empty or len(smallcap100_df) < 50:
        result.regime = MarketRegime.YELLOW
        result.message = "SmallCap 100 data insufficient — treating as YELLOW caution"
        return result

    s50 = sma(smallcap100_df["Close"], 50)
    close = float(smallcap100_df["Close"].iloc[-1])
    sma50_val = float(s50.dropna().iloc[-1])

    pct_vs = (close - sma50_val) / sma50_val * 100

    result.smallcap100_close = close
    result.smallcap100_sma50 = sma50_val
    result.pct_vs_sma50 = pct_vs

    if close < sma50_val:
        result.regime = MarketRegime.RED
        result.max_risk_pct = 0.25
        result.message = (
            f"RED LIGHT: SmallCap100 {pct_vs:.1f}% below 50 SMA. "
            "Halting new buys / Max Risk reduced to 0.25%."
        )
    elif pct_vs < 3.0:
        result.regime = MarketRegime.YELLOW
        result.max_risk_pct = 0.5
        result.message = (
            f"YELLOW: SmallCap100 only {pct_vs:.1f}% above 50 SMA. "
            "Exercise caution, reduce position sizes."
        )
    else:
        result.regime = MarketRegime.GREEN
        result.max_risk_pct = 1.0
        result.message = (
            f"GREEN: SmallCap100 {pct_vs:.1f}% above 50 SMA. Normal conditions."
        )

    return result


@dataclass
class TSLUpdate:
    """Trailing Stop-Loss update suggestion."""

    ticker: str
    current_price: float
    avg_entry_cost: float
    initial_stop_loss: float
    initial_risk_per_share: float
    current_r_multiple: float = 0.0

    # TSL recommendations
    suggested_stop_loss: float = 0.0
    tsl_basis: str = ""  # "breakeven", "10_ema", "20_ema", "initial"
    climax_alert: bool = False
    climax_message: str = field(default="")

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "current_price": self.current_price,
            "avg_entry_cost": self.avg_entry_cost,
            "initial_stop_loss": self.initial_stop_loss,
            "current_r_multiple": round(self.current_r_multiple, 2),
            "suggested_stop_loss": round(self.suggested_stop_loss, 2),
            "tsl_basis": self.tsl_basis,
            "climax_alert": self.climax_alert,
            "climax_message": self.climax_message,
        }


def compute_trailing_stop(
    ticker: str,
    df: pd.DataFrame,
    avg_entry_cost: float,
    initial_stop_loss: float,
) -> TSLUpdate:
    """
    Compute the current trailing stop-loss recommendation.

    Parameters
    ----------
    ticker : str
    df : pd.DataFrame       Recent OHLCV data for the stock.
    avg_entry_cost : float  Average entry price (may include pyramiding).
    initial_stop_loss : float  Original stop-loss set at entry.

    Returns
    -------
    TSLUpdate
    """
    update = TSLUpdate(
        ticker=ticker,
        current_price=0.0,
        avg_entry_cost=avg_entry_cost,
        initial_stop_loss=initial_stop_loss,
        initial_risk_per_share=avg_entry_cost - initial_stop_loss,
    )

    if df is None or df.empty:
        update.suggested_stop_loss = initial_stop_loss
        update.tsl_basis = "initial"
        return update

    close = float(df["Close"].iloc[-1])
    update.current_price = close

    risk = avg_entry_cost - initial_stop_loss
    if risk <= 0:
        update.suggested_stop_loss = initial_stop_loss
        update.tsl_basis = "initial"
        return update

    r_multiple = (close - avg_entry_cost) / risk
    update.current_r_multiple = r_multiple

    # ── Climax exit detection ─────────────────────────────────────────────────
    if len(df) >= 2:
        prev_close = float(df["Close"].iloc[-2])
        day_gain_pct = (close - prev_close) / prev_close * 100 if prev_close > 0 else 0.0
        if day_gain_pct >= CLIMAX_UPPER_CIRCUIT_PCT:
            update.climax_alert = True
            if day_gain_pct >= UPPER_CIRCUIT_EXTENDED_PCT:
                update.climax_message = (
                    f"CLIMAX TOP ALERT: {ticker} hit +{day_gain_pct:.1f}% today (upper circuit). "
                    "Consider selling 50-100% of position immediately."
                )
            else:
                update.climax_message = (
                    f"CLIMAX ALERT: {ticker} up +{day_gain_pct:.1f}% today after extended run. "
                    "Consider selling 50% of position."
                )

    # ── Choose trailing stop basis ────────────────────────────────────────────
    adr = adr_pct(df, window=20)

    if r_multiple >= BREAKEVEN_TRIGGER_R:
        # Trail to breakeven (avg entry cost)
        breakeven_stop = avg_entry_cost

        # Also compute EMA-based trail
        ema_window = 10 if adr >= ADR_EMA_FAST_THRESHOLD else 20
        ema_series = ema(df["Close"], ema_window)
        ema_val = float(ema_series.dropna().iloc[-1]) if not ema_series.dropna().empty else 0.0

        # Use whichever is higher (more protective)
        if ema_val > breakeven_stop:
            update.suggested_stop_loss = ema_val
            update.tsl_basis = f"{ema_window}_ema"
        else:
            update.suggested_stop_loss = breakeven_stop
            update.tsl_basis = "breakeven"
    else:
        # Still below 2R: keep initial stop (or EMA if it's above initial)
        ema_window = 10 if adr >= ADR_EMA_FAST_THRESHOLD else 20
        ema_series = ema(df["Close"], ema_window)
        if not ema_series.dropna().empty:
            ema_val = float(ema_series.dropna().iloc[-1])
            if ema_val > initial_stop_loss:
                update.suggested_stop_loss = ema_val
                update.tsl_basis = f"{ema_window}_ema"
            else:
                update.suggested_stop_loss = initial_stop_loss
                update.tsl_basis = "initial"
        else:
            update.suggested_stop_loss = initial_stop_loss
            update.tsl_basis = "initial"

    return update


def check_gap_down_exit(
    ticker: str,
    open_price: float,
    trailing_stop_loss: float,
) -> bool:
    """
    First Tick Rule: if today's open is below the TSL, return True (sell immediately).

    Parameters
    ----------
    ticker : str
    open_price : float           Today's opening price at 9:15 AM IST.
    trailing_stop_loss : float   Current hard stop-loss level.
    """
    if open_price < trailing_stop_loss:
        logger.warning(
            "FIRST TICK RULE TRIGGERED: %s opened at %.2f below TSL %.2f. "
            "SELL IMMEDIATELY.",
            ticker, open_price, trailing_stop_loss,
        )
        return True
    return False
