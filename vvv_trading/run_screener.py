"""
Main screener orchestrator.
Chains Modules 1 → 2 → 3 to produce the final list of actionable stocks.

Usage:
    python -m vvv_trading.run_screener
"""

from __future__ import annotations

import logging
from datetime import datetime

import pandas as pd

from vvv_trading.data.ingestion import download_bulk, get_index_data
from vvv_trading.data.fundamental import get_quarterly_financials
from vvv_trading.data.universe import get_universe, get_sector_map, NIFTY_SMALLCAP100_TICKER
from vvv_trading.db.database import init_db, save_screener_results
from vvv_trading.modules.stage2_screener import check_stage2
from vvv_trading.modules.fundamental_overlay import check_fundamentals
from vvv_trading.modules.sector_breadth import (
    compute_sector_breadth,
    get_top_sectors,
    sector_stats_to_df,
)
from vvv_trading.modules.trade_management import check_market_regime

logger = logging.getLogger(__name__)


def run_screener(
    save_to_db: bool = True,
    top_n_sectors: int = 5,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run the full VVV screening pipeline.

    Returns
    -------
    (results_df, sector_df)
        results_df : DataFrame of all screened stocks with pass/fail columns.
        sector_df  : DataFrame of sector breadth statistics.
    """
    logging.basicConfig(level=logging.INFO)
    run_date = datetime.utcnow()

    universe = get_universe()
    sector_map = get_sector_map()
    tickers = [s["ticker"] for s in universe]
    name_map = {s["ticker"]: s["name"] for s in universe}

    logger.info("Starting VVV Screener — %d stocks in universe", len(tickers))

    # ── Download price data ────────────────────────────────────────────────────
    logger.info("Downloading price data...")
    price_data = download_bulk(tickers)

    # ── Market regime filter ───────────────────────────────────────────────────
    logger.info("Checking market regime (SmallCap 100)...")
    sc100_df = get_index_data(NIFTY_SMALLCAP100_TICKER)
    regime = check_market_regime(sc100_df)
    logger.info("Market Regime: %s — %s", regime.regime.value, regime.message)

    # ── Module 3: Sector breadth (run on all stocks first) ────────────────────
    logger.info("Computing sector breadth...")
    sector_stats = compute_sector_breadth(price_data, sector_map)
    top_sectors = get_top_sectors(sector_stats, n=top_n_sectors)
    sector_df = sector_stats_to_df(sector_stats)
    logger.info("Top %d sectors: %s", top_n_sectors, ", ".join(sorted(top_sectors)))

    # ── Module 1 + 2 + sector filter ──────────────────────────────────────────
    all_rows: list[dict] = []

    for stock in universe:
        ticker = stock["ticker"]
        sector = stock["sector"]
        df = price_data.get(ticker, pd.DataFrame())

        row: dict = {
            "run_date": run_date,
            "ticker": ticker,
            "name": name_map.get(ticker, ""),
            "sector": sector,
            "passed_stage2": 0,
            "passed_fundamental": 0,
            "passed_sector": 0,
            "final_pass": 0,
            "notes": "",
        }

        # Stage 2 check
        s2 = check_stage2(ticker, df)
        row.update(
            {
                "close": s2.close,
                "sma50": s2.sma50,
                "sma150": s2.sma150,
                "sma200": s2.sma200,
                "week52_low": s2.week52_low,
                "week52_high": s2.week52_high,
                "avg_volume_50": s2.avg_volume_50d,
                "passed_stage2": int(s2.passed),
            }
        )

        if not s2.passed:
            row["notes"] = f"Stage2 FAIL: {s2.reason}"
            all_rows.append(row)
            continue

        # Fundamental check
        fund_data = get_quarterly_financials(ticker)
        fund = check_fundamentals(ticker, fund_data)
        row.update(
            {
                "eps_growth_pct": fund.eps_growth_pct,
                "revenue_growth_pct": fund.revenue_growth_pct,
                "is_turnaround": int(fund.is_turnaround),
                "passed_fundamental": int(fund.passed),
            }
        )

        if not fund.passed:
            row["notes"] = f"Fundamental FAIL: {fund.reason}"
            all_rows.append(row)
            continue

        # Sector filter
        in_top_sector = sector in top_sectors
        row["passed_sector"] = int(in_top_sector)
        if not in_top_sector:
            sector_rank = sector_stats.get(sector)
            rank_str = f"rank {sector_rank.rank}" if sector_rank else "unranked"
            row["notes"] = f"Sector FAIL: {sector} is {rank_str} (need top {top_n_sectors})"
            all_rows.append(row)
            continue

        # All passed!
        sector_rank_val = sector_stats.get(sector)
        row["sector_rank"] = sector_rank_val.rank if sector_rank_val else 99
        row["final_pass"] = 1
        row["notes"] = f"ALL PASS | Regime: {regime.regime.value}"
        all_rows.append(row)

    results_df = pd.DataFrame(all_rows)

    # ── Persist to DB ──────────────────────────────────────────────────────────
    if save_to_db and not results_df.empty:
        try:
            engine = init_db()
            save_screener_results(all_rows, engine=engine)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not save to DB: %s", exc)

    passed = results_df[results_df["final_pass"] == 1] if not results_df.empty else results_df
    logger.info(
        "Screener complete: %d / %d stocks passed all filters",
        len(passed),
        len(results_df),
    )
    return results_df, sector_df


if __name__ == "__main__":
    results, sectors = run_screener()
    print("\n=== SECTOR BREADTH ===")
    print(sectors.to_string(index=False))
    print("\n=== PASSING STOCKS ===")
    passing = results[results["final_pass"] == 1][
        ["ticker", "name", "sector", "close", "eps_growth_pct", "revenue_growth_pct"]
    ]
    if passing.empty:
        print("No stocks passed all filters.")
    else:
        print(passing.to_string(index=False))
