"""
AI Trading System - Homepage
"""
import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from trading_ai.utils.config import (
    SYMBOLS, INITIAL_CAPITAL, COMMISSION_RATE, 
    DATA_SOURCE, get_config, validate_config
)
from trading_ai.utils.logger import get_logger

logger = get_logger(__name__)

# Page configuration
st.set_page_config(
    page_title="AI Trading System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply white theme
from trading_ai.ui.theme import apply_theme
apply_theme()

# Custom CSS
st.markdown("""
    <style>
    .big-font {
        font-size:50px !important;
        font-weight: bold;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    </style>
    """, unsafe_allow_html=True)

# Main title
st.markdown('<p class="big-font">🤖 AI Trading System</p>', unsafe_allow_html=True)
st.markdown("### Advanced Algorithmic Trading Platform with Machine Learning")

st.markdown("---")

# System status
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(label="📊 System Status", value="ONLINE", delta="Running")

with col2:
    st.metric(label="💰 Initial Capital", value=f"${INITIAL_CAPITAL:,.0f}")

with col3:
    st.metric(label="📈 Tracked Symbols", value=len(SYMBOLS))

with col4:
    st.metric(label="🔌 Data Source", value=DATA_SOURCE.upper())

st.markdown("---")

# Overview sections
st.markdown("## 🎯 Features")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
    ### 📥 Data Management
    - **Multi-source data ingestion** (Yahoo Finance, Alpaca, Binance)
    - **Automated data cleaning** and validation
    - **Historical data explorer** with interactive charts
    - **Efficient Parquet storage** for fast access
    
    ### 🔬 Feature Engineering
    - **50+ technical indicators** (RSI, MACD, Bollinger Bands, etc.)
    - **Custom feature creation** pipeline
    - **Multi-timeframe analysis** (fast, medium, slow)
    - **Feature correlation** and importance analysis
    
    ### 🔍 Backtesting
    - **Vectorized backtesting engine** (lightning fast!)
    - **Multiple strategy types** (rule-based, ML-based)
    - **Comprehensive metrics** (Sharpe, Sortino, Max Drawdown)
    - **Transaction costs & slippage** simulation
    """)

with col2:
    st.markdown("""
    ### 🤖 Machine Learning
    - **Classification & regression** models
    - **LightGBM, XGBoost** support
    - **Automated hyperparameter tuning** (Optuna)
    - **SHAP interpretability** for model insights
    
    ### 🔴 Live Trading
    - **Real-time data streaming**
    - **Live signal generation** from ML models
    - **Paper trading simulation** (safe testing)
    - **Portfolio management** & tracking
    - **Risk management** (stop-loss, position sizing)
    
    ### 📊 Interactive Dashboard
    - **Real-time charts** and visualizations
    - **Strategy performance** monitoring
    - **Portfolio analytics** & reports
    - **Signal history** and trade log
    """)

st.markdown("---")

# Navigation guide
st.markdown("## 🧭 Navigation Guide")

pages_info = {
    "📊 Data Explorer": "Download and explore historical market data",
    "🔬 Feature Viewer": "Generate and analyze technical indicators",
    "🔍 Backtest": "Test trading strategies on historical data",
    "🤖 ML Training": "Train machine learning models for predictions",
    "🎯 ML Strategy Backtest": "Backtest ML-based trading strategies",
    "🔴 Live Trading": "Monitor live signals and paper trading"
}

for page, description in pages_info.items():
    st.markdown(f"**{page}** - {description}")

st.markdown("---")

# Configuration panel
with st.expander("⚙️ System Configuration", expanded=False):
    config = get_config()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Trading Parameters**")
        st.write(f"- Initial Capital: ${config['initial_capital']:,.2f}")
        st.write(f"- Commission Rate: {config['commission_rate']*100:.2f}%")
        st.write(f"- Slippage Rate: {config['slippage_rate']*100:.3f}%")
        st.write(f"- Data Source: {config['data_source']}")
    
    with col2:
        st.markdown("**Tracked Symbols**")
        st.write(", ".join(SYMBOLS[:10]))
        if len(SYMBOLS) > 10:
            st.write(f"... and {len(SYMBOLS) - 10} more")

# Validate configuration
valid, issues = validate_config()
if valid:
    st.success("✅ Configuration is valid and ready")
else:
    st.error("⚠️ Configuration issues detected:")
    for issue in issues:
        st.write(f"- {issue}")

st.markdown("---")

# Quick start guide
with st.expander("🚀 Quick Start Guide", expanded=False):
    st.markdown("""
    ### Getting Started in 5 Steps:
    
    1. **📊 Data Explorer**
       - Select a symbol (e.g., AAPL)
       - Choose date range
       - Click "Fetch Data" to download historical data
    
    2. **🔬 Feature Viewer**
       - Generate technical indicators
       - Explore feature correlations
       - Download feature matrix
    
    3. **🔍 Backtest**
       - Choose a strategy (e.g., SMA Crossover)
       - Set parameters
       - Run backtest and analyze results
    
    4. **🤖 ML Training**
       - Select features for model
       - Train ML model
       - Evaluate performance metrics
    
    5. **🔴 Live Trading**
       - Enable paper trading mode
       - Monitor live signals
       - Track portfolio performance
    
    ### 📖 Tips:
    - Start with **paper trading** before risking real money
    - **Backtest thoroughly** on different time periods
    - Use **risk management** (stop-loss, position sizing)
    - Monitor **model performance** regularly
    - Keep an eye on **transaction costs**
    """)

# Footer
st.markdown("---")
st.markdown("""
    <div style='text-align: center; color: gray;'>
        <p>🤖 AI Trading System v0.1.0 | Built with Streamlit & Python</p>
        <p>⚠️ For educational purposes only. Trading involves risk.</p>
    </div>
    """, unsafe_allow_html=True)

# Log page view
logger.info("Homepage loaded")
