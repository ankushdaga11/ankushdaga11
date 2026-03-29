"""
Nifty 500 stock universe with sector mapping.
Tickers use the Yahoo Finance suffix '.NS' (NSE).
This is a representative subset; in production replace with a live API fetch.
"""

from __future__ import annotations

NIFTY500_UNIVERSE: list[dict] = [
    # --- AUTO ---
    {"ticker": "MARUTI.NS", "name": "Maruti Suzuki", "sector": "Auto"},
    {"ticker": "TATAMOTORS.NS", "name": "Tata Motors", "sector": "Auto"},
    {"ticker": "M&M.NS", "name": "Mahindra & Mahindra", "sector": "Auto"},
    {"ticker": "BAJAJ-AUTO.NS", "name": "Bajaj Auto", "sector": "Auto"},
    {"ticker": "HEROMOTOCO.NS", "name": "Hero MotoCorp", "sector": "Auto"},
    {"ticker": "EICHERMOT.NS", "name": "Eicher Motors", "sector": "Auto"},
    # --- BANKING ---
    {"ticker": "HDFCBANK.NS", "name": "HDFC Bank", "sector": "Banking"},
    {"ticker": "ICICIBANK.NS", "name": "ICICI Bank", "sector": "Banking"},
    {"ticker": "KOTAKBANK.NS", "name": "Kotak Mahindra Bank", "sector": "Banking"},
    {"ticker": "AXISBANK.NS", "name": "Axis Bank", "sector": "Banking"},
    {"ticker": "SBIN.NS", "name": "State Bank of India", "sector": "Banking"},
    {"ticker": "INDUSINDBK.NS", "name": "IndusInd Bank", "sector": "Banking"},
    # --- PHARMA ---
    {"ticker": "SUNPHARMA.NS", "name": "Sun Pharmaceutical", "sector": "Pharma"},
    {"ticker": "DRREDDY.NS", "name": "Dr. Reddy's Laboratories", "sector": "Pharma"},
    {"ticker": "CIPLA.NS", "name": "Cipla", "sector": "Pharma"},
    {"ticker": "DIVISLAB.NS", "name": "Divi's Laboratories", "sector": "Pharma"},
    {"ticker": "BIOCON.NS", "name": "Biocon", "sector": "Pharma"},
    # --- IT ---
    {"ticker": "TCS.NS", "name": "Tata Consultancy Services", "sector": "IT"},
    {"ticker": "INFY.NS", "name": "Infosys", "sector": "IT"},
    {"ticker": "WIPRO.NS", "name": "Wipro", "sector": "IT"},
    {"ticker": "HCLTECH.NS", "name": "HCL Technologies", "sector": "IT"},
    {"ticker": "TECHM.NS", "name": "Tech Mahindra", "sector": "IT"},
    {"ticker": "LTIM.NS", "name": "LTIMindtree", "sector": "IT"},
    # --- DEFENCE ---
    {"ticker": "HAL.NS", "name": "Hindustan Aeronautics", "sector": "Defence"},
    {"ticker": "BEL.NS", "name": "Bharat Electronics", "sector": "Defence"},
    {"ticker": "BHEL.NS", "name": "Bharat Heavy Electricals", "sector": "Defence"},
    {"ticker": "COCHINSHIP.NS", "name": "Cochin Shipyard", "sector": "Defence"},
    {"ticker": "MAZDOCK.NS", "name": "Mazagon Dock Shipbuilders", "sector": "Defence"},
    # --- ENERGY ---
    {"ticker": "RELIANCE.NS", "name": "Reliance Industries", "sector": "Energy"},
    {"ticker": "ONGC.NS", "name": "ONGC", "sector": "Energy"},
    {"ticker": "POWERGRID.NS", "name": "Power Grid Corporation", "sector": "Energy"},
    {"ticker": "NTPC.NS", "name": "NTPC", "sector": "Energy"},
    {"ticker": "ADANIGREEN.NS", "name": "Adani Green Energy", "sector": "Energy"},
    # --- FMCG ---
    {"ticker": "HINDUNILVR.NS", "name": "Hindustan Unilever", "sector": "FMCG"},
    {"ticker": "ITC.NS", "name": "ITC", "sector": "FMCG"},
    {"ticker": "NESTLEIND.NS", "name": "Nestle India", "sector": "FMCG"},
    {"ticker": "BRITANNIA.NS", "name": "Britannia Industries", "sector": "FMCG"},
    {"ticker": "DABUR.NS", "name": "Dabur India", "sector": "FMCG"},
    # --- METALS ---
    {"ticker": "TATASTEEL.NS", "name": "Tata Steel", "sector": "Metals"},
    {"ticker": "HINDALCO.NS", "name": "Hindalco Industries", "sector": "Metals"},
    {"ticker": "JSWSTEEL.NS", "name": "JSW Steel", "sector": "Metals"},
    {"ticker": "SAIL.NS", "name": "Steel Authority of India", "sector": "Metals"},
    {"ticker": "COALINDIA.NS", "name": "Coal India", "sector": "Metals"},
    # --- INFRA / REALTY ---
    {"ticker": "LTTS.NS", "name": "L&T Technology Services", "sector": "Infrastructure"},
    {"ticker": "LT.NS", "name": "Larsen & Toubro", "sector": "Infrastructure"},
    {"ticker": "ADANIPORTS.NS", "name": "Adani Ports", "sector": "Infrastructure"},
    {"ticker": "DLF.NS", "name": "DLF", "sector": "Realty"},
    {"ticker": "GODREJPROP.NS", "name": "Godrej Properties", "sector": "Realty"},
    # --- FINANCIALS ---
    {"ticker": "BAJFINANCE.NS", "name": "Bajaj Finance", "sector": "Financials"},
    {"ticker": "BAJAJFINSV.NS", "name": "Bajaj Finserv", "sector": "Financials"},
    {"ticker": "HDFCLIFE.NS", "name": "HDFC Life Insurance", "sector": "Financials"},
    {"ticker": "SBILIFE.NS", "name": "SBI Life Insurance", "sector": "Financials"},
    {"ticker": "ICICIGI.NS", "name": "ICICI Lombard", "sector": "Financials"},
    # --- CHEMICALS ---
    {"ticker": "PIDILITIND.NS", "name": "Pidilite Industries", "sector": "Chemicals"},
    {"ticker": "AARTIIND.NS", "name": "Aarti Industries", "sector": "Chemicals"},
    {"ticker": "DEEPAKNTR.NS", "name": "Deepak Nitrite", "sector": "Chemicals"},
    # --- TELECOM ---
    {"ticker": "BHARTIARTL.NS", "name": "Bharti Airtel", "sector": "Telecom"},
    {"ticker": "IDEA.NS", "name": "Vodafone Idea", "sector": "Telecom"},
    # --- CONSUMER DURABLES ---
    {"ticker": "TITAN.NS", "name": "Titan Company", "sector": "Consumer Durables"},
    {"ticker": "HAVELLS.NS", "name": "Havells India", "sector": "Consumer Durables"},
    {"ticker": "VOLTAS.NS", "name": "Voltas", "sector": "Consumer Durables"},
]

NIFTY_SMALLCAP100_TICKER = "^CNXSC"  # Nifty SmallCap 100 index ticker on Yahoo Finance


def get_universe() -> list[dict]:
    """Return the full stock universe list."""
    return NIFTY500_UNIVERSE


def get_tickers() -> list[str]:
    """Return only the ticker symbols."""
    return [s["ticker"] for s in NIFTY500_UNIVERSE]


def get_sector_map() -> dict[str, str]:
    """Return {ticker: sector} mapping."""
    return {s["ticker"]: s["sector"] for s in NIFTY500_UNIVERSE}


def get_sectors() -> list[str]:
    """Return unique sector names."""
    return sorted({s["sector"] for s in NIFTY500_UNIVERSE})
