"""
Technical Indicators Library
"""
import pandas as pd
import numpy as np
from typing import Optional

def calculate_sma(df: pd.DataFrame, column: str = 'close', period: int = 20) -> pd.Series:
    """Simple Moving Average"""
    return df[column].rolling(window=period).mean()

def calculate_ema(df: pd.DataFrame, column: str = 'close', period: int = 20) -> pd.Series:
    """Exponential Moving Average"""
    return df[column].ewm(span=period, adjust=False).mean()

def calculate_rsi(df: pd.DataFrame, column: str = 'close', period: int = 14) -> pd.Series:
    """
    Relative Strength Index
    
    Args:
        df: DataFrame with price data
        column: Column to calculate RSI on
        period: RSI period (default: 14)
    
    Returns:
        RSI series
    """
    delta = df[column].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(
    df: pd.DataFrame,
    column: str = 'close',
    fast: int = 12,
    slow: int = 26,
    signal: int = 9
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    MACD (Moving Average Convergence Divergence)
    
    Returns:
        (macd_line, signal_line, histogram)
    """
    ema_fast = df[column].ewm(span=fast, adjust=False).mean()
    ema_slow = df[column].ewm(span=slow, adjust=False).mean()
    
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    
    return macd_line, signal_line, histogram

def calculate_bollinger_bands(
    df: pd.DataFrame,
    column: str = 'close',
    period: int = 20,
    std_dev: float = 2.0
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    Bollinger Bands
    
    Returns:
        (upper_band, middle_band, lower_band)
    """
    middle_band = df[column].rolling(window=period).mean()
    std = df[column].rolling(window=period).std()
    
    upper_band = middle_band + (std * std_dev)
    lower_band = middle_band - (std * std_dev)
    
    return upper_band, middle_band, lower_band

def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Average True Range
    
    Args:
        df: DataFrame with OHLC data
        period: ATR period
    
    Returns:
        ATR series
    """
    high_low = df['high'] - df['low']
    high_close = np.abs(df['high'] - df['close'].shift())
    low_close = np.abs(df['low'] - df['close'].shift())
    
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = ranges.max(axis=1)
    
    atr = true_range.rolling(window=period).mean()
    return atr

def calculate_stochastic(
    df: pd.DataFrame,
    period: int = 14,
    smooth_k: int = 3,
    smooth_d: int = 3
) -> tuple[pd.Series, pd.Series]:
    """
    Stochastic Oscillator
    
    Returns:
        (%K, %D)
    """
    low_min = df['low'].rolling(window=period).min()
    high_max = df['high'].rolling(window=period).max()
    
    k = 100 * (df['close'] - low_min) / (high_max - low_min)
    k = k.rolling(window=smooth_k).mean()  # Smooth %K
    d = k.rolling(window=smooth_d).mean()  # %D is SMA of %K
    
    return k, d

def calculate_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Average Directional Index
    
    Args:
        df: DataFrame with OHLC data
        period: ADX period
    
    Returns:
        ADX series
    """
    # Calculate +DM and -DM
    high_diff = df['high'].diff()
    low_diff = -df['low'].diff()
    
    plus_dm = high_diff.where((high_diff > low_diff) & (high_diff > 0), 0)
    minus_dm = low_diff.where((low_diff > high_diff) & (low_diff > 0), 0)
    
    # Calculate ATR
    atr = calculate_atr(df, period)
    
    # Calculate +DI and -DI
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)
    
    # Calculate DX
    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di)
    
    # Calculate ADX
    adx = dx.rolling(window=period).mean()
    
    return adx

def calculate_obv(df: pd.DataFrame) -> pd.Series:
    """
    On-Balance Volume
    
    Args:
        df: DataFrame with close and volume data
    
    Returns:
        OBV series
    """
    obv = (np.sign(df['close'].diff()) * df['volume']).fillna(0).cumsum()
    return obv

def calculate_vwap(df: pd.DataFrame) -> pd.Series:
    """
    Volume Weighted Average Price
    
    Args:
        df: DataFrame with OHLC and volume data
    
    Returns:
        VWAP series
    """
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    vwap = (typical_price * df['volume']).cumsum() / df['volume'].cumsum()
    return vwap

def calculate_cci(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """
    Commodity Channel Index
    
    Args:
        df: DataFrame with OHLC data
        period: CCI period
    
    Returns:
        CCI series
    """
    typical_price = (df['high'] + df['low'] + df['close']) / 3
    sma = typical_price.rolling(window=period).mean()
    mean_deviation = typical_price.rolling(window=period).apply(
        lambda x: np.abs(x - x.mean()).mean()
    )
    
    cci = (typical_price - sma) / (0.015 * mean_deviation)
    return cci

def calculate_williams_r(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Williams %R
    
    Args:
        df: DataFrame with OHLC data
        period: Williams %R period
    
    Returns:
        Williams %R series
    """
    highest_high = df['high'].rolling(window=period).max()
    lowest_low = df['low'].rolling(window=period).min()
    
    williams_r = -100 * (highest_high - df['close']) / (highest_high - lowest_low)
    return williams_r

def calculate_roc(df: pd.DataFrame, column: str = 'close', period: int = 12) -> pd.Series:
    """
    Rate of Change
    
    Args:
        df: DataFrame with price data
        column: Column to calculate ROC on
        period: ROC period
    
    Returns:
        ROC series
    """
    roc = ((df[column] - df[column].shift(period)) / df[column].shift(period)) * 100
    return roc

def calculate_momentum(df: pd.DataFrame, column: str = 'close', period: int = 10) -> pd.Series:
    """
    Momentum
    
    Args:
        df: DataFrame with price data
        column: Column to calculate momentum on
        period: Momentum period
    
    Returns:
        Momentum series
    """
    momentum = df[column].diff(period)
    return momentum

def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add all technical indicators to DataFrame
    
    Args:
        df: DataFrame with OHLCV data
    
    Returns:
        DataFrame with all indicators added
    """
    df = df.copy()
    
    # Moving Averages
    for period in [5, 10, 20, 50, 100, 200]:
        df[f'sma_{period}'] = calculate_sma(df, period=period)
        df[f'ema_{period}'] = calculate_ema(df, period=period)
    
    # RSI
    for period in [7, 14, 21]:
        df[f'rsi_{period}'] = calculate_rsi(df, period=period)
    
    # MACD
    macd, signal, hist = calculate_macd(df)
    df['macd'] = macd
    df['macd_signal'] = signal
    df['macd_histogram'] = hist
    
    # Bollinger Bands
    upper, middle, lower = calculate_bollinger_bands(df)
    df['bb_upper'] = upper
    df['bb_middle'] = middle
    df['bb_lower'] = lower
    df['bb_width'] = (upper - lower) / middle
    df['bb_position'] = (df['close'] - lower) / (upper - lower)
    
    # ATR
    for period in [7, 14, 21]:
        df[f'atr_{period}'] = calculate_atr(df, period=period)
    
    # Stochastic
    k, d = calculate_stochastic(df)
    df['stoch_k'] = k
    df['stoch_d'] = d
    
    # ADX
    df['adx_14'] = calculate_adx(df, period=14)
    
    # Volume Indicators
    df['obv'] = calculate_obv(df)
    df['vwap'] = calculate_vwap(df)
    
    # CCI
    df['cci_20'] = calculate_cci(df, period=20)
    
    # Williams %R
    df['williams_r_14'] = calculate_williams_r(df, period=14)
    
    # ROC
    for period in [5, 10, 20]:
        df[f'roc_{period}'] = calculate_roc(df, period=period)
    
    # Momentum
    for period in [5, 10, 20]:
        df[f'momentum_{period}'] = calculate_momentum(df, period=period)
    
    return df

if __name__ == "__main__":
    # Test indicators
    print("✓ Technical indicators library loaded")
    print("Available indicators:")
    indicators = [
        "SMA", "EMA", "RSI", "MACD", "Bollinger Bands",
        "ATR", "Stochastic", "ADX", "OBV", "VWAP",
        "CCI", "Williams %R", "ROC", "Momentum"
    ]
    for ind in indicators:
        print(f"  - {ind}")
