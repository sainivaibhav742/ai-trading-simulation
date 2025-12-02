"""
Live Trading and Paper Trading Engine
"""
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List
from datetime import datetime
import time
import yfinance as yf

from trading_ai.utils.config import INITIAL_CAPITAL, COMMISSION_RATE, SLIPPAGE_RATE
from trading_ai.utils.logger import get_logger
from trading_ai.utils.helpers import save_json, load_json
from trading_ai.core.strategy import Strategy

logger = get_logger(__name__)


class LiveDataFeed:
    """Real-time data feed"""
    
    def __init__(self, symbols: List[str]):
        """
        Initialize live data feed
        
        Args:
            symbols: List of symbols to track
        """
        self.symbols = symbols
        self.latest_prices = {}
        logger.info(f"LiveDataFeed initialized for {len(symbols)} symbols")
    
    def get_live_price(self, symbol: str) -> Optional[float]:
        """
        Get current price for symbol
        
        Args:
            symbol: Trading symbol
        
        Returns:
            Current price or None
        """
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period='1d', interval='1m')
            
            if not data.empty:
                price = data['Close'].iloc[-1]
                self.latest_prices[symbol] = price
                return price
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get price for {symbol}: {e}")
            return None
    
    def get_latest_data(self, symbol: str, periods: int = 100) -> Optional[pd.DataFrame]:
        """
        Get recent OHLCV data for signal generation
        
        Args:
            symbol: Trading symbol
            periods: Number of periods to fetch
        
        Returns:
            DataFrame with recent data
        """
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period='1d', interval='1m')
            
            if not data.empty:
                data.columns = data.columns.str.lower()
                data = data.reset_index()
                return data.tail(periods)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get data for {symbol}: {e}")
            return None


class Position:
    """Trading position"""
    
    def __init__(
        self,
        symbol: str,
        quantity: float,
        entry_price: float,
        entry_time: datetime
    ):
        """Initialize position"""
        self.symbol = symbol
        self.quantity = quantity
        self.entry_price = entry_price
        self.entry_time = entry_time
        self.current_price = entry_price
        self.pnl = 0.0
        self.pnl_pct = 0.0
    
    def update_price(self, price: float):
        """Update current price and P&L"""
        self.current_price = price
        self.pnl = (price - self.entry_price) * self.quantity
        self.pnl_pct = ((price - self.entry_price) / self.entry_price) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'symbol': self.symbol,
            'quantity': self.quantity,
            'entry_price': self.entry_price,
            'current_price': self.current_price,
            'entry_time': self.entry_time.isoformat(),
            'pnl': self.pnl,
            'pnl_pct': self.pnl_pct
        }


class PaperTradingEngine:
    """Paper trading simulation engine"""
    
    def __init__(
        self,
        initial_capital: float = INITIAL_CAPITAL,
        commission: float = COMMISSION_RATE,
        slippage: float = SLIPPAGE_RATE
    ):
        """
        Initialize paper trading engine
        
        Args:
            initial_capital: Starting capital
            commission: Commission rate
            slippage: Slippage rate
        """
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.commission = commission
        self.slippage = slippage
        
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[Dict] = []
        self.equity_history: List[Dict] = []
        
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        
        logger.info(f"PaperTradingEngine initialized: ${initial_capital:,.2f}")
    
    def get_equity(self) -> float:
        """Calculate total equity"""
        position_value = sum(
            pos.quantity * pos.current_price
            for pos in self.positions.values()
        )
        return self.cash + position_value
    
    def get_position_value(self) -> float:
        """Get total position value"""
        return sum(
            pos.quantity * pos.current_price
            for pos in self.positions.values()
        )
    
    def execute_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float
    ) -> bool:
        """
        Execute a trade
        
        Args:
            symbol: Trading symbol
            side: 'buy' or 'sell'
            quantity: Number of shares/contracts
            price: Execution price
        
        Returns:
            Success status
        """
        try:
            # Apply slippage
            if side == 'buy':
                execution_price = price * (1 + self.slippage)
            else:
                execution_price = price * (1 - self.slippage)
            
            # Calculate costs
            trade_value = execution_price * quantity
            commission_cost = trade_value * self.commission
            total_cost = trade_value + commission_cost
            
            if side == 'buy':
                # Check if enough cash
                if total_cost > self.cash:
                    logger.warning(f"Insufficient cash for {symbol} buy")
                    return False
                
                # Execute buy
                self.cash -= total_cost
                
                if symbol in self.positions:
                    # Add to existing position
                    pos = self.positions[symbol]
                    new_quantity = pos.quantity + quantity
                    pos.entry_price = (
                        (pos.entry_price * pos.quantity + execution_price * quantity)
                        / new_quantity
                    )
                    pos.quantity = new_quantity
                else:
                    # Open new position
                    self.positions[symbol] = Position(
                        symbol=symbol,
                        quantity=quantity,
                        entry_price=execution_price,
                        entry_time=datetime.now()
                    )
                
                logger.info(f"BUY {quantity} {symbol} @ ${execution_price:.2f}")
                
            elif side == 'sell':
                # Check if position exists
                if symbol not in self.positions:
                    logger.warning(f"No position to sell for {symbol}")
                    return False
                
                pos = self.positions[symbol]
                
                # Check if enough quantity
                if quantity > pos.quantity:
                    logger.warning(f"Insufficient quantity for {symbol} sell")
                    return False
                
                # Execute sell
                sell_value = execution_price * quantity - commission_cost
                self.cash += sell_value
                
                # Calculate P&L
                pnl = (execution_price - pos.entry_price) * quantity - commission_cost
                
                # Update position
                pos.quantity -= quantity
                
                if pos.quantity == 0:
                    # Close position
                    del self.positions[symbol]
                
                # Update trade statistics
                self.total_trades += 1
                if pnl > 0:
                    self.winning_trades += 1
                else:
                    self.losing_trades += 1
                
                logger.info(f"SELL {quantity} {symbol} @ ${execution_price:.2f}, P&L: ${pnl:.2f}")
            
            # Record trade
            self.trade_history.append({
                'time': datetime.now().isoformat(),
                'symbol': symbol,
                'side': side,
                'quantity': quantity,
                'price': execution_price,
                'commission': commission_cost
            })
            
            return True
            
        except Exception as e:
            logger.error(f"Order execution failed: {e}")
            return False
    
    def update_positions(self, prices: Dict[str, float]):
        """Update all position prices"""
        for symbol, position in self.positions.items():
            if symbol in prices:
                position.update_price(prices[symbol])
    
    def record_equity(self):
        """Record current equity"""
        self.equity_history.append({
            'time': datetime.now().isoformat(),
            'equity': self.get_equity(),
            'cash': self.cash,
            'positions_value': self.get_position_value()
        })
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get trading statistics"""
        equity = self.get_equity()
        total_return = ((equity - self.initial_capital) / self.initial_capital) * 100
        
        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        
        return {
            'equity': equity,
            'cash': self.cash,
            'positions_value': self.get_position_value(),
            'total_return': total_return,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': win_rate,
            'num_positions': len(self.positions)
        }
    
    def get_positions_list(self) -> List[Dict]:
        """Get list of current positions"""
        return [pos.to_dict() for pos in self.positions.values()]


class LiveSignalGenerator:
    """Generate live trading signals"""
    
    def __init__(self, strategy: Strategy, data_feed: LiveDataFeed):
        """
        Initialize signal generator
        
        Args:
            strategy: Trading strategy
            data_feed: Live data feed
        """
        self.strategy = strategy
        self.data_feed = data_feed
        self.last_signals = {}
        logger.info(f"LiveSignalGenerator initialized with {strategy.name}")
    
    def generate_signal(self, symbol: str) -> Optional[int]:
        """
        Generate signal for symbol
        
        Args:
            symbol: Trading symbol
        
        Returns:
            Signal (1=buy, -1=sell, 0=hold) or None
        """
        try:
            # Get latest data
            df = self.data_feed.get_latest_data(symbol, periods=200)
            
            if df is None or df.empty:
                return None
            
            # Generate signals
            signals = self.strategy.generate_signals(df)
            
            # Get latest signal
            latest_signal = signals.iloc[-1]
            
            # Store signal
            self.last_signals[symbol] = {
                'signal': int(latest_signal),
                'time': datetime.now().isoformat()
            }
            
            return int(latest_signal)
            
        except Exception as e:
            logger.error(f"Signal generation failed for {symbol}: {e}")
            return None


if __name__ == "__main__":
    print("✓ Live trading module loaded")
