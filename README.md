# VVV Momentum Swing Trading System

An automated Python-based swing trading system and Streamlit dashboard for the Indian Stock Market (NSE/BSE).

## Strategy

**Techno-Fundamental Momentum Breakout** - Minervini / CANSLIM / Qullamaggie hybrid.

## Architecture

```
vvv_trading/
├── modules/
│   ├── stage2_screener.py      # Module 1: Stage 2 Trend Filter
│   ├── fundamental_overlay.py  # Module 2: CANSLIM Fundamental Filter
│   ├── sector_breadth.py       # Module 3: Valvo Sector Breadth Engine
│   ├── position_sizing.py      # Module 4: Risk & Position Sizing
│   └── trade_management.py     # Module 5: Trade Management & Exit Rules
├── data/
│   ├── ingestion.py            # Data download (yfinance)
│   ├── fundamental.py          # Fundamental data (Yahoo Finance API)
│   └── universe.py             # Stock universe (Nifty 500 list)
├── db/
│   └── database.py             # SQLite database layer
├── utils/
│   └── helpers.py              # Common utilities
├── tests/                      # Unit tests
└── app.py                      # Streamlit Dashboard (Module 6)
```

## Modules

| Module | Description |
|--------|-------------|
| 1 - Stage 2 Screener | Minervini Stage 2 uptrend filter (SMA alignment, 52-week range, liquidity) |
| 2 - Fundamental Overlay | CANSLIM EPS & Sales growth checks (>20% YoY) |
| 3 - Valvo Sector Engine | Sector breadth ranking - only top-5 sectors allowed |
| 4 - Position Sizing | Qullamaggie risk rules (1% max risk, 20% max position, pyramiding) |
| 5 - Trade Management | Market regime filter, trailing stop-loss, climax exit alerts |
| 6 - Streamlit Dashboard | Interactive UI with market health, sector chart, bird's-eye grid, trade planner |

## Setup

```bash
pip install -r requirements.txt
```

## Run Dashboard

```bash
streamlit run vvv_trading/app.py
```

## Run Screener (CLI)

```bash
python -m vvv_trading.run_screener
```

## Run Tests

```bash
pytest vvv_trading/tests/ -v
```
