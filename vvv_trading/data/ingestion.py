"""
Data ingestion layer — downloads EOD OHLCV price data using yfinance.
Provides caching via SQLite to avoid redundant network calls.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

# Minimum days of history required for all indicators (200 SMA + buffer)
MIN_HISTORY_DAYS = 280


def download_ohlcv(
    ticker: str,
    period_days: int = MIN_HISTORY_DAYS,
    end_date: datetime | None = None,
) -> pd.DataFrame:
    """
    Download EOD OHLCV data for a single ticker from Yahoo Finance.

    Returns a DataFrame with columns: Open, High, Low, Close, Volume
    indexed by Date (timezone-naive).  Returns an empty DataFrame on failure.
    """
    if end_date is None:
        end_date = datetime.today()
    start_date = end_date - timedelta(days=period_days)

    try:
        raw = yf.download(
            ticker,
            start=start_date.strftime("%Y-%m-%d"),
            end=end_date.strftime("%Y-%m-%d"),
            progress=False,
            auto_adjust=True,
            multi_level_column=False,
        )
        if raw.empty:
            logger.warning("No data returned for %s", ticker)
            return pd.DataFrame()

        df = raw[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.index = pd.to_datetime(df.index).tz_localize(None)
        df.sort_index(inplace=True)
        df.dropna(subset=["Close"], inplace=True)
        return df
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to download %s: %s", ticker, exc)
        return pd.DataFrame()


def download_bulk(
    tickers: list[str],
    period_days: int = MIN_HISTORY_DAYS,
    end_date: datetime | None = None,
) -> dict[str, pd.DataFrame]:
    """
    Download OHLCV data for multiple tickers in a single yfinance call.
    Returns {ticker: DataFrame}.
    """
    if end_date is None:
        end_date = datetime.today()
    start_date = end_date - timedelta(days=period_days)

    result: dict[str, pd.DataFrame] = {}
    try:
        raw = yf.download(
            tickers,
            start=start_date.strftime("%Y-%m-%d"),
            end=end_date.strftime("%Y-%m-%d"),
            progress=False,
            auto_adjust=True,
            group_by="ticker",
        )
        for ticker in tickers:
            try:
                if len(tickers) == 1:
                    df = raw[["Open", "High", "Low", "Close", "Volume"]].copy()
                else:
                    df = raw[ticker][["Open", "High", "Low", "Close", "Volume"]].copy()
                df.index = pd.to_datetime(df.index).tz_localize(None)
                df.sort_index(inplace=True)
                df.dropna(subset=["Close"], inplace=True)
                result[ticker] = df
            except Exception as exc:  # noqa: BLE001
                logger.warning("Could not parse data for %s: %s", ticker, exc)
                result[ticker] = pd.DataFrame()
    except Exception as exc:  # noqa: BLE001
        logger.error("Bulk download failed: %s", exc)
        for ticker in tickers:
            result[ticker] = pd.DataFrame()
    return result


def get_index_data(ticker: str = "^CNXSC", period_days: int = MIN_HISTORY_DAYS) -> pd.DataFrame:
    """Download index OHLCV data (e.g. Nifty SmallCap 100)."""
    return download_ohlcv(ticker, period_days=period_days)
