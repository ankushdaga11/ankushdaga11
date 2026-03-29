"""
Database layer — SQLite-backed storage for screener results and trade log.
Uses SQLAlchemy Core for portability (easy switch to PostgreSQL).
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    text,
)
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

_DEFAULT_DB_PATH = Path(__file__).parent.parent / "data" / "vvv_trading.db"


def get_engine(db_path: str | Path | None = None) -> Engine:
    """Return a SQLAlchemy engine for the SQLite database."""
    if db_path is None:
        db_path = _DEFAULT_DB_PATH
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    url = f"sqlite:///{db_path}"
    return create_engine(url, echo=False, future=True)


metadata = MetaData()

# ── Screener results ──────────────────────────────────────────────────────────
screener_results = Table(
    "screener_results",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("run_date", DateTime, default=datetime.utcnow),
    Column("ticker", String(20), nullable=False),
    Column("name", String(100)),
    Column("sector", String(50)),
    Column("close", Float),
    Column("sma50", Float),
    Column("sma150", Float),
    Column("sma200", Float),
    Column("week52_low", Float),
    Column("week52_high", Float),
    Column("avg_volume_50", Float),
    Column("eps_growth_pct", Float),
    Column("revenue_growth_pct", Float),
    Column("is_turnaround", Integer),
    Column("sector_rank", Integer),
    Column("passed_stage2", Integer),
    Column("passed_fundamental", Integer),
    Column("passed_sector", Integer),
    Column("final_pass", Integer),
    Column("notes", Text),
)

# ── Trade log ─────────────────────────────────────────────────────────────────
trade_log = Table(
    "trade_log",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("entry_date", DateTime, default=datetime.utcnow),
    Column("ticker", String(20), nullable=False),
    Column("entry_price", Float),
    Column("stop_loss", Float),
    Column("portfolio_equity", Float),
    Column("shares_tranche1", Float),
    Column("shares_tranche2", Float),
    Column("total_shares", Float),
    Column("risk_amount", Float),
    Column("position_value", Float),
    Column("risk_pct", Float),
    Column("position_pct", Float),
    Column("status", String(20), default="OPEN"),
    Column("exit_price", Float),
    Column("exit_date", DateTime),
    Column("pnl", Float),
    Column("notes", Text),
)


def init_db(engine: Engine | None = None) -> Engine:
    """Create all tables if they don't exist. Returns the engine."""
    if engine is None:
        engine = get_engine()
    metadata.create_all(engine)
    return engine


def save_screener_results(results: list[dict], engine: Engine | None = None) -> None:
    """Persist screener result rows to the database."""
    if not results:
        return
    if engine is None:
        engine = get_engine()
    init_db(engine)
    with engine.begin() as conn:
        conn.execute(screener_results.insert(), results)
    logger.info("Saved %d screener results to DB", len(results))


def load_screener_results(engine: Engine | None = None, limit: int = 500) -> pd.DataFrame:
    """Load the most recent screener results from the database."""
    if engine is None:
        engine = get_engine()
    init_db(engine)
    query = text(
        "SELECT * FROM screener_results ORDER BY run_date DESC, final_pass DESC LIMIT :lim"
    )
    with engine.connect() as conn:
        df = pd.read_sql(query, conn, params={"lim": limit})
    return df


def save_trade(trade: dict, engine: Engine | None = None) -> None:
    """Insert a new trade into the trade log."""
    if engine is None:
        engine = get_engine()
    init_db(engine)
    with engine.begin() as conn:
        conn.execute(trade_log.insert(), [trade])
    logger.info("Trade logged for %s", trade.get("ticker"))


def load_trades(engine: Engine | None = None) -> pd.DataFrame:
    """Load all trades from the trade log."""
    if engine is None:
        engine = get_engine()
    init_db(engine)
    query = text("SELECT * FROM trade_log ORDER BY entry_date DESC")
    with engine.connect() as conn:
        df = pd.read_sql(query, conn)
    return df
