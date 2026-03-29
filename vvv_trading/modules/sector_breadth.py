"""
Module 3 — Valvo Sector Breadth Engine.

For each sector in the universe:
- Count what percentage of its constituent stocks are above their 20, 50, and 200 SMAs.
- Compute a composite breadth score.
- Rank sectors and return the top-N (default 5).
- Drop any stock not belonging to the top-N sectors.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pandas as pd

from vvv_trading.utils.helpers import sma

logger = logging.getLogger(__name__)

TOP_N_SECTORS = 5


@dataclass
class SectorStats:
    """Breadth statistics for a single sector."""

    sector: str
    total_stocks: int = 0
    above_sma20_pct: float = 0.0
    above_sma50_pct: float = 0.0
    above_sma200_pct: float = 0.0
    breadth_score: float = 0.0  # composite weighted score
    rank: int = 0

    def to_dict(self) -> dict:
        return {
            "sector": self.sector,
            "total_stocks": self.total_stocks,
            "above_sma20_pct": round(self.above_sma20_pct, 1),
            "above_sma50_pct": round(self.above_sma50_pct, 1),
            "above_sma200_pct": round(self.above_sma200_pct, 1),
            "breadth_score": round(self.breadth_score, 2),
            "rank": self.rank,
        }


def _is_above_sma(df: pd.DataFrame, window: int) -> bool:
    """Return True if the last close is above the given SMA."""
    if df is None or df.empty or len(df) < window:
        return False
    s = sma(df["Close"], window)
    if s.isna().all():
        return False
    close = float(df["Close"].iloc[-1])
    sma_val = float(s.dropna().iloc[-1])
    return close > sma_val


def compute_sector_breadth(
    price_data: dict[str, pd.DataFrame],
    sector_map: dict[str, str],
) -> dict[str, SectorStats]:
    """
    Compute breadth statistics for every sector.

    Parameters
    ----------
    price_data : dict[str, pd.DataFrame]
        {ticker: OHLCV DataFrame}.
    sector_map : dict[str, str]
        {ticker: sector_name}.

    Returns
    -------
    dict[str, SectorStats]  keyed by sector name.
    """
    # Gather per-sector boolean flags
    sector_flags: dict[str, list[dict]] = {}
    for ticker, df in price_data.items():
        sector = sector_map.get(ticker, "Unknown")
        if sector not in sector_flags:
            sector_flags[sector] = []
        if df is None or df.empty:
            continue
        sector_flags[sector].append(
            {
                "above20": _is_above_sma(df, 20),
                "above50": _is_above_sma(df, 50),
                "above200": _is_above_sma(df, 200),
            }
        )

    stats: dict[str, SectorStats] = {}
    for sector, flags in sector_flags.items():
        n = len(flags)
        if n == 0:
            stats[sector] = SectorStats(sector=sector)
            continue
        a20 = sum(f["above20"] for f in flags) / n * 100
        a50 = sum(f["above50"] for f in flags) / n * 100
        a200 = sum(f["above200"] for f in flags) / n * 100
        # Weighted composite: short-term (20) > mid (50) > long-term (200)
        score = 0.5 * a20 + 0.3 * a50 + 0.2 * a200
        stats[sector] = SectorStats(
            sector=sector,
            total_stocks=n,
            above_sma20_pct=a20,
            above_sma50_pct=a50,
            above_sma200_pct=a200,
            breadth_score=score,
        )

    # Rank sectors by breadth score (rank 1 = best)
    ranked = sorted(stats.values(), key=lambda s: s.breadth_score, reverse=True)
    for rank, s in enumerate(ranked, start=1):
        s.rank = rank

    return stats


def get_top_sectors(sector_stats: dict[str, SectorStats], n: int = TOP_N_SECTORS) -> set[str]:
    """Return the set of top-N sector names."""
    ranked = sorted(sector_stats.values(), key=lambda s: s.breadth_score, reverse=True)
    return {s.sector for s in ranked[:n]}


def filter_by_sector(
    tickers: list[str],
    sector_map: dict[str, str],
    top_sectors: set[str],
) -> list[str]:
    """Return only tickers that belong to one of the top sectors."""
    return [t for t in tickers if sector_map.get(t) in top_sectors]


def sector_stats_to_df(sector_stats: dict[str, SectorStats]) -> pd.DataFrame:
    """Convert sector stats dict to a sorted DataFrame."""
    rows = [s.to_dict() for s in sector_stats.values()]
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values("breadth_score", ascending=False).reset_index(drop=True)
    return df
