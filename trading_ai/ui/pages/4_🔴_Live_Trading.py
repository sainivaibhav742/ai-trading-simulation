"""
Live Trading Page - Monitor live signals and paper trading
"""
import streamlit as st
import pandas as pd
import time
import sys
from pathlib import Path
from datetime import datetime

sys.path.append(str(Path(__file__).parent.parent.parent))

from trading_ai.core.live import LiveDataFeed, PaperTradingEngine, LiveSignalGenerator
from trading_ai.core.strategy import get_strategy, AVAILABLE_STRATEGIES
from trading_ai.utils.config import SYMBOLS, INITIAL_CAPITAL
from trading_ai.utils.logger import get_logger

logger = get_logger(__name__)

st.set_page_config(page_title="Live Trading", page_icon="🔴", layout="wide")

# Apply white theme
sys.path.append(str(Path(__file__).parent.parent))
from theme import apply_theme
apply_theme()

st.title("🔴 Live Trading Dashboard")
st.markdown("### Real-time monitoring and paper trading")
st.markdown("---")

# Initialize session state
if 'trading_engine' not in st.session_state:
    st.session_state['trading_engine'] = None
if 'data_feed' not in st.session_state:
    st.session_state['data_feed'] = None
if 'signal_generator' not in st.session_state:
    st.session_state['signal_generator'] = None
if 'auto_trading' not in st.session_state:
    st.session_state['auto_trading'] = False
if 'selected_symbols' not in st.session_state:
    st.session_state['selected_symbols'] = [SYMBOLS[0]]

# Sidebar configuration
st.sidebar.header("⚙️ Trading Configuration")

# Symbol selection
selected_symbols = st.sidebar.multiselect(
    "Select Symbols",
    options=SYMBOLS,
    default=st.session_state['selected_symbols']
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Strategy Configuration")

# Strategy selection
strategy_name = st.sidebar.selectbox(
    "Select Strategy",
    options=[s for s in AVAILABLE_STRATEGIES.keys() if s != 'ML Strategy'],
    index=0
)

# Strategy parameters (simplified for demo)
if strategy_name == "SMA Crossover":
    fast_period = st.sidebar.slider("Fast Period", 5, 50, 20)
    slow_period = st.sidebar.slider("Slow Period", 20, 200, 50)
    strategy_params = {'fast_period': fast_period, 'slow_period': slow_period}
elif strategy_name == "RSI Mean Reversion":
    period = st.sidebar.slider("RSI Period", 7, 21, 14)
    oversold = st.sidebar.slider("Oversold", 20, 40, 30)
    overbought = st.sidebar.slider("Overbought", 60, 80, 70)
    strategy_params = {'period': period, 'oversold': oversold, 'overbought': overbought}
else:
    strategy_params = {}

st.sidebar.markdown("---")
st.sidebar.markdown("### Trading Settings")

initial_capital = st.sidebar.number_input(
    "Initial Capital ($)",
    min_value=1000.0,
    value=float(INITIAL_CAPITAL),
    step=10000.0
)

position_size = st.sidebar.slider("Position Size (%)", 1, 100, 10) / 100

st.sidebar.markdown("---")

# Initialize button
if st.sidebar.button("🚀 Initialize Trading Engine", use_container_width=True):
    with st.spinner("Initializing trading engine..."):
        try:
            # Initialize components
            data_feed = LiveDataFeed(selected_symbols)
            trading_engine = PaperTradingEngine(initial_capital=initial_capital)
            strategy = get_strategy(strategy_name, **strategy_params)
            signal_generator = LiveSignalGenerator(strategy, data_feed)
            
            # Store in session state
            st.session_state['trading_engine'] = trading_engine
            st.session_state['data_feed'] = data_feed
            st.session_state['signal_generator'] = signal_generator
            st.session_state['selected_symbols'] = selected_symbols
            st.session_state['strategy_name'] = strategy_name
            st.session_state['position_size'] = position_size
            
            st.success("✅ Trading engine initialized!")
            
        except Exception as e:
            st.error(f"❌ Initialization failed: {str(e)}")
            logger.error(f"Trading engine init error: {e}", exc_info=True)

# Auto trading toggle
st.sidebar.markdown("---")
st.sidebar.markdown("### Trading Controls")

auto_trading = st.sidebar.checkbox(
    "🤖 Enable Auto Trading",
    value=st.session_state.get('auto_trading', False)
)
st.session_state['auto_trading'] = auto_trading

if auto_trading:
    st.sidebar.warning("⚠️ Auto trading is ENABLED")
else:
    st.sidebar.info("ℹ️ Manual trading mode")

# Refresh button
refresh = st.sidebar.button("🔄 Refresh Data", use_container_width=True)

# Main content
if st.session_state['trading_engine'] is not None:
    trading_engine = st.session_state['trading_engine']
    data_feed = st.session_state['data_feed']
    signal_generator = st.session_state['signal_generator']
    
    # Get current statistics
    stats = trading_engine.get_statistics()
    
    # Portfolio status
    st.markdown("## 💼 Portfolio Status")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Equity", f"${stats['equity']:,.2f}")
    with col2:
        st.metric("Cash", f"${stats['cash']:,.2f}")
    with col3:
        st.metric("Positions Value", f"${stats['positions_value']:,.2f}")
    with col4:
        st.metric(
            "Total Return",
            f"{stats['total_return']:.2f}%",
            delta=f"{stats['total_return']:.2f}%"
        )
    with col5:
        st.metric("# Positions", stats['num_positions'])
    
    st.markdown("---")
    
    # Live prices and signals
    st.markdown("## 📊 Live Market Data & Signals")
    
    # Get live prices
    live_data = []
    for symbol in selected_symbols:
        price = data_feed.get_live_price(symbol)
        signal = signal_generator.generate_signal(symbol)
        
        if price is not None:
            signal_text = {1: '🟢 BUY', 0: '⚪ HOLD', -1: '🔴 SELL'}.get(signal, '❓ N/A')
            
            live_data.append({
                'Symbol': symbol,
                'Price': f"${price:.2f}",
                'Signal': signal_text,
                'Last Update': datetime.now().strftime('%H:%M:%S')
            })
            
            # Execute auto trade if enabled
            if auto_trading and signal != 0:
                # Check if we should trade
                current_positions = trading_engine.get_positions_list()
                symbol_positions = [p for p in current_positions if p['symbol'] == symbol]
                
                if signal == 1 and len(symbol_positions) == 0:
                    # Buy signal and no position
                    quantity = (stats['cash'] * position_size) / price
                    if quantity > 0:
                        success = trading_engine.execute_order(symbol, 'buy', quantity, price)
                        if success:
                            st.toast(f"✅ Bought {quantity:.2f} shares of {symbol}")
                
                elif signal == -1 and len(symbol_positions) > 0:
                    # Sell signal and have position
                    quantity = symbol_positions[0]['quantity']
                    success = trading_engine.execute_order(symbol, 'sell', quantity, price)
                    if success:
                        st.toast(f"✅ Sold {quantity:.2f} shares of {symbol}")
    
    if live_data:
        st.dataframe(pd.DataFrame(live_data), use_container_width=True, hide_index=True)
    
    # Manual trading buttons
    if not auto_trading:
        st.markdown("### Manual Trading")
        
        cols = st.columns(len(selected_symbols))
        for idx, symbol in enumerate(selected_symbols):
            with cols[idx]:
                st.markdown(f"**{symbol}**")
                
                col_buy, col_sell = st.columns(2)
                
                with col_buy:
                    if st.button(f"🟢 Buy", key=f"buy_{symbol}", use_container_width=True):
                        price = data_feed.get_live_price(symbol)
                        if price:
                            quantity = (stats['cash'] * position_size) / price
                            if quantity > 0:
                                success = trading_engine.execute_order(symbol, 'buy', quantity, price)
                                if success:
                                    st.success(f"Bought {quantity:.2f} shares")
                                    st.rerun()
                
                with col_sell:
                    if st.button(f"🔴 Sell", key=f"sell_{symbol}", use_container_width=True):
                        positions = trading_engine.get_positions_list()
                        symbol_pos = [p for p in positions if p['symbol'] == symbol]
                        if symbol_pos:
                            price = data_feed.get_live_price(symbol)
                            if price:
                                quantity = symbol_pos[0]['quantity']
                                success = trading_engine.execute_order(symbol, 'sell', quantity, price)
                                if success:
                                    st.success(f"Sold {quantity:.2f} shares")
                                    st.rerun()
                        else:
                            st.warning("No position to sell")
    
    st.markdown("---")
    
    # Current positions
    st.markdown("## 📈 Current Positions")
    
    positions = trading_engine.get_positions_list()
    
    if positions:
        # Update position prices
        prices = {p['symbol']: data_feed.get_live_price(p['symbol']) for p in positions}
        trading_engine.update_positions(prices)
        
        # Get updated positions
        positions = trading_engine.get_positions_list()
        
        positions_df = pd.DataFrame(positions)
        positions_df = positions_df[['symbol', 'quantity', 'entry_price', 'current_price', 'pnl', 'pnl_pct']]
        
        st.dataframe(
            positions_df.style.format({
                'quantity': '{:.2f}',
                'entry_price': '${:.2f}',
                'current_price': '${:.2f}',
                'pnl': '${:.2f}',
                'pnl_pct': '{:.2f}%'
            }).applymap(
                lambda x: 'color: green' if x > 0 else 'color: red' if x < 0 else '',
                subset=['pnl', 'pnl_pct']
            ),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No open positions")
    
    st.markdown("---")
    
    # Trading statistics
    st.markdown("## 📊 Trading Statistics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Trades", stats['total_trades'])
    with col2:
        st.metric("Winning Trades", stats['winning_trades'])
    with col3:
        st.metric("Losing Trades", stats['losing_trades'])
    with col4:
        st.metric("Win Rate", f"{stats['win_rate']:.1f}%")
    
    # Trade history
    with st.expander("📋 Trade History", expanded=False):
        if trading_engine.trade_history:
            trade_df = pd.DataFrame(trading_engine.trade_history)
            st.dataframe(trade_df, use_container_width=True, hide_index=True)
        else:
            st.info("No trades yet")
    
    # Record equity
    trading_engine.record_equity()
    
    # Equity curve
    if len(trading_engine.equity_history) > 1:
        with st.expander("📈 Equity Curve", expanded=False):
            equity_df = pd.DataFrame(trading_engine.equity_history)
            equity_df['time'] = pd.to_datetime(equity_df['time'])
            
            import plotly.graph_objects as go
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=equity_df['time'],
                y=equity_df['equity'],
                mode='lines',
                name='Equity',
                line=dict(color='green', width=2)
            ))
            fig.update_layout(
                xaxis_title="Time",
                yaxis_title="Equity ($)",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)

else:
    # Instructions
    st.info("👈 Configure your trading parameters and click 'Initialize Trading Engine'")
    
    st.markdown("""
    ### 📖 How to Use:
    
    1. **Select Symbols**: Choose symbols to trade
    2. **Choose Strategy**: Pick a trading strategy
    3. **Configure Settings**: Set capital and position size
    4. **Initialize Engine**: Click to start paper trading
    5. **Enable Auto Trading**: Toggle for automated trades (optional)
    6. **Monitor**: Watch live prices, signals, and positions
    7. **Manual Trading**: Use buy/sell buttons in manual mode
    
    ### 🎯 Trading Modes:
    
    - **Manual Mode**: You control all trades with buttons
    - **Auto Trading**: Engine executes trades automatically based on signals
    
    ### ⚠️ Important Notes:
    
    - This is **PAPER TRADING** only (simulated, no real money)
    - Prices are delayed (not truly real-time)
    - Use this to test strategies safely
    - Commission and slippage are simulated
    - **NEVER use real money without thorough testing**
    
    ### 💡 Tips:
    
    - Start with **manual mode** to understand signals
    - Test **auto trading** with small position sizes
    - Monitor **win rate** and equity curve
    - Use **stop-loss** rules in real trading
    - **Paper trade for weeks** before going live
    """)

st.markdown("---")
st.markdown("*Paper trading simulation - No real money involved*")

# Auto-refresh if trading is active
if st.session_state.get('trading_engine') and st.session_state.get('auto_trading'):
    time.sleep(5)
    st.rerun()
