"""
Vectorized Backtesting Engine
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

from trading_ai.utils.config import COMMISSION_RATE, SLIPPAGE_RATE
from trading_ai.utils.logger import get_logger
from trading_ai.core.strategy import Strategy

logger = get_logger(__name__)


class Backtester:
    """Vectorized backtesting engine"""
    
    def __init__(
        self,
        data: pd.DataFrame,
        initial_capital: float = 100000,
        commission: float = COMMISSION_RATE,
        slippage: float = SLIPPAGE_RATE,
        position_size: float = 1.0
    ):
        """
        Initialize backtester
        
        Args:
            data: DataFrame with OHLCV data
            initial_capital: Starting capital
            commission: Commission rate (0.001 = 0.1%)
            slippage: Slippage rate (0.0005 = 0.05%)
            position_size: Position size as fraction of capital (1.0 = 100%)
        """
        self.data = data.copy()
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        self.position_size = position_size
        
        # Results storage
        self.equity_curve = None
        self.trades = None
        self.metrics = None
        
        logger.info(f"Backtester initialized: ${initial_capital:,.2f} capital, "
                   f"{commission*100:.2f}% commission, {slippage*100:.3f}% slippage")
    
    def run_backtest(
        self,
        strategy: Strategy,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Run vectorized backtest
        
        Args:
            strategy: Trading strategy
            stop_loss: Stop loss percentage (e.g., 0.02 = 2%)
            take_profit: Take profit percentage (e.g., 0.05 = 5%)
        
        Returns:
            Dictionary with backtest results
        """
        logger.info(f"Running backtest with {strategy.name}")
        
        # Generate signals
        signals = strategy.generate_signals(self.data)
        
        # Create positions from signals (1 for long, 0 for flat, -1 for short if allowed)
        positions = signals.copy()
        
        # Calculate entry/exit prices with slippage
        entry_prices = self.data['close'] * (1 + self.slippage)  # Buy at higher price
        exit_prices = self.data['close'] * (1 - self.slippage)   # Sell at lower price
        
        # Calculate position changes (when we enter/exit)
        position_changes = positions.diff()
        
        # Calculate returns
        returns = self._calculate_returns(positions, entry_prices, exit_prices, position_changes)
        
        # Calculate equity curve
        equity_curve = self.initial_capital * (1 + returns).cumprod()
        
        # Calculate trades
        trades = self._extract_trades(positions, self.data, entry_prices, exit_prices)
        
        # Calculate metrics
        metrics = self._calculate_metrics(equity_curve, trades, returns)
        
        # Store results
        self.equity_curve = equity_curve
        self.trades = trades
        self.metrics = metrics
        
        # Create results DataFrame
        results = self.data.copy()
        results['signal'] = signals
        results['position'] = positions
        results['equity'] = equity_curve
        results['returns'] = returns
        
        logger.info(f"Backtest complete: {len(trades)} trades, "
                   f"Final equity: ${equity_curve.iloc[-1]:,.2f}")
        
        return {
            'results': results,
            'equity_curve': equity_curve,
            'trades': trades,
            'metrics': metrics
        }
    
    def _calculate_returns(
        self,
        positions: pd.Series,
        entry_prices: pd.Series,
        exit_prices: pd.Series,
        position_changes: pd.Series
    ) -> pd.Series:
        """Calculate period returns including costs"""
        # Calculate market returns
        market_returns = self.data['close'].pct_change()
        
        # Apply position (only get returns when in position)
        strategy_returns = positions.shift(1) * market_returns
        
        # Apply commission on position changes
        commission_costs = np.abs(position_changes) * self.commission
        
        # Net returns after costs
        net_returns = strategy_returns - commission_costs
        
        return net_returns.fillna(0)
    
    def _extract_trades(
        self,
        positions: pd.Series,
        data: pd.DataFrame,
        entry_prices: pd.Series,
        exit_prices: pd.Series
    ) -> pd.DataFrame:
        """Extract individual trades from positions"""
        trades = []
        
        in_position = False
        entry_idx = None
        entry_price = None
        
        for i in range(len(positions)):
            if not in_position and positions.iloc[i] != 0:
                # Enter position
                in_position = True
                entry_idx = i
                entry_price = entry_prices.iloc[i]
                
            elif in_position and positions.iloc[i] == 0:
                # Exit position
                exit_idx = i
                exit_price = exit_prices.iloc[i]
                
                # Calculate P&L
                pnl_pct = (exit_price - entry_price) / entry_price
                pnl_pct -= (self.commission * 2)  # Entry and exit commission
                
                position_value = self.initial_capital * self.position_size
                pnl = position_value * pnl_pct
                
                trades.append({
                    'entry_date': data.index[entry_idx] if isinstance(data.index, pd.DatetimeIndex) else data.iloc[entry_idx]['datetime'],
                    'exit_date': data.index[exit_idx] if isinstance(data.index, pd.DatetimeIndex) else data.iloc[exit_idx]['datetime'],
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'pnl': pnl,
                    'pnl_pct': pnl_pct * 100,
                    'duration': exit_idx - entry_idx
                })
                
                in_position = False
        
        return pd.DataFrame(trades)
    
    def _calculate_metrics(
        self,
        equity_curve: pd.Series,
        trades: pd.DataFrame,
        returns: pd.Series
    ) -> Dict[str, Any]:
        """Calculate comprehensive performance metrics"""
        
        # Total return
        total_return = (equity_curve.iloc[-1] - self.initial_capital) / self.initial_capital
        
        # CAGR (assuming daily data)
        days = len(equity_curve)
        years = days / 252  # Trading days per year
        cagr = (equity_curve.iloc[-1] / self.initial_capital) ** (1 / years) - 1 if years > 0 else 0
        
        # Volatility (annualized)
        volatility = returns.std() * np.sqrt(252)
        
        # Sharpe Ratio (assuming 0% risk-free rate)
        sharpe = (returns.mean() * 252) / (returns.std() * np.sqrt(252)) if returns.std() > 0 else 0
        
        # Sortino Ratio (downside deviation)
        downside_returns = returns[returns < 0]
        downside_std = downside_returns.std() * np.sqrt(252)
        sortino = (returns.mean() * 252) / downside_std if downside_std > 0 else 0
        
        # Max Drawdown
        cumulative = (1 + returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # Max Drawdown Duration
        is_dd = drawdown < 0
        dd_periods = is_dd.astype(int).groupby((~is_dd).cumsum()).sum()
        max_dd_duration = dd_periods.max() if len(dd_periods) > 0 else 0
        
        # Trade statistics
        if len(trades) > 0:
            winning_trades = trades[trades['pnl'] > 0]
            losing_trades = trades[trades['pnl'] < 0]
            
            win_rate = len(winning_trades) / len(trades)
            
            avg_win = winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0
            avg_loss = losing_trades['pnl'].mean() if len(losing_trades) > 0 else 0
            
            profit_factor = abs(winning_trades['pnl'].sum() / losing_trades['pnl'].sum()) if len(losing_trades) > 0 and losing_trades['pnl'].sum() != 0 else 0
            
            best_trade = trades['pnl'].max()
            worst_trade = trades['pnl'].min()
            avg_duration = trades['duration'].mean()
        else:
            win_rate = 0
            avg_win = 0
            avg_loss = 0
            profit_factor = 0
            best_trade = 0
            worst_trade = 0
            avg_duration = 0
        
        # Calmar Ratio
        calmar = cagr / abs(max_drawdown) if max_drawdown != 0 else 0
        
        metrics = {
            'Total Return (%)': total_return * 100,
            'CAGR (%)': cagr * 100,
            'Sharpe Ratio': sharpe,
            'Sortino Ratio': sortino,
            'Max Drawdown (%)': max_drawdown * 100,
            'Max DD Duration (days)': max_dd_duration,
            'Calmar Ratio': calmar,
            'Volatility (%)': volatility * 100,
            'Win Rate (%)': win_rate * 100,
            'Profit Factor': profit_factor,
            'Number of Trades': len(trades),
            'Avg Win ($)': avg_win,
            'Avg Loss ($)': avg_loss,
            'Best Trade ($)': best_trade,
            'Worst Trade ($)': worst_trade,
            'Avg Duration (days)': avg_duration,
            'Final Equity ($)': equity_curve.iloc[-1],
            'Initial Capital ($)': self.initial_capital
        }
        
        return metrics


if __name__ == "__main__":
    print("✓ Backtesting engine loaded")
