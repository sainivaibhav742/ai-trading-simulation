"""
Helper Utilities
"""
import pickle
import json
from pathlib import Path
from typing import Any, Union, List
from datetime import datetime, timedelta
import pandas as pd

from .logger import get_logger

logger = get_logger(__name__)

# ============================================================================
# File I/O Utilities
# ============================================================================

def save_parquet(df: pd.DataFrame, filepath: Union[str, Path]) -> bool:
    """
    Save DataFrame to Parquet format
    
    Args:
        df: DataFrame to save
        filepath: Path to save file
    
    Returns:
        Success status
    """
    try:
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(filepath, engine='pyarrow', compression='snappy')
        logger.info(f"Saved parquet: {filepath} ({len(df)} rows)")
        return True
    except Exception as e:
        logger.error(f"Failed to save parquet: {e}")
        return False

def load_parquet(filepath: Union[str, Path]) -> pd.DataFrame:
    """
    Load DataFrame from Parquet format
    
    Args:
        filepath: Path to parquet file
    
    Returns:
        DataFrame or None if failed
    """
    try:
        filepath = Path(filepath)
        df = pd.read_parquet(filepath, engine='pyarrow')
        logger.info(f"Loaded parquet: {filepath} ({len(df)} rows)")
        return df
    except Exception as e:
        logger.error(f"Failed to load parquet: {e}")
        return None

def save_pickle(obj: Any, filepath: Union[str, Path]) -> bool:
    """
    Save object to pickle file
    
    Args:
        obj: Object to save
        filepath: Path to save file
    
    Returns:
        Success status
    """
    try:
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'wb') as f:
            pickle.dump(obj, f)
        logger.info(f"Saved pickle: {filepath}")
        return True
    except Exception as e:
        logger.error(f"Failed to save pickle: {e}")
        return False

def load_pickle(filepath: Union[str, Path]) -> Any:
    """
    Load object from pickle file
    
    Args:
        filepath: Path to pickle file
    
    Returns:
        Loaded object or None if failed
    """
    try:
        filepath = Path(filepath)
        with open(filepath, 'rb') as f:
            obj = pickle.load(f)
        logger.info(f"Loaded pickle: {filepath}")
        return obj
    except Exception as e:
        logger.error(f"Failed to load pickle: {e}")
        return None

def save_json(data: dict, filepath: Union[str, Path]) -> bool:
    """
    Save dictionary to JSON file
    
    Args:
        data: Dictionary to save
        filepath: Path to save file
    
    Returns:
        Success status
    """
    try:
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4, default=str)
        logger.info(f"Saved JSON: {filepath}")
        return True
    except Exception as e:
        logger.error(f"Failed to save JSON: {e}")
        return False

def load_json(filepath: Union[str, Path]) -> dict:
    """
    Load dictionary from JSON file
    
    Args:
        filepath: Path to JSON file
    
    Returns:
        Dictionary or None if failed
    """
    try:
        filepath = Path(filepath)
        with open(filepath, 'r') as f:
            data = json.load(f)
        logger.info(f"Loaded JSON: {filepath}")
        return data
    except Exception as e:
        logger.error(f"Failed to load JSON: {e}")
        return None

# ============================================================================
# Date/Time Utilities
# ============================================================================

def parse_date(date_str: str) -> datetime:
    """
    Parse date string to datetime object
    
    Args:
        date_str: Date string (YYYY-MM-DD or YYYY-MM-DD HH:MM:SS)
    
    Returns:
        Datetime object
    """
    try:
        if ' ' in date_str:
            return datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
        else:
            return datetime.strptime(date_str, '%Y-%m-%d')
    except Exception as e:
        logger.error(f"Failed to parse date: {e}")
        return None

def format_date(dt: datetime, include_time: bool = False) -> str:
    """
    Format datetime to string
    
    Args:
        dt: Datetime object
        include_time: Include time in output
    
    Returns:
        Formatted date string
    """
    if include_time:
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    else:
        return dt.strftime('%Y-%m-%d')

def get_trading_days(start_date: str, end_date: str) -> List[str]:
    """
    Get list of trading days between dates (excluding weekends)
    
    Args:
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
    
    Returns:
        List of trading day strings
    """
    start = parse_date(start_date)
    end = parse_date(end_date)
    
    days = []
    current = start
    while current <= end:
        if current.weekday() < 5:  # Monday = 0, Friday = 4
            days.append(format_date(current))
        current += timedelta(days=1)
    
    return days

# ============================================================================
# Data Validation Utilities
# ============================================================================

def validate_ohlcv(df: pd.DataFrame) -> tuple[bool, list]:
    """
    Validate OHLCV DataFrame
    
    Args:
        df: DataFrame with OHLCV columns
    
    Returns:
        (is_valid, list_of_issues)
    """
    issues = []
    
    # Check required columns
    required_cols = ['open', 'high', 'low', 'close', 'volume']
    missing_cols = [col for col in required_cols if col.lower() not in [c.lower() for c in df.columns]]
    if missing_cols:
        issues.append(f"Missing columns: {missing_cols}")
    
    if issues:
        return False, issues
    
    # Normalize column names
    df.columns = df.columns.str.lower()
    
    # Check for negative prices
    if (df[['open', 'high', 'low', 'close']] < 0).any().any():
        issues.append("Found negative prices")
    
    # Check high/low logic
    if (df['high'] < df['low']).any():
        issues.append("High is less than low in some rows")
    
    if (df['high'] < df['open']).any() or (df['high'] < df['close']).any():
        issues.append("High is less than open/close in some rows")
    
    if (df['low'] > df['open']).any() or (df['low'] > df['close']).any():
        issues.append("Low is greater than open/close in some rows")
    
    # Check for missing values
    null_counts = df[required_cols].isnull().sum()
    if null_counts.any():
        issues.append(f"Missing values: {null_counts[null_counts > 0].to_dict()}")
    
    return len(issues) == 0, issues

def check_file_exists(filepath: Union[str, Path]) -> bool:
    """Check if file exists"""
    return Path(filepath).exists()

def get_file_size(filepath: Union[str, Path]) -> int:
    """Get file size in bytes"""
    return Path(filepath).stat().st_size if check_file_exists(filepath) else 0

def format_bytes(bytes: int) -> str:
    """Format bytes to human-readable string"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes < 1024:
            return f"{bytes:.2f} {unit}"
        bytes /= 1024
    return f"{bytes:.2f} TB"

# ============================================================================
# Path Management
# ============================================================================

def ensure_dir(path: Union[str, Path]) -> Path:
    """
    Ensure directory exists, create if not
    
    Args:
        path: Directory path
    
    Returns:
        Path object
    """
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path

def list_files(directory: Union[str, Path], extension: str = None) -> List[Path]:
    """
    List files in directory
    
    Args:
        directory: Directory path
        extension: Filter by extension (e.g., '.parquet')
    
    Returns:
        List of file paths
    """
    directory = Path(directory)
    if not directory.exists():
        return []
    
    if extension:
        return list(directory.glob(f"*{extension}"))
    else:
        return [f for f in directory.iterdir() if f.is_file()]

if __name__ == "__main__":
    # Test helpers
    print("✓ Helper utilities loaded successfully")
