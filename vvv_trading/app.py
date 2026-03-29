"""
Module 6 — Streamlit Dashboard: VVV Momentum Swing Trading System

Layout:
- Top bar: Market Health traffic light (Nifty SmallCap 100 regime)
- Sidebar / Tab: Sector Valvo breadth bar chart
- Bird's Eye Grid: 4x5 mini-charts of top-20 screened stocks
- Trade Planner Widget: position size calculator
"""

from __future__ import annotations

import logging

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from vvv_trading.data.ingestion import download_ohlcv, get_index_data
from vvv_trading.data.universe import get_universe, get_sector_map, NIFTY_SMALLCAP100_TICKER
from vvv_trading.modules.position_sizing import calculate_position_size
from vvv_trading.modules.sector_breadth import (
    compute_sector_breadth,
    get_top_sectors,
    sector_stats_to_df,
)
from vvv_trading.modules.stage2_screener import check_stage2
from vvv_trading.modules.trade_management import check_market_regime
from vvv_trading.utils.helpers import sma, ema

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="VVV Momentum Swing Trading System",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

REGIME_COLORS = {"GREEN": "#00c853", "YELLOW": "#ffd600", "RED": "#d50000"}
REGIME_EMOJI = {"GREEN": "🟢", "YELLOW": "🟡", "RED": "🔴"}


# ─────────────────────────────────────────────────────────────────────────────
# Cached data fetchers
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_index():
    return get_index_data(NIFTY_SMALLCAP100_TICKER)


@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_price(ticker: str) -> pd.DataFrame:
    return download_ohlcv(ticker)


@st.cache_data(ttl=3600, show_spinner=False)
def _run_sector_breadth():
    universe = get_universe()
    sector_map = get_sector_map()
    tickers = [s["ticker"] for s in universe]
    price_data: dict[str, pd.DataFrame] = {}
    for t in tickers:
        price_data[t] = _fetch_price(t)
    stats = compute_sector_breadth(price_data, sector_map)
    return stats, sector_stats_to_df(stats), get_top_sectors(stats)


@st.cache_data(ttl=3600, show_spinner=False)
def _screen_stocks(top_sectors: frozenset) -> pd.DataFrame:
    universe = get_universe()
    sector_map = get_sector_map()
    rows = []
    for stock in universe:
        ticker = stock["ticker"]
        sector = stock["sector"]
        if sector not in top_sectors:
            continue
        df = _fetch_price(ticker)
        res = check_stage2(ticker, df)
        if res.passed:
            rows.append(
                {
                    "ticker": ticker,
                    "name": stock["name"],
                    "sector": sector,
                    "close": res.close,
                    "sma50": res.sma50,
                    "sma150": res.sma150,
                    "sma200": res.sma200,
                    "week52_low": res.week52_low,
                    "week52_high": res.week52_high,
                    "avg_vol_50d": res.avg_volume_50d,
                }
            )
    return pd.DataFrame(rows)


# ─────────────────────────────────────────────────────────────────────────────
# Helper: mini candlestick + SMA chart
# ─────────────────────────────────────────────────────────────────────────────
def _mini_chart(ticker: str, name: str) -> go.Figure:
    df = _fetch_price(ticker)
    fig = go.Figure()
    if df.empty or len(df) < 60:
        fig.add_annotation(text=f"{ticker}\nNo Data", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=10))
        fig.update_layout(height=180, margin=dict(l=4, r=4, t=24, b=4))
        return fig

    tail = df.tail(90)
    fig.add_trace(
        go.Candlestick(
            x=tail.index,
            open=tail["Open"],
            high=tail["High"],
            low=tail["Low"],
            close=tail["Close"],
            name="Price",
            increasing_line_color="#00c853",
            decreasing_line_color="#d50000",
            showlegend=False,
        )
    )
    sma_cfg = [
        (10, "#ff9800"),
        (20, "#2196f3"),
        (50, "#9c27b0"),
        (200, "#f44336"),
    ]
    for period, color in sma_cfg:
        if len(df) >= period:
            s = sma(df["Close"], period).tail(90)
            fig.add_trace(
                go.Scatter(
                    x=tail.index,
                    y=s,
                    mode="lines",
                    line=dict(color=color, width=1),
                    name=f"SMA{period}",
                    showlegend=False,
                )
            )

    fig.update_layout(
        title=dict(text=f"{ticker}", font=dict(size=11), x=0.01),
        height=180,
        margin=dict(l=4, r=4, t=24, b=4),
        xaxis=dict(showticklabels=False, rangeslider_visible=False),
        yaxis=dict(showticklabels=True, tickfont=dict(size=8)),
        plot_bgcolor="#1a1a2e",
        paper_bgcolor="#1a1a2e",
        font=dict(color="#e0e0e0"),
    )
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Main app
# ─────────────────────────────────────────────────────────────────────────────
def main():
    # ── Header ────────────────────────────────────────────────────────────────
    st.title("📈 VVV Momentum Swing Trading System")
    st.caption("Minervini Stage 2 | CANSLIM | Qullamaggie Risk Rules | Indian Market (NSE/BSE)")

    # ── Load data ──────────────────────────────────────────────────────────────
    with st.spinner("Fetching market data..."):
        sc100_df = _fetch_index()
        regime = check_market_regime(sc100_df)
        sector_stats, sector_df, top_sectors = _run_sector_breadth()

    # ── Market Health Bar (Top) ────────────────────────────────────────────────
    regime_color = REGIME_COLORS[regime.regime.value]
    regime_emoji = REGIME_EMOJI[regime.regime.value]
    st.markdown(
        f"""
        <div style="
            background-color:{regime_color}22;
            border-left: 6px solid {regime_color};
            border-radius: 4px;
            padding: 10px 16px;
            margin-bottom: 12px;
        ">
            <span style="font-size:1.3rem; font-weight:700;">
                {regime_emoji} Market Regime: {regime.regime.value}
            </span>
            &nbsp;&nbsp;
            <span style="font-size:0.9rem; opacity:0.85;">{regime.message}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Sidebar: Sector Valvo ──────────────────────────────────────────────────
    with st.sidebar:
        st.header("🏦 Sector Valvo Breadth")
        if not sector_df.empty:
            fig_sector = go.Figure(
                go.Bar(
                    x=sector_df["breadth_score"],
                    y=sector_df["sector"],
                    orientation="h",
                    marker=dict(
                        color=sector_df["breadth_score"],
                        colorscale="RdYlGn",
                        cmin=0,
                        cmax=100,
                    ),
                    text=sector_df["breadth_score"].round(1).astype(str),
                    textposition="outside",
                )
            )
            fig_sector.update_layout(
                height=420,
                margin=dict(l=4, r=4, t=8, b=4),
                xaxis=dict(title="Breadth Score (0-100)", range=[0, 110]),
                yaxis=dict(autorange="reversed"),
                plot_bgcolor="#1a1a2e",
                paper_bgcolor="#1a1a2e",
                font=dict(color="#e0e0e0", size=11),
            )
            st.plotly_chart(fig_sector, use_container_width=True)

            st.markdown("**Top 5 Sectors (Eligible)**")
            for i, row in sector_df.head(5).iterrows():
                st.markdown(
                    f"**{row['rank']}. {row['sector']}** — Score: {row['breadth_score']:.1f} | "
                    f"Above50SMA: {row['above_sma50_pct']:.0f}%"
                )
        else:
            st.warning("No sector data available.")

    # ── Main tabs ──────────────────────────────────────────────────────────────
    tab_grid, tab_planner, tab_sector_detail = st.tabs(
        ["🔭 Bird's Eye Grid", "💰 Trade Planner", "📊 Sector Detail"]
    )

    # ── Tab 1: Bird's Eye Grid ─────────────────────────────────────────────────
    with tab_grid:
        st.subheader("Top 20 Stage 2 Stocks — Mini Chart Grid")
        st.caption("SMA colours: 🟠 SMA10 | 🔵 SMA20 | 🟣 SMA50 | 🔴 SMA200")

        with st.spinner("Running Stage 2 screener..."):
            screened = _screen_stocks(frozenset(top_sectors))

        if screened.empty:
            st.info(
                "No stocks currently pass all Stage 2 filters. "
                "Market conditions may require patience."
            )
        else:
            top20 = screened.head(20)
            cols_per_row = 4
            rows_iter = [
                top20.iloc[i : i + cols_per_row]
                for i in range(0, len(top20), cols_per_row)
            ]
            for chunk in rows_iter:
                cols = st.columns(cols_per_row)
                for col, (_, stock_row) in zip(cols, chunk.iterrows()):
                    with col:
                        fig = _mini_chart(stock_row["ticker"], stock_row["name"])
                        st.plotly_chart(fig, use_container_width=True, key=stock_row["ticker"])
                        st.caption(
                            f"**{stock_row['name']}**  |  ₹{stock_row['close']:.2f}  |  "
                            f"{stock_row['sector']}"
                        )

    # ── Tab 2: Trade Planner ───────────────────────────────────────────────────
    with tab_planner:
        st.subheader("💰 Trade Planner — Qullamaggie Position Sizing")
        st.markdown(
            "Enter your trade parameters below. The calculator uses **1% max risk** "
            "and **20% max position size** per Qullamaggie rules."
        )

        c1, c2 = st.columns(2)
        with c1:
            portfolio_equity = st.number_input(
                "Total Portfolio Equity (₹)",
                min_value=10_000.0,
                value=1_000_000.0,
                step=10_000.0,
                format="%.0f",
            )
            ticker_input = st.text_input("Ticker Symbol (e.g. RELIANCE.NS)", value="RELIANCE.NS")
        with c2:
            entry_price = st.number_input("Entry Price (₹)", min_value=1.0, value=2500.0, step=0.5)
            stop_loss = st.number_input(
                "Stop Loss Price (₹) — Low of breakout candle",
                min_value=1.0,
                value=2400.0,
                step=0.5,
            )

        if st.button("📐 Calculate Position Size", type="primary"):
            sizing = calculate_position_size(
                ticker=ticker_input,
                portfolio_equity=portfolio_equity,
                entry_price=entry_price,
                stop_loss_price=stop_loss,
            )
            if not sizing.valid:
                st.error(f"❌ Error: {sizing.error}")
            else:
                # Apply regime override
                if regime.regime.value == "RED":
                    st.warning(
                        "⚠️ RED Market Regime: New buys are halted. "
                        "Showing calculations for reference only."
                    )

                c3, c4, c5, c6 = st.columns(4)
                c3.metric("Total Shares", f"{int(sizing.total_shares):,}")
                c4.metric("Position Value", f"₹{sizing.position_value:,.0f}")
                c5.metric("Risk %", f"{sizing.actual_risk_pct:.2f}%")
                c6.metric("Position %", f"{sizing.actual_position_pct:.1f}%")

                st.divider()

                d1, d2 = st.columns(2)
                with d1:
                    st.markdown("### 🥚 Tranche 1 — Initial Breakout (30%)")
                    st.metric("Shares", f"{int(sizing.tranche1_shares):,}")
                    st.metric("Value", f"₹{sizing.tranche1_value:,.0f}")
                with d2:
                    st.markdown("### 🚀 Tranche 2 — Confirmation (70%)")
                    st.metric("Shares", f"{int(sizing.tranche2_shares):,}")
                    st.metric("Value", f"₹{sizing.tranche2_value:,.0f}")

                if sizing.capped:
                    st.info(
                        "ℹ️ Position was **capped** at 20% of portfolio. "
                        "Actual risk will be lower than 1%."
                    )

                with st.expander("Full calculation details"):
                    st.json(sizing.to_dict())

    # ── Tab 3: Sector Detail ───────────────────────────────────────────────────
    with tab_sector_detail:
        st.subheader("📊 Sector Breadth Detail")
        if not sector_df.empty:
            display_df = sector_df.copy()
            display_df.columns = [
                "Sector", "Stocks", "Above SMA20 %", "Above SMA50 %",
                "Above SMA200 %", "Breadth Score", "Rank",
            ]
            st.dataframe(display_df, use_container_width=True, hide_index=True)

            fig_heat = go.Figure(
                go.Bar(
                    x=sector_df["sector"],
                    y=sector_df["above_sma50_pct"],
                    name="% Above SMA50",
                    marker_color="#2196f3",
                )
            )
            fig_heat.add_trace(
                go.Bar(
                    x=sector_df["sector"],
                    y=sector_df["above_sma20_pct"],
                    name="% Above SMA20",
                    marker_color="#00c853",
                )
            )
            fig_heat.add_trace(
                go.Bar(
                    x=sector_df["sector"],
                    y=sector_df["above_sma200_pct"],
                    name="% Above SMA200",
                    marker_color="#ff9800",
                )
            )
            fig_heat.update_layout(
                barmode="group",
                title="Sector Breadth — % of Stocks Above Key SMAs",
                xaxis_title="Sector",
                yaxis_title="% of Stocks",
                height=420,
                plot_bgcolor="#1a1a2e",
                paper_bgcolor="#1a1a2e",
                font=dict(color="#e0e0e0"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
            )
            st.plotly_chart(fig_heat, use_container_width=True)


if __name__ == "__main__":
    main()
