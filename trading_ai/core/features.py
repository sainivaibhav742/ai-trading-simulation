"""
Feature Engineering Pipeline
"""
import pandas as pd
import numpy as np
from typing import List, Optional
from datetime import datetime

from trading_ai.utils.config import PROCESSED_DATA_PATH, FEATURE_WINDOWS
from trading_ai.utils.logger import get_logger
from trading_ai.utils.helpers import save_parquet, load_parquet, save_json
from trading_ai.utils.indicators import add_all_indicators
from trading_ai.core.ingestion import load_data

logger = get_logger(__name__)


def add_basic_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add basic price-based features
    
    Args:
        df: DataFrame with OHLCV data
    
    Returns:
        DataFrame with basic features added
    """
    logger.info("Adding basic features...")
    df = df.copy()
    
    # Returns
    for period in [1, 5, 10, 20]:
        df[f'return_{period}d'] = df['close'].pct_change(period)
        df[f'log_return_{period}d'] = np.log(df['close'] / df['close'].shift(period))
    
    # Price momentum
    for period in [5, 10, 20, 50]:
        df[f'momentum_{period}d'] = df['close'] - df['close'].shift(period)
    
    # High-Low range
    df['hl_range'] = (df['high'] - df['low']) / df['close']
    df['hl_range_pct'] = (df['high'] - df['low']) / df['low'] * 100
    
    # Close-Open gap
    df['co_gap'] = (df['close'] - df['open']) / df['open']
    df['co_gap_pct'] = (df['close'] - df['open']) / df['open'] * 100
    
    # Intraday position
    df['intraday_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])
    
    # Volume change
    df['volume_change'] = df['volume'].pct_change()
    df['volume_ma_ratio'] = df['volume'] / df['volume'].rolling(window=20).mean()
    
    logger.info(f"Added {sum(1 for col in df.columns if col not in ['open', 'high', 'low', 'close', 'volume', 'datetime'])} basic features")
    return df


def add_rolling_features(df: pd.DataFrame, windows: Optional[List[int]] = None) -> pd.DataFrame:
    """
    Add rolling window statistics
    
    Args:
        df: DataFrame with price data
        windows: List of window sizes (default: [5, 10, 20, 50])
    
    Returns:
        DataFrame with rolling features added
    """
    logger.info("Adding rolling features...")
    df = df.copy()
    
    if windows is None:
        windows = [5, 10, 20, 50]
    
    for window in windows:
        # Rolling mean
        df[f'close_mean_{window}'] = df['close'].rolling(window=window).mean()
        
        # Rolling std
        df[f'close_std_{window}'] = df['close'].rolling(window=window).std()
        
        # Rolling min/max
        df[f'close_min_{window}'] = df['close'].rolling(window=window).min()
        df[f'close_max_{window}'] = df['close'].rolling(window=window).max()
        
        # Distance from mean
        df[f'distance_from_mean_{window}'] = (
            df['close'] - df[f'close_mean_{window}']
        ) / df[f'close_mean_{window}']
        
        # Position in range
        df[f'position_in_range_{window}'] = (
            (df['close'] - df[f'close_min_{window}']) /
            (df[f'close_max_{window}'] - df[f'close_min_{window}'])
        )
    
    logger.info(f"Added rolling features for {len(windows)} windows")
    return df


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add time-based features
    
    Args:
        df: DataFrame with datetime index or column
    
    Returns:
        DataFrame with time features added
    """
    logger.info("Adding time features...")
    df = df.copy()
    
    # Ensure datetime column exists
    if 'datetime' not in df.columns:
        if isinstance(df.index, pd.DatetimeIndex):
            df['datetime'] = df.index
        else:
            logger.warning("No datetime column or index found")
            return df
    
    # Convert to datetime if needed
    if not pd.api.types.is_datetime64_any_dtype(df['datetime']):
        df['datetime'] = pd.to_datetime(df['datetime'])
    
    # Extract time features
    df['hour'] = df['datetime'].dt.hour
    df['day_of_week'] = df['datetime'].dt.dayofweek  # Monday=0, Sunday=6
    df['day_of_month'] = df['datetime'].dt.day
    df['week_of_year'] = df['datetime'].dt.isocalendar().week
    df['month'] = df['datetime'].dt.month
    df['quarter'] = df['datetime'].dt.quarter
    df['year'] = df['datetime'].dt.year
    
    # Is weekend
    df['is_weekend'] = (df['day_of_week'] >= 5).astype(int)
    
    # Is month start/end
    df['is_month_start'] = df['datetime'].dt.is_month_start.astype(int)
    df['is_month_end'] = df['datetime'].dt.is_month_end.astype(int)
    
    # Is quarter start/end
    df['is_quarter_start'] = df['datetime'].dt.is_quarter_start.astype(int)
    df['is_quarter_end'] = df['datetime'].dt.is_quarter_end.astype(int)
    
    logger.info("Added time features")
    return df


def add_lag_features(df: pd.DataFrame, columns: List[str], lags: List[int]) -> pd.DataFrame:
    """
    Add lagged features
    
    Args:
        df: DataFrame
        columns: List of columns to lag
        lags: List of lag periods
    
    Returns:
        DataFrame with lag features added
    """
    logger.info(f"Adding lag features for {len(columns)} columns...")
    df = df.copy()
    
    for col in columns:
        if col in df.columns:
            for lag in lags:
                df[f'{col}_lag_{lag}'] = df[col].shift(lag)
    
    return df


def calculate_feature_correlation(df: pd.DataFrame, threshold: float = 0.95) -> pd.DataFrame:
    """
    Calculate feature correlation and identify highly correlated pairs
    
    Args:
        df: DataFrame with features
        threshold: Correlation threshold
    
    Returns:
        DataFrame with highly correlated feature pairs
    """
    # Select only numeric columns
    numeric_df = df.select_dtypes(include=[np.number])
    
    # Calculate correlation matrix
    corr_matrix = numeric_df.corr().abs()
    
    # Find highly correlated pairs
    high_corr_pairs = []
    for i in range(len(corr_matrix.columns)):
        for j in range(i + 1, len(corr_matrix.columns)):
            if corr_matrix.iloc[i, j] > threshold:
                high_corr_pairs.append({
                    'feature1': corr_matrix.columns[i],
                    'feature2': corr_matrix.columns[j],
                    'correlation': corr_matrix.iloc[i, j]
                })
    
    return pd.DataFrame(high_corr_pairs)


def create_feature_matrix(
    symbol: str,
    include_technical: bool = True,
    include_time: bool = True,
    include_rolling: bool = True
) -> Optional[pd.DataFrame]:
    """
    Create complete feature matrix for a symbol
    
    Args:
        symbol: Trading symbol
        include_technical: Include technical indicators
        include_time: Include time features
        include_rolling: Include rolling statistics
    
    Returns:
        DataFrame with all features or None if failed
    """
    logger.info(f"Creating feature matrix for {symbol}...")
    
    # Load raw data
    df = load_data(symbol, data_type='raw')
    
    if df is None:
        logger.error(f"Failed to load data for {symbol}")
        return None
    
    # Add basic features
    df = add_basic_features(df)
    
    # Add technical indicators
    if include_technical:
        df = add_all_indicators(df)
    
    # Add rolling features
    if include_rolling:
        df = add_rolling_features(df)
    
    # Add time features
    if include_time:
        df = add_time_features(df)
    
    # Drop rows with NaN (from rolling windows and indicators)
    initial_rows = len(df)
    df = df.dropna()
    dropped_rows = initial_rows - len(df)
    logger.info(f"Dropped {dropped_rows} rows with NaN values ({(dropped_rows/initial_rows)*100:.1f}%)")
    
    # Save feature matrix
    filename = f"{symbol}_features.parquet"
    filepath = PROCESSED_DATA_PATH / filename
    
    if save_parquet(df, filepath):
        # Save metadata
        metadata = {
            'symbol': symbol,
            'rows': len(df),
            'columns': len(df.columns),
            'feature_names': list(df.columns),
            'date_range': {
                'start': str(df['datetime'].min()),
                'end': str(df['datetime'].max())
            },
            'created_at': datetime.now().isoformat()
        }
        
        metadata_file = PROCESSED_DATA_PATH / f"{symbol}_features_metadata.json"
        save_json(metadata, metadata_file)
        
        logger.info(f"Saved feature matrix: {len(df)} rows, {len(df.columns)} features")
    
    return df


def load_feature_matrix(symbol: str) -> Optional[pd.DataFrame]:
    """
    Load saved feature matrix
    
    Args:
        symbol: Trading symbol
    
    Returns:
        DataFrame with features or None
    """
    filename = f"{symbol}_features.parquet"
    filepath = PROCESSED_DATA_PATH / filename
    
    df = load_parquet(filepath)
    if df is not None:
        logger.info(f"Loaded feature matrix for {symbol}: {len(df)} rows, {len(df.columns)} features")
    
    return df


def get_feature_list(category: Optional[str] = None) -> List[str]:
    """
    Get list of available features by category
    
    Args:
        category: Feature category (momentum, trend, volatility, volume, time, basic)
    
    Returns:
        List of feature names
    """
    features = {
        'momentum': [
            'rsi_7', 'rsi_14', 'rsi_21',
            'momentum_5d', 'momentum_10d', 'momentum_20d',
            'roc_5', 'roc_10', 'roc_20',
            'stoch_k', 'stoch_d', 'williams_r_14', 'cci_20'
        ],
        'trend': [
            'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_100', 'sma_200',
            'ema_5', 'ema_10', 'ema_20', 'ema_50', 'ema_100', 'ema_200',
            'macd', 'macd_signal', 'macd_histogram', 'adx_14'
        ],
        'volatility': [
            'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_position',
            'atr_7', 'atr_14', 'atr_21',
            'close_std_5', 'close_std_10', 'close_std_20', 'close_std_50'
        ],
        'volume': [
            'volume', 'volume_change', 'volume_ma_ratio',
            'obv', 'vwap'
        ],
        'time': [
            'hour', 'day_of_week', 'day_of_month', 'week_of_year',
            'month', 'quarter', 'year',
            'is_weekend', 'is_month_start', 'is_month_end',
            'is_quarter_start', 'is_quarter_end'
        ],
        'basic': [
            'return_1d', 'return_5d', 'return_10d', 'return_20d',
            'log_return_1d', 'log_return_5d', 'log_return_10d', 'log_return_20d',
            'hl_range', 'hl_range_pct', 'co_gap', 'co_gap_pct',
            'intraday_position'
        ]
    }
    
    if category is None:
        # Return all features
        all_features = []
        for feat_list in features.values():
            all_features.extend(feat_list)
        return all_features
    elif category in features:
        return features[category]
    else:
        logger.warning(f"Unknown category: {category}")
        return []


if __name__ == "__main__":
    # Test feature engineering
    print("Testing feature engineering...")
    
    # List available feature categories
    categories = ['momentum', 'trend', 'volatility', 'volume', 'time', 'basic']
    print("\nAvailable feature categories:")
    for cat in categories:
        features = get_feature_list(cat)
        print(f"  {cat.capitalize()}: {len(features)} features")
    
    print("\n✓ Feature engineering module loaded")
