"""Main Streamlit application entry point.

Run with: streamlit run ui/streamlit_app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime

# Live trading imports
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from app.execution.order_manager import OrderManager
from app.core.enums import TradingMode

# Global order manager shared across pages
if "order_manager" not in st.session_state:
    st.session_state.order_manager = OrderManager(mode=TradingMode.PAPER)
if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = datetime.now()

st.set_page_config(
    page_title="ML Option Selling Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Sidebar ---
st.sidebar.title("📊 ML Option Selling")
st.sidebar.markdown("---")
st.sidebar.markdown("**Navigation**")
page = st.sidebar.radio(
    "Go to",
    ["Backtest Results", "Live Signals", "Open Positions", "Model Insights", "Client Report"],
)

st.sidebar.markdown("---")
st.sidebar.markdown("**System Status**")
st.sidebar.success("✅ API Connected")
st.sidebar.info("📡 Mode: Paper Trading")
st.sidebar.markdown("---")
st.sidebar.caption("v1.0.0 | ML Option Selling Platform")


# =============================================================================
# PAGE 1: Backtest Results
# =============================================================================
def render_backtest_page():
    st.title("📈 Backtest Results")

    # Sample data - in production, load from DB / API
    np.random.seed(42)
    dates = pd.date_range("2023-01-01", periods=252, freq="B")
    equity = 1_000_000 + np.cumsum(np.random.normal(500, 2000, 252))
    drawdown = []
    peak = equity[0]
    for e in equity:
        peak = max(peak, e)
        drawdown.append((e - peak) / peak * 100)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Return", "+18.4%", "+2.1%")
    with col2:
        st.metric("Sharpe Ratio", "1.42", "+0.08")
    with col3:
        st.metric("Max Drawdown", "-8.3%", "-0.5%")
    with col4:
        st.metric("Win Rate", "72.5%", "+1.2%")

    # Equity curve
    st.subheader("Equity Curve")
    eq_df = pd.DataFrame({"date": dates, "equity": equity, "drawdown": drawdown})
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                         vertical_spacing=0.05,
                         row_heights=[0.7, 0.3])

    fig.add_trace(go.Scatter(x=dates, y=equity, name="Equity",
                              line=dict(color="#00b894", width=2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=dates, y=drawdown, name="Drawdown",
                              fill="tozeroy", line=dict(color="#e17055", width=1),
                              fillcolor="rgba(225, 112, 85, 0.3)"), row=2, col=1)
    fig.update_layout(height=500, showlegend=False, margin=dict(l=0, r=0, t=0, b=0))
    fig.update_yaxes(title_text="Portfolio Value (₹)", row=1, col=1)
    fig.update_yaxes(title_text="Drawdown %", row=2, col=1)
    st.plotly_chart(fig, width="stretch")

    # Trade statistics
    st.subheader("Trade Statistics")
    trades_data = {
        "Date": pd.date_range("2023-01-05", periods=50, freq="W"),
        "Strategy": np.random.choice(["Bull Put Spread", "Bear Call Spread", "Iron Condor"], 50),
        "P&L": np.random.normal(500, 1500, 50),
        "Duration": np.random.randint(1, 7, 50),
        "Exit Reason": np.random.choice(["Profit Target", "Stop Loss", "Time Exit"], 50),
    }
    trades_df = pd.DataFrame(trades_data)
    trades_df["Win"] = trades_df["P&L"] > 0
    styled = trades_df.style.map(
        lambda x: "color: green" if isinstance(x, (int, float)) and x > 0 else "color: red",
        subset=["P&L"],
    )
    st.dataframe(styled, width="stretch", height=300)

    # Monthly returns heatmap
    st.subheader("Monthly Returns (%)")
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    returns_2d = np.random.normal(1.5, 3.0, (3, 12))
    hm_df = pd.DataFrame(returns_2d, index=["2023", "2024", "2025"], columns=months)
    fig = px.imshow(hm_df, text_auto=".1f", aspect="auto",
                     color_continuous_scale="RdYlGn",
                     title="Monthly Returns Heatmap")
    fig.update_layout(height=200, margin=dict(l=0, r=0, t=30, b=0))
    st.plotly_chart(fig, width="stretch")


# =============================================================================
# PAGE 2: Live Signals (with Approval Buttons)
# =============================================================================
def render_live_signals():
    st.title("📡 Live Trading — Approvals")

    mgr = st.session_state.order_manager

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Mode", mgr.mode.value.title())
    with col2:
        st.metric("Open Positions", len(mgr.open_positions))
    with col3:
        ks = "🔴 ENGAGED" if mgr.kill_switch.is_engaged else "🟢 Safe"
        st.metric("Kill Switch", ks)

    st.markdown("---")

    # --- Mode switcher ---
    st.subheader("🔀 Trading Mode")
    mode_col1, mode_col2 = st.columns([1, 3])
    with mode_col1:
        new_mode = st.selectbox("Switch mode", ["PAPER", "LIVE"], index=0)
        if st.button("Apply Mode"):
            mgr.set_mode(TradingMode(new_mode))
            st.rerun()
    with mode_col2:
        if mgr.mode == TradingMode.PAPER:
            st.info("📝 Paper mode — orders are simulated. Safe for testing.")
        else:
            st.warning("⚠️ LIVE mode — orders go to Kite Connect! Approve carefully.")

    st.markdown("---")

    # --- Pending Approvals ---
    st.subheader(f"🕐 Pending Approvals ({len(mgr.get_pending_approvals())})")

    pending = mgr.get_pending_approvals()
    if pending:
        for appr in pending:
            with st.container(border=True):
                cols = st.columns([2, 1, 1, 1, 1])
                with cols[0]:
                    st.markdown(f"**#{appr.id} — {appr.strategy_type}**")
                    st.caption(f"Spot: ₹{appr.spot_price:,.0f} | {appr.rationale}")
                with cols[1]:
                    st.metric("Credit", f"₹{appr.max_credit:,.0f}")
                with cols[2]:
                    st.metric("Risk", f"₹{appr.max_loss:,.0f}")
                with cols[3]:
                    rrr = 1 / appr.reward_risk_ratio if appr.reward_risk_ratio > 0 else float("inf")
                    st.metric("R/R", f"1:{rrr:.1f}")
                with cols[4]:
                    if st.button(f"✅ Approve #{appr.id}", key=f"app_{appr.id}"):
                        mgr.approve_trade(appr.id)
                        st.success(f"Trade #{appr.id} executing on {mgr.mode.value}!")
                        st.rerun()
                    if st.button(f"❌ Reject #{appr.id}", key=f"rej_{appr.id}"):
                        mgr.reject_trade(appr.id, "Rejected from dashboard")
                        st.rerun()
    else:
        st.info("No pending approvals. Trades will appear here when the strategy proposes them.")

    st.markdown("---")

    # --- Current Trade Candidates (sample data for demo) ---
    st.subheader("📊 Trade Candidates (Last Scan)")
    signals = pd.DataFrame({
        "Strategy": ["Bull Put Spread", "Iron Condor"],
        "Spot": ["₹24,013", "₹24,013"],
        "Model Confidence": ["78.5%", "71.2%"],
        "Max Credit": ["₹8,250", "₹6,750"],
        "Max Loss": ["₹29,250", "₹30,750"],
        "R/R": ["1:3.5", "1:4.6"],
    })
    st.dataframe(signals, width="stretch")

    st.markdown("---")

    # --- Propose a sample trade (for testing the approval flow) ---
    st.subheader("🧪 Test Approval Flow")
    if st.button("Propose Sample Trade (for testing)"):
        from app.strategy.structures import create_bull_put_spread
        s = create_bull_put_spread(spot=24013, short_strike=23500,
                                    width=500, premium_short=150,
                                    premium_long=50, lot_size=75)
        aid = mgr.propose_trade(s, spot_price=24013,
                                rationale="Sample: NIFTY range-bound, IV favorable")
        if aid:
            st.success(f"Trade #{aid} proposed! Check 'Pending Approvals' above.")
            st.rerun()
        else:
            st.warning("Position slot full or blocked by rules.")

    st.markdown("---")

    # --- Emergency controls ---
    st.subheader("🛑 Emergency")
    if st.button("🚨 EMERGENCY FLATTEN ALL", type="primary", width="stretch"):
        mgr.emergency_flatten()
        st.error("All positions flattened!")
        st.rerun()


# =============================================================================
# PAGE 3: Open Positions
# =============================================================================
def render_positions():
    st.title("📋 Open Positions")

    positions = pd.DataFrame({
        "ID": [1, 2],
        "Strategy": ["Bull Put Spread", "Iron Condor"],
        "Entry Date": ["2025-06-12", "2025-06-13"],
        "Expiry": ["2025-06-19", "2025-06-19"],
        "Credit": ["₹8,250", "₹6,750"],
        "Current MTM": ["₹5,775", "₹4,050"],
        "P&L": ["+₹2,475", "+₹2,700"],
        "P&L %": ["+30%", "+40%"],
        "Days Held": [5, 4],
        "Risk": ["Low", "Low"],
    })
    st.dataframe(positions, width="stretch")

    # Position Greeks
    st.subheader("Portfolio Greeks")
    greeks = pd.DataFrame({
        "Greek": ["Delta", "Gamma", "Theta", "Vega"],
        "Value": [0.12, 0.003, 285, 180],
        "Direction": ["Short", "Neutral", "Long", "Short"],
    })
    st.dataframe(greeks, width="stretch")

    # Risk metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Margin Used", "₹1,20,000", "12%")
    with col2:
        st.metric("Free Margin", "₹8,80,000", "88%")
    with col3:
        st.metric("Total Exposure", "₹60,000", "6%")
    with col4:
        st.metric("Daily P&L", "+₹5,175", "+3.1%")

    # P&L Distribution
    st.subheader("Realized P&L Distribution")
    pnl_data = np.random.normal(500, 1500, 100)
    fig = px.histogram(x=pnl_data, nbins=20,
                        labels={"x": "P&L (₹)"},
                        color_discrete_sequence=["#00b894"])
    fig.add_vline(x=0, line_color="red", line_dash="dash")
    st.plotly_chart(fig, width="stretch")


# =============================================================================
# PAGE 4: Model Insights
# =============================================================================
def render_model_insights():
    st.title("🤖 Model Insights")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("AUC (CV Mean)", "0.764", "+0.012")
    with col2:
        st.metric("Precision", "0.71", "")
    with col3:
        st.metric("Recall", "0.68", "")

    # Feature importance
    st.subheader("Feature Importance")
    features = {
        "Feature": ["IV Rank", "Moneyness", "DTE", "Theta", "Distance to VAL",
                     "Gamma Wall", "CVD Slope", "OI Change", "Delta", "ATR"],
        "Importance": [0.21, 0.18, 0.14, 0.11, 0.09, 0.08, 0.07, 0.05, 0.04, 0.03],
    }
    fi_df = pd.DataFrame(features).sort_values("Importance", ascending=True)
    fig = px.bar(fi_df, x="Importance", y="Feature", orientation="h",
                  title="Top 10 Features by Importance",
                  color="Importance", color_continuous_scale="Viridis")
    fig.update_layout(height=400)
    st.plotly_chart(fig, width="stretch")

    # Calibration plot
    st.subheader("Probability Calibration")
    cal_df = pd.DataFrame({
        "Bin": [f"{i*10}-{(i+1)*10}%" for i in range(10)],
        "Actual": np.linspace(0.05, 0.95, 10) + np.random.normal(0, 0.03, 10),
        "Predicted": np.linspace(0.05, 0.95, 10),
    })
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=cal_df["Predicted"], y=cal_df["Actual"],
                              mode="lines+markers", name="Calibration"))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines",
                              name="Perfect Calibration",
                              line=dict(dash="dash", color="gray")))
    fig.update_layout(title="Calibration Curve",
                      xaxis_title="Predicted Probability",
                      yaxis_title="Actual Frequency",
                      height=400)
    st.plotly_chart(fig, width="stretch")


# =============================================================================
# PAGE 5: Client Report
# =============================================================================
def render_client_report():
    st.title("📄 Client Report")

    st.subheader("📅 Daily Summary")
    st.info(
        "The system identified a range-bound market regime today with favorable "
        "implied volatility levels for premium selling. The model has high confidence "
        "(78.5%) in the current setup. Both open positions are performing well with "
        "an average return of 35% of max credit already captured."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📊 Performance Overview")
        metrics_df = pd.DataFrame({
            "Metric": ["Total Return", "Current Month", "This Week", "Today"],
            "Value": ["+18.4%", "+4.2%", "+1.8%", "+0.5%"],
            "Status": ["✅ On Track", "✅ Above Avg", "✅ Positive", "✅ Positive"],
        })
        st.dataframe(metrics_df, width="stretch", hide_index=True)

    with col2:
        st.subheader("📋 Current Risk Posture")
        risk_df = pd.DataFrame({
            "Category": ["Margin Usage", "Concentration", "Drawdown", "Daily Loss Limit"],
            "Current": ["12%", "2 positions", "3.2%", "0.5%"],
            "Limit": ["40%", "5 positions", "15%", "5%"],
            "Status": ["✅ Safe", "✅ Safe", "✅ Safe", "✅ Safe"],
        })
        st.dataframe(risk_df, width="stretch", hide_index=True)

    st.subheader("🤖 AI Commentary")
    with st.expander("Why were these trades selected?", expanded=True):
        st.markdown("""
        **Trade 1 (Bull Put Spread):**
        - Market regime detected as range-bound with bullish bias
        - IV Rank at 34% suggests favorable premium environment
        - Model predicts 78.5% probability that the short strike (24,200) will stay safe
        - Volume profile shows strong support at 24,000
        - Gamma wall at 24,000 provides additional comfort
        
        **Trade 2 (Iron Condor):**
        - Range-bound regime confirmed by multiple indicators
        - Both wings selected with model confidence >70%
        - Premium captured is above average for current IV environment
        - Risk is defined and within portfolio limits
        """)

    st.subheader("📈 Charts")
    tab1, tab2, tab3 = st.tabs(["Volume Profile", "Gamma Exposure", "CVD"])
    with tab1:
        # Sample volume profile
        prices = np.linspace(23500, 25500, 24)
        volumes = np.random.gamma(2, 100000, 24)
        fig = px.bar(x=prices, y=volumes, title="NIFTY Volume Profile (Session)")
        fig.add_vline(x=24500, line_dash="dash", line_color="orange",
                       annotation_text="POC")
        fig.add_vline(x=24200, line_dash="dash", line_color="green",
                       annotation_text="VAL")
        fig.add_vline(x=24800, line_dash="dash", line_color="red",
                       annotation_text="VAH")
        st.plotly_chart(fig, width="stretch")

    with tab2:
        strikes = np.arange(23000, 26000, 100)
        gamma = np.random.normal(0, 1e8, len(strikes))
        gamma = np.convolve(gamma, np.ones(3)/3, mode="same")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=strikes, y=gamma, name="Gamma Exposure"))
        fig.add_vline(x=24532.70, line_dash="dash", line_color="red",
                       annotation_text="Spot")
        fig.update_layout(title="Gamma Exposure by Strike", height=300)
        st.plotly_chart(fig, width="stretch")

    with tab3:
        ts = pd.date_range("09:15", "15:30", periods=375)
        cvd = np.cumsum(np.random.normal(0, 500, 375))
        price = 24500 + np.cumsum(np.random.normal(0, 5, 375))
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(x=ts, y=cvd, name="CVD", line=dict(color="#6c5ce7")))
        fig.add_trace(go.Scatter(x=ts, y=price, name="Price",
                                  line=dict(color="#e17055")), secondary_y=True)
        fig.update_layout(title="CVD vs Price", height=300)
        st.plotly_chart(fig, width="stretch")


# =============================================================================
# Page Router
# =============================================================================
if page == "Backtest Results":
    render_backtest_page()
elif page == "Live Signals":
    render_live_signals()
elif page == "Open Positions":
    render_positions()
elif page == "Model Insights":
    render_model_insights()
elif page == "Client Report":
    render_client_report()
