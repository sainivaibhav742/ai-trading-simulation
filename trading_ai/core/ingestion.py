"""
Data Ingestion Module - Historical Data Fetcher
"""
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Union
import time

from trading_ai.utils.config import (
    RAW_DATA_PATH, DEFAULT_START_DATE, DEFAULT_INTERVAL
)
from trading_ai.utils.logger import get_logger
from trading_ai.utils.helpers import save_parquet, load_parquet, save_json, validate_ohlcv

logger = get_logger(__name__)


class DataFetcher:
    """Fetch historical market data from various sources"""
    
    def __init__(self, source: str = "yfinance"):
        """
        Initialize data fetcher
        
        Args:
            source: Data source ('yfinance', 'alpaca', 'binance')
        """
        self.source = source
        logger.info(f"DataFetcher initialized with source: {source}")
    
    def fetch_yahoo(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d"
    ) -> Optional[pd.DataFrame]:
        """
        Fetch data from Yahoo Finance
        
        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            interval: Data interval (1m, 5m, 15m, 1h, 1d, 1wk, 1mo)
        
        Returns:
            DataFrame with OHLCV data or None if failed
        """
        try:
            logger.info(f"Fetching {symbol} from Yahoo Finance: {start_date} to {end_date}, interval={interval}")
            
            ticker = yf.Ticker(symbol)
            df = ticker.history(
                start=start_date,
                end=end_date,
                interval=interval,
                auto_adjust=True
            )
            
            if df.empty:
                logger.warning(f"No data returned for {symbol}")
                return None
            
            # Standardize column names
            df.columns = df.columns.str.lower()
            df.index.name = 'datetime'
            
            # Reset index to make datetime a column
            df = df.reset_index()
            
            logger.info(f"Successfully fetched {len(df)} rows for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch {symbol} from Yahoo Finance: {e}")
            return None
    
    def fetch_historical_data(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        interval: str = "1d"
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical data (main interface)
        
        Args:
            symbol: Trading symbol
            start_date: Start date (defaults to DEFAULT_START_DATE)
            end_date: End date (defaults to today)
            interval: Data interval
        
        Returns:
            DataFrame with OHLCV data
        """
        # Set defaults
        if start_date is None:
            start_date = DEFAULT_START_DATE
        
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
        
        # Route to appropriate fetcher
        if self.source == "yfinance":
            df = self.fetch_yahoo(symbol, start_date, end_date, interval)
        else:
            logger.error(f"Unsupported data source: {self.source}")
            return None
        
        return df
    
    def fetch_with_retry(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        max_retries: int = 3
    ) -> Optional[pd.DataFrame]:
        """
        Fetch data with retry logic
        
        Args:
            symbol: Trading symbol
            start_date: Start date
            end_date: End date
            interval: Data interval
            max_retries: Maximum number of retries
        
        Returns:
            DataFrame or None
        """
        for attempt in range(max_retries):
            try:
                df = self.fetch_historical_data(symbol, start_date, end_date, interval)
                if df is not None and not df.empty:
                    return df
                
                logger.warning(f"Attempt {attempt + 1}/{max_retries} failed for {symbol}")
                time.sleep(2 ** attempt)  # Exponential backoff
                
            except Exception as e:
                logger.error(f"Attempt {attempt + 1}/{max_retries} error: {e}")
                time.sleep(2 ** attempt)
        
        logger.error(f"Failed to fetch {symbol} after {max_retries} attempts")
        return None


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and validate OHLCV data
    
    Args:
        df: Raw OHLCV DataFrame
    
    Returns:
        Cleaned DataFrame
    """
    logger.info(f"Cleaning data: {len(df)} rows")
    
    # Make a copy
    df = df.copy()
    
    # Standardize column names
    df.columns = df.columns.str.lower()
    
    # Remove duplicates
    initial_rows = len(df)
    df = df.drop_duplicates()
    if len(df) < initial_rows:
        logger.info(f"Removed {initial_rows - len(df)} duplicate rows")
    
    # Sort by datetime
    if 'datetime' in df.columns:
        df = df.sort_values('datetime').reset_index(drop=True)
    
    # Handle missing values
    required_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in required_cols:
        if col in df.columns:
            # Forward fill then backward fill
            df[col] = df[col].fillna(method='ffill').fillna(method='bfill')
    
    # Remove rows where all OHLC values are NaN
    df = df.dropna(subset=['open', 'high', 'low', 'close'], how='all')
    
    # Validate data
    valid, issues = validate_ohlcv(df)
    if not valid:
        logger.warning(f"Data validation issues: {issues}")
    
    # Add derived columns
    df['returns'] = df['close'].pct_change()
    df['log_returns'] = pd.Series(index=df.index, dtype=float)
    df.loc[df['close'] > 0, 'log_returns'] = (df.loc[df['close'] > 0, 'close'] / df.loc[df['close'] > 0, 'close'].shift(1)).apply(lambda x: pd.NA if pd.isna(x) or x <= 0 else pd.np.log(x) if hasattr(pd, 'np') else __import__('numpy').log(x))
    
    logger.info(f"Cleaned data: {len(df)} rows remaining")
    return df


def save_data(
    df: pd.DataFrame,
    symbol: str,
    data_type: str = 'raw'
) -> bool:
    """
    Save data to parquet format
    
    Args:
        df: DataFrame to save
        symbol: Trading symbol
        data_type: Type of data ('raw' or 'processed')
    
    Returns:
        Success status
    """
    try:
        # Create filename
        filename = f"{symbol}_{data_type}.parquet"
        filepath = RAW_DATA_PATH / filename
        
        # Save data
        success = save_parquet(df, filepath)
        
        if success:
            # Save metadata
            metadata = {
                'symbol': symbol,
                'data_type': data_type,
                'rows': len(df),
                'columns': list(df.columns),
                'date_range': {
                    'start': str(df['datetime'].min()) if 'datetime' in df.columns else None,
                    'end': str(df['datetime'].max()) if 'datetime' in df.columns else None
                },
                'saved_at': datetime.now().isoformat()
            }
            
            metadata_file = RAW_DATA_PATH / f"{symbol}_{data_type}_metadata.json"
            save_json(metadata, metadata_file)
        
        return success
        
    except Exception as e:
        logger.error(f"Failed to save data for {symbol}: {e}")
        return False


def load_data(
    symbol: str,
    data_type: str = 'raw'
) -> Optional[pd.DataFrame]:
    """
    Load data from parquet format
    
    Args:
        symbol: Trading symbol
        data_type: Type of data ('raw' or 'processed')
    
    Returns:
        DataFrame or None
    """
    try:
        filename = f"{symbol}_{data_type}.parquet"
        filepath = RAW_DATA_PATH / filename
        
        df = load_parquet(filepath)
        return df
        
    except Exception as e:
        logger.error(f"Failed to load data for {symbol}: {e}")
        return None


def fetch_and_save(
    symbol: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    interval: str = "1d",
    source: str = "yfinance"
) -> tuple[bool, Optional[pd.DataFrame]]:
    """
    Convenience function to fetch, clean, and save data
    
    Args:
        symbol: Trading symbol
        start_date: Start date
        end_date: End date
        interval: Data interval
        source: Data source
    
    Returns:
        (success, dataframe)
    """
    fetcher = DataFetcher(source=source)
    
    # Fetch data
    df = fetcher.fetch_with_retry(symbol, start_date or DEFAULT_START_DATE, 
                                   end_date or datetime.now().strftime('%Y-%m-%d'),
                                   interval)
    
    if df is None or df.empty:
        logger.error(f"Failed to fetch data for {symbol}")
        return False, None
    
    # Clean data
    df = clean_data(df)
    
    # Save data
    success = save_data(df, symbol, data_type='raw')
    
    return success, df


if __name__ == "__main__":
    # Test data fetching
    print("Testing data fetching...")
    success, df = fetch_and_save("AAPL", start_date="2023-01-01", end_date="2023-12-31")
    
    if success:
        print(f"✓ Successfully fetched and saved data")
        print(f"Shape: {df.shape}")
        print(f"\nFirst few rows:")
        print(df.head())
    else:
        print("✗ Failed to fetch data")
