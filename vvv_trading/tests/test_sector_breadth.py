"""
Unit tests for Module 3 — Sector Breadth Engine.
"""

import numpy as np
import pandas as pd
import pytest

from vvv_trading.modules.sector_breadth import (
    compute_sector_breadth,
    get_top_sectors,
    filter_by_sector,
    sector_stats_to_df,
    SectorStats,
)


def _rising_df(n: int = 100, start: float = 50.0) -> pd.DataFrame:
    dates = pd.date_range("2023-01-01", periods=n, freq="B")
    close = start + np.arange(n) * 0.5
    return pd.DataFrame(
        {
            "Open": close * 0.998,
            "High": close * 1.005,
            "Low": close * 0.995,
            "Close": close,
            "Volume": np.full(n, 200_000),
        },
        index=dates,
    )


def _falling_df(n: int = 100, start: float = 100.0) -> pd.DataFrame:
    dates = pd.date_range("2023-01-01", periods=n, freq="B")
    close = start - np.arange(n) * 0.5
    close = np.maximum(close, 1.0)
    return pd.DataFrame(
        {
            "Open": close * 1.002,
            "High": close * 1.005,
            "Low": close * 0.995,
            "Close": close,
            "Volume": np.full(n, 200_000),
        },
        index=dates,
    )


SECTOR_MAP = {
    "A.NS": "Auto",
    "B.NS": "Auto",
    "C.NS": "IT",
    "D.NS": "IT",
    "E.NS": "Pharma",
}

PRICE_DATA_RISING = {t: _rising_df() for t in SECTOR_MAP}
PRICE_DATA_MIXED = {
    "A.NS": _rising_df(),
    "B.NS": _falling_df(),
    "C.NS": _rising_df(),
    "D.NS": _falling_df(),
    "E.NS": _rising_df(),
}


class TestComputeSectorBreadth:
    def test_returns_dict_of_sector_stats(self):
        stats = compute_sector_breadth(PRICE_DATA_RISING, SECTOR_MAP)
        assert isinstance(stats, dict)
        assert "Auto" in stats
        assert "IT" in stats

    def test_all_rising_gives_high_breadth(self):
        stats = compute_sector_breadth(PRICE_DATA_RISING, SECTOR_MAP)
        auto = stats["Auto"]
        assert auto.above_sma20_pct == 100.0
        assert auto.breadth_score > 50.0

    def test_ranks_are_assigned(self):
        stats = compute_sector_breadth(PRICE_DATA_RISING, SECTOR_MAP)
        ranks = {s.rank for s in stats.values()}
        assert min(ranks) == 1
        assert len(ranks) == len(stats)

    def test_empty_price_data_handled(self):
        price_data = {t: pd.DataFrame() for t in SECTOR_MAP}
        stats = compute_sector_breadth(price_data, SECTOR_MAP)
        for s in stats.values():
            assert s.above_sma20_pct == 0.0

    def test_unknown_ticker_mapped_to_unknown_sector(self):
        price_data = {"X.NS": _rising_df()}
        sector_map = {}  # no mapping
        stats = compute_sector_breadth(price_data, sector_map)
        assert "Unknown" in stats


class TestGetTopSectors:
    def test_returns_correct_number(self):
        stats = compute_sector_breadth(PRICE_DATA_RISING, SECTOR_MAP)
        top = get_top_sectors(stats, n=2)
        assert len(top) == 2

    def test_returns_all_when_n_exceeds_sectors(self):
        stats = compute_sector_breadth(PRICE_DATA_RISING, SECTOR_MAP)
        top = get_top_sectors(stats, n=100)
        assert len(top) == len(stats)


class TestFilterBySector:
    def test_filters_correctly(self):
        tickers = list(SECTOR_MAP.keys())
        filtered = filter_by_sector(tickers, SECTOR_MAP, {"Auto"})
        assert set(filtered) == {"A.NS", "B.NS"}

    def test_empty_top_sectors_returns_empty(self):
        tickers = list(SECTOR_MAP.keys())
        filtered = filter_by_sector(tickers, SECTOR_MAP, set())
        assert filtered == []


class TestSectorStatsDf:
    def test_returns_dataframe(self):
        stats = compute_sector_breadth(PRICE_DATA_RISING, SECTOR_MAP)
        df = sector_stats_to_df(stats)
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        assert "sector" in df.columns
        assert "breadth_score" in df.columns
