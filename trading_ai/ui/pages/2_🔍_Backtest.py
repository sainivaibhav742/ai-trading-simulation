"""
Backtest Page - Test trading strategies on historical data
"""
import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from trading_ai.core.ingestion import load_data
from trading_ai.core.backtester import Backtester
from trading_ai.core.strategy import AVAILABLE_STRATEGIES, get_strategy
from trading_ai.utils.config import SYMBOLS
from trading_ai.utils.plotting import (
    plot_equity_curve, plot_drawdown, plot_price_with_signals,
    plot_returns_distribution, plot_monthly_returns, plot_trade_analysis
)
from trading_ai.utils.logger import get_logger

logger = get_logger(__name__)

st.set_page_config(page_title="Backtest", page_icon="🔍", layout="wide")

# Apply white theme
sys.path.append(str(Path(__file__).parent.parent))
from theme import apply_theme
apply_theme()

st.title("🔍 Strategy Backtesting")
st.markdown("### Test trading strategies on historical data")
st.markdown("---")

# Sidebar configuration
st.sidebar.header("⚙️ Backtest Configuration")

# Symbol selection
symbol = st.sidebar.selectbox("Select Symbol", options=SYMBOLS, index=0)

# Strategy selection
strategy_name = st.sidebar.selectbox(
    "Select Strategy",
    options=list(AVAILABLE_STRATEGIES.keys()),
    index=0
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Strategy Parameters")

# Dynamic parameters based on strategy
params = {}

if strategy_name == "SMA Crossover":
    params['fast_period'] = st.sidebar.slider("Fast Period", 5, 50, 20)
    params['slow_period'] = st.sidebar.slider("Slow Period", 20, 200, 50)

elif strategy_name == "RSI Mean Reversion":
    params['period'] = st.sidebar.slider("RSI Period", 7, 21, 14)
    params['oversold'] = st.sidebar.slider("Oversold Level", 20, 40, 30)
    params['overbought'] = st.sidebar.slider("Overbought Level", 60, 80, 70)

elif strategy_name == "Bollinger Band Bounce":
    params['period'] = st.sidebar.slider("BB Period", 10, 50, 20)
    params['std_dev'] = st.sidebar.slider("Std Dev", 1.0, 3.0, 2.0, 0.5)

elif strategy_name == "MACD Momentum":
    params['fast'] = st.sidebar.slider("Fast EMA", 5, 20, 12)
    params['slow'] = st.sidebar.slider("Slow EMA", 15, 35, 26)
    params['signal'] = st.sidebar.slider("Signal", 5, 15, 9)

elif strategy_name == "Combined SMA+RSI":
    params['sma_fast'] = st.sidebar.slider("SMA Fast", 5, 50, 20)
    params['sma_slow'] = st.sidebar.slider("SMA Slow", 20, 200, 50)
    params['rsi_period'] = st.sidebar.slider("RSI Period", 7, 21, 14)
    params['rsi_oversold'] = st.sidebar.slider("RSI Oversold", 20, 40, 30)
    params['rsi_overbought'] = st.sidebar.slider("RSI Overbought", 60, 80, 70)

st.sidebar.markdown("---")
st.sidebar.markdown("### Backtest Settings")

initial_capital = st.sidebar.number_input(
    "Initial Capital ($)",
    min_value=1000,
    max_value=10000000,
    value=100000,
    step=10000
)

commission = st.sidebar.number_input(
    "Commission (%)",
    min_value=0.0,
    max_value=1.0,
    value=0.1,
    step=0.01,
    format="%.2f"
) / 100

slippage = st.sidebar.number_input(
    "Slippage (%)",
    min_value=0.0,
    max_value=1.0,
    value=0.05,
    step=0.01,
    format="%.2f"
) / 100

st.sidebar.markdown("---")

# Run backtest button
run_button = st.sidebar.button("🚀 Run Backtest", use_container_width=True)

# Main content
if run_button:
    with st.spinner(f"Running backtest for {symbol} with {strategy_name}..."):
        try:
            # Load data
            df = load_data(symbol, data_type='raw')
            
            if df is None or df.empty:
                st.error(f"❌ No data found for {symbol}. Please fetch data first in Data Explorer.")
            else:
                # Initialize strategy
                strategy = get_strategy(strategy_name, **params)
                
                # Initialize backtester
                backtester = Backtester(
                    data=df,
                    initial_capital=initial_capital,
                    commission=commission,
                    slippage=slippage
                )
                
                # Run backtest
                results = backtester.run_backtest(strategy)
                
                # Store in session state
                st.session_state['backtest_results'] = results
                st.session_state['backtest_symbol'] = symbol
                st.session_state['backtest_strategy'] = strategy_name
                
                st.success(f"✅ Backtest completed successfully!")
                
        except Exception as e:
            st.error(f"❌ Error running backtest: {str(e)}")
            logger.error(f"Backtest error: {e}", exc_info=True)

# Display results
if 'backtest_results' in st.session_state:
    results = st.session_state['backtest_results']
    symbol = st.session_state.get('backtest_symbol', 'Unknown')
    strategy_name = st.session_state.get('backtest_strategy', 'Unknown')
    
    st.markdown("## 📊 Backtest Results")
    st.markdown(f"**Symbol**: {symbol} | **Strategy**: {strategy_name}")
    st.markdown("---")
    
    # Performance metrics
    st.markdown("### 📈 Performance Metrics")
    
    metrics = results['metrics']
    
    # Key metrics in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Return", f"{metrics['Total Return (%)']:.2f}%")
        st.metric("CAGR", f"{metrics['CAGR (%)']:.2f}%")
    
    with col2:
        st.metric("Sharpe Ratio", f"{metrics['Sharpe Ratio']:.2f}")
        st.metric("Sortino Ratio", f"{metrics['Sortino Ratio']:.2f}")
    
    with col3:
        st.metric("Max Drawdown", f"{metrics['Max Drawdown (%)']:.2f}%")
        st.metric("Win Rate", f"{metrics['Win Rate (%)']:.2f}%")
    
    with col4:
        st.metric("Profit Factor", f"{metrics['Profit Factor']:.2f}")
        st.metric("# Trades", f"{int(metrics['Number of Trades'])}")
    
    # Detailed metrics table
    with st.expander("📋 Detailed Metrics", expanded=False):
        metrics_df = pd.DataFrame({
            'Metric': metrics.keys(),
            'Value': [f"{v:.2f}" if isinstance(v, float) else str(v) for v in metrics.values()]
        })
        st.dataframe(metrics_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # Tabs for different visualizations
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📈 Equity Curve",
        "📉 Drawdown",
        "🎯 Signals",
        "📊 Trade Analysis",
        "📋 Trade Log"
    ])
    
    with tab1:
        st.markdown("### Equity Curve")
        
        # Calculate buy & hold benchmark
        initial_price = results['results']['close'].iloc[0]
        final_price = results['results']['close'].iloc[-1]
        benchmark = initial_capital * (results['results']['close'] / initial_price)
        
        # Plot equity curve
        fig_equity = plot_equity_curve(
            results['equity_curve'],
            benchmark=benchmark,
            title=f"{symbol} - {strategy_name} Performance"
        )
        st.plotly_chart(fig_equity, use_container_width=True)
        
        # Performance comparison
        col1, col2 = st.columns(2)
        with col1:
            st.metric(
                "Strategy Return",
                f"{metrics['Total Return (%)']:.2f}%",
                f"{metrics['Total Return (%)']:.2f}%"
            )
        with col2:
            bh_return = (final_price - initial_price) / initial_price * 100
            st.metric(
                "Buy & Hold Return",
                f"{bh_return:.2f}%",
                f"{metrics['Total Return (%)'] - bh_return:.2f}% vs Strategy"
            )
    
    with tab2:
        st.markdown("### Drawdown Analysis")
        fig_dd = plot_drawdown(results['equity_curve'])
        st.plotly_chart(fig_dd, use_container_width=True)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Max Drawdown", f"{metrics['Max Drawdown (%)']:.2f}%")
        with col2:
            st.metric("Max DD Duration", f"{int(metrics['Max DD Duration (days)'])} days")
    
    with tab3:
        st.markdown("### Price with Buy/Sell Signals")
        fig_signals = plot_price_with_signals(
            results['results'],
            results['results']['signal'],
            title=f"{symbol} - Trading Signals"
        )
        st.plotly_chart(fig_signals, use_container_width=True)
    
    with tab4:
        st.markdown("### Trade Analysis")
        
        if len(results['trades']) > 0:
            # Trade distribution
            fig_trades = plot_trade_analysis(results['trades'])
            st.plotly_chart(fig_trades, use_container_width=True)
            
            # Trade statistics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Avg Win", f"${metrics['Avg Win ($)']:.2f}")
                st.metric("Best Trade", f"${metrics['Best Trade ($)']:.2f}")
            with col2:
                st.metric("Avg Loss", f"${metrics['Avg Loss ($)']:.2f}")
                st.metric("Worst Trade", f"${metrics['Worst Trade ($)']:.2f}")
            with col3:
                st.metric("Avg Duration", f"{metrics['Avg Duration (days)']:.1f} days")
                st.metric("Total Trades", f"{int(metrics['Number of Trades'])}")
        else:
            st.info("No trades executed in this backtest")
    
    with tab5:
        st.markdown("### Trade Log")
        
        if len(results['trades']) > 0:
            trades_display = results['trades'].copy()
            trades_display['entry_date'] = pd.to_datetime(trades_display['entry_date'])
            trades_display['exit_date'] = pd.to_datetime(trades_display['exit_date'])
            
            st.dataframe(
                trades_display.style.format({
                    'entry_price': '${:.2f}',
                    'exit_price': '${:.2f}',
                    'pnl': '${:.2f}',
                    'pnl_pct': '{:.2f}%'
                }),
                use_container_width=True,
                hide_index=True
            )
            
            # Download trades
            csv = trades_display.to_csv(index=False)
            st.download_button(
                label="📥 Download Trade Log (CSV)",
                data=csv,
                file_name=f"{symbol}_{strategy_name}_trades.csv",
                mime="text/csv"
            )
        else:
            st.info("No trades to display")

else:
    # Instructions
    st.info("👈 Configure your backtest parameters and click 'Run Backtest'")
    
    st.markdown("""
    ### 📖 How to Use:
    
    1. **Select Symbol**: Choose a symbol with downloaded data
    2. **Choose Strategy**: Pick from available strategies
    3. **Adjust Parameters**: Fine-tune strategy parameters
    4. **Set Backtest Settings**: Configure capital, commission, slippage
    5. **Run Backtest**: Click the button to start
    6. **Analyze Results**: Review metrics, charts, and trade log
    
    ### 🎯 Available Strategies:
    
    - **SMA Crossover**: Buy when fast MA crosses above slow MA
    - **RSI Mean Reversion**: Buy oversold, sell overbought
    - **Bollinger Band Bounce**: Trade at band extremes
    - **MACD Momentum**: Follow MACD crossovers
    - **Combined SMA+RSI**: Require confirmation from both indicators
    
    ### 💡 Tips:
    
    - Test on **different time periods** to validate robustness
    - Compare against **buy & hold** benchmark
    - Watch for **overfitting** with too many parameters
    - Consider **transaction costs** in real trading
    - Higher **Sharpe ratio** indicates better risk-adjusted returns
    """)

st.markdown("---")
st.markdown("*Past performance does not guarantee future results*")
