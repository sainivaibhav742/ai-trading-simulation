"""
Strategy Framework for Trading
"""
from abc import ABC, abstractmethod
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional

from trading_ai.utils.logger import get_logger

logger = get_logger(__name__)


class Strategy(ABC):
    """Base class for trading strategies"""
    
    def __init__(self, name: str, params: Optional[Dict[str, Any]] = None):
        """
        Initialize strategy
        
        Args:
            name: Strategy name
            params: Strategy parameters
        """
        self.name = name
        self.params = params or {}
        logger.info(f"Initialized strategy: {name}")
    
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """
        Generate trading signals
        
        Args:
            df: DataFrame with price data and features
        
        Returns:
            Series with signals (1=buy, -1=sell, 0=hold)
        """
        pass
    
    def get_description(self) -> str:
        """Get strategy description"""
        return f"{self.name} with parameters: {self.params}"


class SMAStrategy(Strategy):
    """Simple Moving Average Crossover Strategy"""
    
    def __init__(self, fast_period: int = 20, slow_period: int = 50):
        """
        Initialize SMA crossover strategy
        
        Args:
            fast_period: Fast MA period
            slow_period: Slow MA period
        """
        params = {
            'fast_period': fast_period,
            'slow_period': slow_period
        }
        super().__init__("SMA Crossover", params)
        self.fast_period = fast_period
        self.slow_period = slow_period
    
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate signals based on SMA crossover"""
        # Calculate SMAs
        fast_sma = df['close'].rolling(window=self.fast_period).mean()
        slow_sma = df['close'].rolling(window=self.slow_period).mean()
        
        # Generate signals
        signals = pd.Series(0, index=df.index)
        signals[fast_sma > slow_sma] = 1   # Buy when fast > slow
        signals[fast_sma < slow_sma] = -1  # Sell when fast < slow
        
        return signals


class RSIStrategy(Strategy):
    """RSI Mean Reversion Strategy"""
    
    def __init__(self, period: int = 14, oversold: int = 30, overbought: int = 70):
        """
        Initialize RSI strategy
        
        Args:
            period: RSI period
            oversold: Oversold threshold (buy signal)
            overbought: Overbought threshold (sell signal)
        """
        params = {
            'period': period,
            'oversold': oversold,
            'overbought': overbought
        }
        super().__init__("RSI Mean Reversion", params)
        self.period = period
        self.oversold = oversold
        self.overbought = overbought
    
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate signals based on RSI"""
        from trading_ai.utils.indicators import calculate_rsi
        
        # Calculate RSI
        rsi = calculate_rsi(df, period=self.period)
        
        # Generate signals
        signals = pd.Series(0, index=df.index)
        signals[rsi < self.oversold] = 1      # Buy when oversold
        signals[rsi > self.overbought] = -1   # Sell when overbought
        
        return signals


class BollingerBandStrategy(Strategy):
    """Bollinger Band Bounce Strategy"""
    
    def __init__(self, period: int = 20, std_dev: float = 2.0):
        """
        Initialize Bollinger Band strategy
        
        Args:
            period: BB period
            std_dev: Standard deviation multiplier
        """
        params = {
            'period': period,
            'std_dev': std_dev
        }
        super().__init__("Bollinger Band Bounce", params)
        self.period = period
        self.std_dev = std_dev
    
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate signals based on Bollinger Bands"""
        from trading_ai.utils.indicators import calculate_bollinger_bands
        
        # Calculate Bollinger Bands
        upper, middle, lower = calculate_bollinger_bands(
            df, period=self.period, std_dev=self.std_dev
        )
        
        # Generate signals
        signals = pd.Series(0, index=df.index)
        signals[df['close'] < lower] = 1      # Buy at lower band
        signals[df['close'] > upper] = -1     # Sell at upper band
        
        return signals


class MACDStrategy(Strategy):
    """MACD Momentum Strategy"""
    
    def __init__(self, fast: int = 12, slow: int = 26, signal: int = 9):
        """
        Initialize MACD strategy
        
        Args:
            fast: Fast EMA period
            slow: Slow EMA period
            signal: Signal line period
        """
        params = {
            'fast': fast,
            'slow': slow,
            'signal': signal
        }
        super().__init__("MACD Momentum", params)
        self.fast = fast
        self.slow = slow
        self.signal = signal
    
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate signals based on MACD"""
        from trading_ai.utils.indicators import calculate_macd
        
        # Calculate MACD
        macd_line, signal_line, _ = calculate_macd(
            df, fast=self.fast, slow=self.slow, signal=self.signal
        )
        
        # Generate signals
        signals = pd.Series(0, index=df.index)
        signals[macd_line > signal_line] = 1   # Buy on crossover
        signals[macd_line < signal_line] = -1  # Sell on cross-under
        
        return signals


class CombinedStrategy(Strategy):
    """Combined Multi-Indicator Strategy"""
    
    def __init__(
        self,
        sma_fast: int = 20,
        sma_slow: int = 50,
        rsi_period: int = 14,
        rsi_oversold: int = 30,
        rsi_overbought: int = 70
    ):
        """
        Initialize combined strategy
        
        Requires both SMA and RSI confirmation
        """
        params = {
            'sma_fast': sma_fast,
            'sma_slow': sma_slow,
            'rsi_period': rsi_period,
            'rsi_oversold': rsi_oversold,
            'rsi_overbought': rsi_overbought
        }
        super().__init__("Combined SMA+RSI", params)
        self.sma_fast = sma_fast
        self.sma_slow = sma_slow
        self.rsi_period = rsi_period
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought
    
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate signals based on combined indicators"""
        from trading_ai.utils.indicators import calculate_rsi
        
        # Calculate indicators
        fast_sma = df['close'].rolling(window=self.sma_fast).mean()
        slow_sma = df['close'].rolling(window=self.sma_slow).mean()
        rsi = calculate_rsi(df, period=self.rsi_period)
        
        # Generate signals (require confirmation from both)
        signals = pd.Series(0, index=df.index)
        
        # Buy: fast SMA > slow SMA AND RSI oversold
        buy_condition = (fast_sma > slow_sma) & (rsi < self.rsi_oversold)
        signals[buy_condition] = 1
        
        # Sell: fast SMA < slow SMA AND RSI overbought
        sell_condition = (fast_sma < slow_sma) & (rsi > self.rsi_overbought)
        signals[sell_condition] = -1
        
        return signals


class MLStrategy(Strategy):
    """Machine Learning Based Strategy"""
    
    def __init__(self, ml_model, confidence_threshold: float = 0.6):
        """
        Initialize ML strategy
        
        Args:
            ml_model: Trained MLModel instance
            confidence_threshold: Minimum prediction confidence
        """
        params = {
            'confidence_threshold': confidence_threshold
        }
        super().__init__("ML Strategy", params)
        self.ml_model = ml_model
        self.confidence_threshold = confidence_threshold
    
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Generate signals based on ML model predictions"""
        from trading_ai.core.features import create_feature_matrix
        
        # Get model features
        feature_cols = self.ml_model.feature_names
        
        # Make predictions
        predictions = self.ml_model.predict(df[feature_cols])
        probabilities = self.ml_model.predict_proba(df[feature_cols])
        
        # Get max probability for confidence
        max_proba = probabilities.max(axis=1)
        
        # Generate signals
        signals = pd.Series(predictions, index=df.index)
        
        # Filter by confidence threshold
        signals[max_proba < self.confidence_threshold] = 0
        
        return signals


# Strategy registry
AVAILABLE_STRATEGIES = {
    'SMA Crossover': SMAStrategy,
    'RSI Mean Reversion': RSIStrategy,
    'Bollinger Band Bounce': BollingerBandStrategy,
    'MACD Momentum': MACDStrategy,
    'Combined SMA+RSI': CombinedStrategy,
    'ML Strategy': MLStrategy
}


def get_strategy(strategy_name: str, **params) -> Strategy:
    """
    Get strategy instance by name
    
    Args:
        strategy_name: Name of strategy
        **params: Strategy parameters
    
    Returns:
        Strategy instance
    """
    if strategy_name not in AVAILABLE_STRATEGIES:
        raise ValueError(f"Unknown strategy: {strategy_name}")
    
    strategy_class = AVAILABLE_STRATEGIES[strategy_name]
    return strategy_class(**params)


if __name__ == "__main__":
    print("✓ Strategy framework loaded")
    print("\nAvailable strategies:")
    for name in AVAILABLE_STRATEGIES.keys():
        print(f"  - {name}")
