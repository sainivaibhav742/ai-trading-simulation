"""
Data Explorer Page - Download and explore historical market data
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from trading_ai.core.ingestion import (
    DataFetcher, fetch_and_save, load_data, clean_data
)
from trading_ai.utils.config import SYMBOLS, DEFAULT_START_DATE
from trading_ai.utils.logger import get_logger

logger = get_logger(__name__)

# Page config
st.set_page_config(
    page_title="Data Explorer",
    page_icon="📊",
    layout="wide"
)

# Apply white theme
sys.path.append(str(Path(__file__).parent.parent))
from theme import apply_theme
apply_theme()

st.title("📊 Data Explorer")
st.markdown("### Download and explore historical market data")

st.markdown("---")

# Sidebar configuration
st.sidebar.header("⚙️ Data Configuration")

# Symbol selection
symbol = st.sidebar.selectbox(
    "Select Symbol",
    options=SYMBOLS,
    index=0
)

# Date range
col1, col2 = st.sidebar.columns(2)
with col1:
    start_date = st.date_input(
        "Start Date",
        value=datetime.strptime(DEFAULT_START_DATE, '%Y-%m-%d'),
        max_value=datetime.now()
    )

with col2:
    end_date = st.date_input(
        "End Date",
        value=datetime.now(),
        max_value=datetime.now()
    )

# Interval selection
interval = st.sidebar.selectbox(
    "Interval",
    options=["1d", "1h", "15m", "5m", "1m"],
    index=0,
    help="Data frequency"
)

# Data source
data_source = st.sidebar.selectbox(
    "Data Source",
    options=["yfinance"],
    index=0
)

st.sidebar.markdown("---")

# Fetch data button
fetch_button = st.sidebar.button("🔄 Fetch Data", use_container_width=True)

# Main content area
if fetch_button:
    with st.spinner(f"Fetching {symbol} data from {start_date} to {end_date}..."):
        try:
            # Fetch and save data
            success, df = fetch_and_save(
                symbol=symbol,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d'),
                interval=interval,
                source=data_source
            )
            
            if success and df is not None:
                st.success(f"✅ Successfully fetched {len(df)} rows of data for {symbol}")
                st.session_state['current_data'] = df
                st.session_state['current_symbol'] = symbol
            else:
                st.error("❌ Failed to fetch data. Please check the symbol and try again.")
                
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
            logger.error(f"Error fetching data: {e}", exc_info=True)

# Load existing data button
load_button = st.sidebar.button("📂 Load Saved Data", use_container_width=True)

if load_button:
    df = load_data(symbol, data_type='raw')
    if df is not None:
        st.success(f"✅ Loaded saved data for {symbol}")
        st.session_state['current_data'] = df
        st.session_state['current_symbol'] = symbol
    else:
        st.warning(f"⚠️ No saved data found for {symbol}. Please fetch data first.")

# Display data if available
if 'current_data' in st.session_state and st.session_state['current_data'] is not None:
    df = st.session_state['current_data']
    symbol = st.session_state.get('current_symbol', 'Unknown')
    
    # Data statistics
    st.markdown("## 📈 Data Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Rows", f"{len(df):,}")
    
    with col2:
        if 'datetime' in df.columns:
            date_range = f"{df['datetime'].min().strftime('%Y-%m-%d')} to {df['datetime'].max().strftime('%Y-%m-%d')}"
            st.metric("Date Range", date_range)
    
    with col3:
        missing = df.isnull().sum().sum()
        st.metric("Missing Values", missing)
    
    with col4:
        if 'close' in df.columns:
            price_range = f"${df['close'].min():.2f} - ${df['close'].max():.2f}"
            st.metric("Price Range", price_range)
    
    st.markdown("---")
    
    # Tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Chart", "📋 Data Table", "📈 Statistics", "💾 Download"])
    
    with tab1:
        st.markdown("### Interactive OHLCV Chart")
        
        # Create candlestick chart
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.7, 0.3]
        )
        
        # Candlestick chart
        if all(col in df.columns for col in ['open', 'high', 'low', 'close']):
            fig.add_trace(
                go.Candlestick(
                    x=df['datetime'] if 'datetime' in df.columns else df.index,
                    open=df['open'],
                    high=df['high'],
                    low=df['low'],
                    close=df['close'],
                    name='OHLC'
                ),
                row=1, col=1
            )
        
        # Volume bars
        if 'volume' in df.columns:
            colors = ['red' if df['close'].iloc[i] < df['open'].iloc[i] else 'green' 
                     for i in range(len(df))]
            
            fig.add_trace(
                go.Bar(
                    x=df['datetime'] if 'datetime' in df.columns else df.index,
                    y=df['volume'],
                    name='Volume',
                    marker_color=colors,
                    showlegend=False
                ),
                row=2, col=1
            )
        
        # Update layout
        fig.update_layout(
            title=f"{symbol} - {interval} Data",
            yaxis_title="Price ($)",
            yaxis2_title="Volume",
            xaxis_rangeslider_visible=False,
            height=700,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.markdown("### Raw Data Preview")
        
        # Show first N rows
        n_rows = st.slider("Number of rows to display", 10, 100, 20)
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**First Rows**")
            st.dataframe(df.head(n_rows), use_container_width=True)
        
        with col2:
            st.markdown("**Last Rows**")
            st.dataframe(df.tail(n_rows), use_container_width=True)
    
    with tab3:
        st.markdown("### Statistical Summary")
        
        # Basic statistics
        st.dataframe(df.describe(), use_container_width=True)
        
        # Additional metrics
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Price Statistics**")
            if 'close' in df.columns:
                price_stats = {
                    'Mean Price': f"${df['close'].mean():.2f}",
                    'Median Price': f"${df['close'].median():.2f}",
                    'Std Deviation': f"${df['close'].std():.2f}",
                    'Min Price': f"${df['close'].min():.2f}",
                    'Max Price': f"${df['close'].max():.2f}"
                }
                for key, value in price_stats.items():
                    st.write(f"- **{key}**: {value}")
        
        with col2:
            st.markdown("**Returns Statistics**")
            if 'returns' in df.columns:
                returns_stats = {
                    'Mean Return': f"{df['returns'].mean()*100:.4f}%",
                    'Std Return': f"{df['returns'].std()*100:.4f}%",
                    'Min Return': f"{df['returns'].min()*100:.4f}%",
                    'Max Return': f"{df['returns'].max()*100:.4f}%"
                }
                for key, value in returns_stats.items():
                    st.write(f"- **{key}**: {value}")
    
    with tab4:
        st.markdown("### Download Data")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # CSV download
            csv = df.to_csv(index=False)
            st.download_button(
                label="📥 Download as CSV",
                data=csv,
                file_name=f"{symbol}_{start_date}_{end_date}.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        with col2:
            # JSON download
            json_str = df.to_json(orient='records', date_format='iso')
            st.download_button(
                label="📥 Download as JSON",
                data=json_str,
                file_name=f"{symbol}_{start_date}_{end_date}.json",
                mime="application/json",
                use_container_width=True
            )

else:
    # Show instructions when no data is loaded
    st.info("👈 Select a symbol and date range, then click 'Fetch Data' to begin")
    
    st.markdown("""
    ### 📖 How to Use:
    
    1. **Select Symbol**: Choose from the dropdown (e.g., AAPL, MSFT, TSLA)
    2. **Set Date Range**: Pick start and end dates for historical data
    3. **Choose Interval**: Select data frequency (1d for daily, 1h for hourly, etc.)
    4. **Fetch Data**: Click the button to download data
    5. **Explore**: View charts, statistics, and download data
    
    ### 💡 Tips:
    - Use **longer date ranges** for backtesting strategies
    - **Daily (1d) interval** is recommended for most analyses
    - **Intraday data** (1h, 15m, 5m, 1m) may have limited history
    - Data is automatically **saved** for future use
    """)

st.markdown("---")
st.markdown("*Data provided by Yahoo Finance*")
