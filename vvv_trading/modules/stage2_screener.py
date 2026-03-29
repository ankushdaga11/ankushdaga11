"""
Module 1 — Stage 2 Trend Screener (Mark Minervini method).

Checks all six strict criteria for a Stage 2 uptrend:
1. Price above 50, 150, and 200 SMA.
2. 50 SMA > 150 SMA > 200 SMA (correct alignment).
3. 200 SMA trending up for at least 1 month (20 trading days).
4. Price at least 30% above its 52-week low.
5. Price within 25% of its 52-week high.
6. Liquidity: avg daily volume (50d) > 100,000 OR market cap > INR 500 Cr.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pandas as pd

from vvv_trading.utils.helpers import sma

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────────────────────────
MIN_AVG_VOLUME = 100_000          # shares
MIN_MARKET_CAP_INR_CR = 500       # crores (approx — checked via yfinance info)
WEEKS_52 = 252                    # trading days in a year
SMA200_TREND_LOOKBACK = 20        # trading days (≈ 1 calendar month)
MIN_PCT_ABOVE_52W_LOW = 30.0      # %
MAX_PCT_BELOW_52W_HIGH = 25.0     # %


@dataclass
class Stage2Result:
    """Result object for a single Stage 2 check."""

    ticker: str
    passed: bool = False

    # Individual criteria results
    price_above_all_smas: bool = False
    sma_alignment_correct: bool = False
    sma200_trending_up: bool = False
    pct_above_52w_low: float = 0.0
    pct_below_52w_high: float = 0.0
    passes_52w_low_check: bool = False
    passes_52w_high_check: bool = False
    passes_liquidity: bool = False

    # Key values
    close: float = 0.0
    sma50: float = 0.0
    sma150: float = 0.0
    sma200: float = 0.0
    sma200_20d_ago: float = 0.0
    week52_low: float = 0.0
    week52_high: float = 0.0
    avg_volume_50d: float = 0.0

    reason: str = field(default="")

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "stage2_passed": self.passed,
            "close": self.close,
            "sma50": self.sma50,
            "sma150": self.sma150,
            "sma200": self.sma200,
            "sma200_20d_ago": self.sma200_20d_ago,
            "week52_low": self.week52_low,
            "week52_high": self.week52_high,
            "pct_above_52w_low": self.pct_above_52w_low,
            "pct_below_52w_high": self.pct_below_52w_high,
            "avg_volume_50d": self.avg_volume_50d,
            "price_above_all_smas": self.price_above_all_smas,
            "sma_alignment_correct": self.sma_alignment_correct,
            "sma200_trending_up": self.sma200_trending_up,
            "passes_52w_low_check": self.passes_52w_low_check,
            "passes_52w_high_check": self.passes_52w_high_check,
            "passes_liquidity": self.passes_liquidity,
            "reason": self.reason,
        }


def check_stage2(
    ticker: str,
    df: pd.DataFrame,
    market_cap_inr_cr: float | None = None,
) -> Stage2Result:
    """
    Run all Stage 2 checks for a single ticker.

    Parameters
    ----------
    ticker : str
        Stock ticker symbol.
    df : pd.DataFrame
        OHLCV DataFrame with at least 252 rows, indexed by Date.
        Must contain columns: Open, High, Low, Close, Volume.
    market_cap_inr_cr : float, optional
        Market capitalisation in INR Crores (used for liquidity fallback).

    Returns
    -------
    Stage2Result
    """
    result = Stage2Result(ticker=ticker)

    if df is None or df.empty or len(df) < 200:
        result.reason = "Insufficient data (need 200+ rows)"
        return result

    # Ensure required columns
    required = {"Open", "High", "Low", "Close", "Volume"}
    if not required.issubset(df.columns):
        result.reason = "Missing required OHLCV columns"
        return result

    # ── Compute SMAs ──────────────────────────────────────────────────────────
    s50 = sma(df["Close"], 50)
    s150 = sma(df["Close"], 150)
    s200 = sma(df["Close"], 200)

    # Latest values
    close = float(df["Close"].iloc[-1])
    sma50_val = float(s50.iloc[-1])
    sma150_val = float(s150.iloc[-1])
    sma200_val = float(s200.iloc[-1])

    # 200 SMA 20 trading days ago
    if len(s200.dropna()) < SMA200_TREND_LOOKBACK + 1:
        result.reason = "Not enough history for 200 SMA trend check"
        return result
    sma200_20d_ago = float(s200.dropna().iloc[-(SMA200_TREND_LOOKBACK + 1)])

    result.close = close
    result.sma50 = sma50_val
    result.sma150 = sma150_val
    result.sma200 = sma200_val
    result.sma200_20d_ago = sma200_20d_ago

    # ── Criterion 1: Price > 50 SMA > 150 SMA > 200 SMA ──────────────────────
    result.price_above_all_smas = (
        close > sma50_val and close > sma150_val and close > sma200_val
    )

    # ── Criterion 2: SMA alignment ────────────────────────────────────────────
    result.sma_alignment_correct = sma50_val > sma150_val > sma200_val

    # ── Criterion 3: 200 SMA trending up ─────────────────────────────────────
    result.sma200_trending_up = sma200_val > sma200_20d_ago

    # ── Criterion 4 & 5: 52-week range ───────────────────────────────────────
    last_252 = df["Close"].tail(WEEKS_52)
    week52_low = float(last_252.min())
    week52_high = float(last_252.max())
    result.week52_low = week52_low
    result.week52_high = week52_high

    pct_above_low = (close - week52_low) / week52_low * 100 if week52_low > 0 else 0.0
    pct_below_high = (week52_high - close) / week52_high * 100 if week52_high > 0 else 100.0
    result.pct_above_52w_low = pct_above_low
    result.pct_below_52w_high = pct_below_high
    result.passes_52w_low_check = pct_above_low >= MIN_PCT_ABOVE_52W_LOW
    result.passes_52w_high_check = pct_below_high <= MAX_PCT_BELOW_52W_HIGH

    # ── Criterion 6: Liquidity ────────────────────────────────────────────────
    avg_vol = float(df["Volume"].tail(50).mean())
    result.avg_volume_50d = avg_vol
    vol_ok = avg_vol >= MIN_AVG_VOLUME
    cap_ok = (market_cap_inr_cr is not None and market_cap_inr_cr >= MIN_MARKET_CAP_INR_CR)
    result.passes_liquidity = vol_ok or cap_ok

    # ── Final pass ────────────────────────────────────────────────────────────
    all_checks = [
        result.price_above_all_smas,
        result.sma_alignment_correct,
        result.sma200_trending_up,
        result.passes_52w_low_check,
        result.passes_52w_high_check,
        result.passes_liquidity,
    ]
    result.passed = all(all_checks)

    if not result.passed:
        failed = []
        if not result.price_above_all_smas:
            failed.append("price not above all SMAs")
        if not result.sma_alignment_correct:
            failed.append("SMA alignment incorrect")
        if not result.sma200_trending_up:
            failed.append("200 SMA not trending up")
        if not result.passes_52w_low_check:
            failed.append(f"only {pct_above_low:.1f}% above 52w low (need 30%)")
        if not result.passes_52w_high_check:
            failed.append(f"{pct_below_high:.1f}% below 52w high (need <=25%)")
        if not result.passes_liquidity:
            failed.append("liquidity too low")
        result.reason = "; ".join(failed)
    else:
        result.reason = "All Stage 2 criteria passed"

    return result
