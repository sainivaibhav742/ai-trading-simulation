"""
Plotting Utilities for Visualization
"""
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Optional


def plot_equity_curve(
    equity: pd.Series,
    benchmark: Optional[pd.Series] = None,
    title: str = "Equity Curve"
) -> go.Figure:
    """
    Plot equity curve
    
    Args:
        equity: Equity curve series
        benchmark: Optional benchmark series
        title: Chart title
    
    Returns:
        Plotly figure
    """
    fig = go.Figure()
    
    # Equity curve
    fig.add_trace(go.Scatter(
        x=equity.index,
        y=equity,
        mode='lines',
        name='Strategy',
        line=dict(color='#00CC96', width=2)
    ))
    
    # Benchmark
    if benchmark is not None:
        fig.add_trace(go.Scatter(
            x=benchmark.index,
            y=benchmark,
            mode='lines',
            name='Buy & Hold',
            line=dict(color='#636EFA', width=2, dash='dash')
        ))
    
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Equity ($)",
        hovermode='x unified',
        height=500,
        showlegend=True
    )
    
    return fig


def plot_drawdown(equity: pd.Series, title: str = "Drawdown") -> go.Figure:
    """
    Plot drawdown chart
    
    Args:
        equity: Equity curve series
        title: Chart title
    
    Returns:
        Plotly figure
    """
    # Calculate drawdown
    cumulative = equity / equity.iloc[0]
    running_max = cumulative.expanding().max()
    drawdown = (cumulative - running_max) / running_max * 100
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=drawdown.index,
        y=drawdown,
        mode='lines',
        name='Drawdown',
        fill='tozeroy',
        line=dict(color='#EF553B', width=2),
        fillcolor='rgba(239, 85, 59, 0.3)'
    ))
    
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Drawdown (%)",
        hovermode='x unified',
        height=300
    )
    
    return fig


def plot_price_with_signals(
    df: pd.DataFrame,
    signals: pd.Series,
    title: str = "Price with Signals"
) -> go.Figure:
    """
    Plot price chart with buy/sell signals
    
    Args:
        df: DataFrame with OHLCV data
        signals: Series with signals (1=buy, -1=sell, 0=hold)
        title: Chart title
    
    Returns:
        Plotly figure
    """
    fig = go.Figure()
    
    # Candlestick chart
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df['open'],
        high=df['high'],
        low=df['low'],
        close=df['close'],
        name='Price'
    ))
    
    # Buy signals
    buy_signals = df[signals == 1]
    if len(buy_signals) > 0:
        fig.add_trace(go.Scatter(
            x=buy_signals.index,
            y=buy_signals['low'] * 0.99,
            mode='markers',
            name='Buy',
            marker=dict(
                symbol='triangle-up',
                size=12,
                color='green',
                line=dict(width=2, color='darkgreen')
            )
        ))
    
    # Sell signals
    sell_signals = df[signals == -1]
    if len(sell_signals) > 0:
        fig.add_trace(go.Scatter(
            x=sell_signals.index,
            y=sell_signals['high'] * 1.01,
            mode='markers',
            name='Sell',
            marker=dict(
                symbol='triangle-down',
                size=12,
                color='red',
                line=dict(width=2, color='darkred')
            )
        ))
    
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Price ($)",
        xaxis_rangeslider_visible=False,
        height=600,
        hovermode='x unified'
    )
    
    return fig


def plot_returns_distribution(returns: pd.Series, title: str = "Returns Distribution") -> go.Figure:
    """
    Plot returns distribution histogram
    
    Args:
        returns: Returns series
        title: Chart title
    
    Returns:
        Plotly figure
    """
    fig = go.Figure()
    
    fig.add_trace(go.Histogram(
        x=returns * 100,
        nbinsx=50,
        name='Returns',
        marker_color='#636EFA'
    ))
    
    fig.update_layout(
        title=title,
        xaxis_title="Returns (%)",
        yaxis_title="Frequency",
        height=400,
        showlegend=False
    )
    
    return fig


def plot_monthly_returns(equity: pd.Series, title: str = "Monthly Returns Heatmap") -> go.Figure:
    """
    Plot monthly returns heatmap
    
    Args:
        equity: Equity curve series
        title: Chart title
    
    Returns:
        Plotly figure
    """
    # Calculate monthly returns
    if not isinstance(equity.index, pd.DatetimeIndex):
        return go.Figure()
    
    monthly_equity = equity.resample('M').last()
    monthly_returns = monthly_equity.pct_change() * 100
    
    # Create pivot table
    monthly_returns_df = pd.DataFrame({
        'year': monthly_returns.index.year,
        'month': monthly_returns.index.month,
        'return': monthly_returns.values
    })
    
    pivot = monthly_returns_df.pivot(index='month', columns='year', values='return')
    
    # Month names
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    fig = go.Figure(data=go.Heatmap(
        z=pivot.values,
        x=pivot.columns,
        y=month_names,
        colorscale='RdYlGn',
        zmid=0,
        text=pivot.values,
        texttemplate='%{text:.1f}%',
        textfont={"size": 10},
        colorbar=dict(title="Return (%)")
    ))
    
    fig.update_layout(
        title=title,
        xaxis_title="Year",
        yaxis_title="Month",
        height=400
    )
    
    return fig


def plot_trade_analysis(trades: pd.DataFrame) -> go.Figure:
    """
    Plot trade analysis (win/loss distribution)
    
    Args:
        trades: DataFrame with trade information
    
    Returns:
        Plotly figure
    """
    if len(trades) == 0:
        return go.Figure()
    
    # Separate wins and losses
    wins = trades[trades['pnl'] > 0]['pnl']
    losses = trades[trades['pnl'] < 0]['pnl']
    
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Trade P&L Distribution", "Win vs Loss Count")
    )
    
    # Histogram of P&L
    fig.add_trace(
        go.Histogram(x=wins, name='Wins', marker_color='green', nbinsx=20),
        row=1, col=1
    )
    fig.add_trace(
        go.Histogram(x=losses, name='Losses', marker_color='red', nbinsx=20),
        row=1, col=1
    )
    
    # Bar chart of win/loss count
    fig.add_trace(
        go.Bar(
            x=['Wins', 'Losses'],
            y=[len(wins), len(losses)],
            marker_color=['green', 'red'],
            text=[len(wins), len(losses)],
            textposition='auto',
            showlegend=False
        ),
        row=1, col=2
    )
    
    fig.update_xaxes(title_text="P&L ($)", row=1, col=1)
    fig.update_yaxes(title_text="Frequency", row=1, col=1)
    fig.update_xaxes(title_text="", row=1, col=2)
    fig.update_yaxes(title_text="Count", row=1, col=2)
    
    fig.update_layout(height=400, showlegend=True)
    
    return fig


if __name__ == "__main__":
    print("✓ Plotting utilities loaded")
