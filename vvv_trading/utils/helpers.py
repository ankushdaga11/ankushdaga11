"""
Common utility helpers for technical indicator calculations.
All functions operate on pandas Series or DataFrames.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    """Simple Moving Average."""
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, window: int) -> pd.Series:
    """Exponential Moving Average."""
    return series.ewm(span=window, adjust=False, min_periods=window).mean()


def adr_pct(df: pd.DataFrame, window: int = 20) -> float:
    """
    Average Daily Range as a percentage of closing price.
    ADR% = mean((High - Low) / Low * 100) over `window` days.
    """
    if df.empty or len(df) < window:
        return 0.0
    daily_range = (df["High"] - df["Low"]) / df["Low"] * 100
    return float(daily_range.tail(window).mean())


def is_above_sma(price: float, sma_value: float) -> bool:
    """Return True if price is above the given SMA value."""
    return price > sma_value


def pct_from_low(price: float, low_52w: float) -> float:
    """Return percentage above the 52-week low."""
    if low_52w <= 0:
        return 0.0
    return (price - low_52w) / low_52w * 100


def pct_from_high(price: float, high_52w: float) -> float:
    """Return percentage below the 52-week high (positive means below high)."""
    if high_52w <= 0:
        return 0.0
    return (high_52w - price) / high_52w * 100


def safe_pct_change(current: float | None, prior: float | None) -> float | None:
    """Calculate percentage change safely, returning None on division-by-zero."""
    if current is None or prior is None or prior == 0:
        return None
    return (current - prior) / abs(prior) * 100


def rs_rating(stock_returns: pd.Series, index_returns: pd.Series) -> float:
    """
    Relative Strength rating (0-100 scale approximation).
    Higher is stronger vs benchmark.
    """
    if stock_returns.empty or index_returns.empty:
        return 50.0
    combined = (stock_returns - index_returns).dropna()
    if combined.empty:
        return 50.0
    pct_rank = float(np.percentile(combined, 75))
    rs = min(max((pct_rank + 1) * 50, 0), 100)
    return rs


def compute_smас(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add SMA columns (10, 20, 50, 150, 200) to price DataFrame.
    Returns a copy with additional columns.
    """
    out = df.copy()
    for period in [10, 20, 50, 150, 200]:
        out[f"SMA{period}"] = sma(out["Close"], period)
    return out
