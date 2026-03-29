"""
Fundamental data layer.
Fetches EPS and Sales/Revenue quarterly data from Yahoo Finance via yfinance.
Falls back gracefully when data is unavailable.
"""

from __future__ import annotations

import logging

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


def get_quarterly_financials(ticker: str) -> dict:
    """
    Fetch most-recent and year-ago quarterly EPS & Revenue for a ticker.

    Returns a dict:
    {
        "eps_current_q": float | None,
        "eps_year_ago_q": float | None,
        "eps_growth_pct": float | None,   # YoY %
        "revenue_current_q": float | None,
        "revenue_year_ago_q": float | None,
        "revenue_growth_pct": float | None,
        "is_turnaround": bool,            # EPS was negative, now positive
        "error": str | None,
    }
    """
    result: dict = {
        "eps_current_q": None,
        "eps_year_ago_q": None,
        "eps_growth_pct": None,
        "revenue_current_q": None,
        "revenue_year_ago_q": None,
        "revenue_growth_pct": None,
        "is_turnaround": False,
        "error": None,
    }
    try:
        stock = yf.Ticker(ticker)

        # --- EPS (Earnings) ---
        income_q: pd.DataFrame = stock.quarterly_income_stmt
        if income_q is not None and not income_q.empty:
            eps_row = None
            for candidate in ["Diluted EPS", "Basic EPS", "Net Income"]:
                if candidate in income_q.index:
                    eps_row = income_q.loc[candidate]
                    break

            if eps_row is not None and len(eps_row) >= 5:
                cols = eps_row.dropna()
                if len(cols) >= 5:
                    current_q = float(cols.iloc[0])
                    year_ago_q = float(cols.iloc[4])
                    result["eps_current_q"] = current_q
                    result["eps_year_ago_q"] = year_ago_q
                    if year_ago_q != 0:
                        result["eps_growth_pct"] = (current_q - year_ago_q) / abs(year_ago_q) * 100
                    # Turnaround: was negative, now positive
                    if year_ago_q < 0 and current_q > 0:
                        result["is_turnaround"] = True

        # --- Revenue ---
        if income_q is not None and not income_q.empty:
            rev_row = None
            for candidate in ["Total Revenue", "Revenue"]:
                if candidate in income_q.index:
                    rev_row = income_q.loc[candidate]
                    break

            if rev_row is not None:
                cols = rev_row.dropna()
                if len(cols) >= 5:
                    current_rev = float(cols.iloc[0])
                    year_ago_rev = float(cols.iloc[4])
                    result["revenue_current_q"] = current_rev
                    result["revenue_year_ago_q"] = year_ago_rev
                    if year_ago_rev != 0:
                        result["revenue_growth_pct"] = (
                            (current_rev - year_ago_rev) / abs(year_ago_rev) * 100
                        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Fundamental data fetch failed for %s: %s", ticker, exc)
        result["error"] = str(exc)

    return result
