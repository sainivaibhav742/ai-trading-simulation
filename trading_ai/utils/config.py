"""
Configuration Management System
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base Directories
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data"
RAW_DATA_PATH = DATA_PATH / "raw"
PROCESSED_DATA_PATH = DATA_PATH / "processed"
MODELS_PATH = DATA_PATH / "models"
LOGS_PATH = BASE_DIR / "logs"

# Ensure directories exist
for path in [RAW_DATA_PATH, PROCESSED_DATA_PATH, MODELS_PATH, LOGS_PATH]:
    path.mkdir(parents=True, exist_ok=True)

# API Keys
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")

BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "")
BINANCE_SECRET_KEY = os.getenv("BINANCE_SECRET_KEY", "")

# Trading Configuration
SYMBOLS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA",
    "NVDA", "META", "SPY", "QQQ", "BTC-USD"
]

INITIAL_CAPITAL = float(os.getenv("INITIAL_CAPITAL", 100000))
COMMISSION_RATE = float(os.getenv("COMMISSION_RATE", 0.001))  # 0.1%
SLIPPAGE_RATE = float(os.getenv("SLIPPAGE_RATE", 0.0005))    # 0.05%

# Data Source Configuration
DATA_SOURCE = "yfinance"  # Options: 'yfinance', 'alpaca', 'binance'
DEFAULT_INTERVAL = "1d"    # Options: '1m', '5m', '15m', '1h', '1d'
DEFAULT_START_DATE = "2020-01-01"

# ML Configuration
ML_TRAIN_TEST_SPLIT = float(os.getenv("ML_TRAIN_TEST_SPLIT", 0.8))
ML_CV_FOLDS = int(os.getenv("ML_CV_FOLDS", 5))
ML_RANDOM_STATE = 42

# Feature Engineering
FEATURE_WINDOWS = {
    "fast": [5, 10, 20],
    "medium": [50, 100],
    "slow": [200]
}

# Backtesting Configuration
BACKTEST_INITIAL_CASH = 100000
BACKTEST_POSITION_SIZE = 0.1  # 10% of capital per trade

# Risk Management
MAX_POSITION_SIZE = 0.2       # Maximum 20% per position
STOP_LOSS_PCT = 0.02          # 2% stop loss
TAKE_PROFIT_PCT = 0.05        # 5% take profit
MAX_DRAWDOWN_LIMIT = 0.2      # 20% max drawdown

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = LOGS_PATH / "trading_system.log"

# Notification Settings
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Streamlit Configuration
STREAMLIT_THEME = "dark"
REFRESH_INTERVAL = 5  # seconds for live data

def get_config():
    """Return configuration as dictionary"""
    return {
        "base_dir": str(BASE_DIR),
        "data_path": str(DATA_PATH),
        "symbols": SYMBOLS,
        "initial_capital": INITIAL_CAPITAL,
        "commission_rate": COMMISSION_RATE,
        "slippage_rate": SLIPPAGE_RATE,
        "data_source": DATA_SOURCE,
    }

def validate_config():
    """Validate configuration settings"""
    issues = []
    
    if not SYMBOLS:
        issues.append("No symbols configured")
    
    if INITIAL_CAPITAL <= 0:
        issues.append("Initial capital must be positive")
    
    if COMMISSION_RATE < 0 or COMMISSION_RATE > 0.1:
        issues.append("Commission rate should be between 0 and 0.1")
    
    return len(issues) == 0, issues

if __name__ == "__main__":
    # Test configuration
    valid, issues = validate_config()
    if valid:
        print("✓ Configuration is valid")
        print(f"Base Directory: {BASE_DIR}")
        print(f"Symbols: {', '.join(SYMBOLS)}")
        print(f"Initial Capital: ${INITIAL_CAPITAL:,.2f}")
    else:
        print("✗ Configuration issues found:")
        for issue in issues:
            print(f"  - {issue}")
