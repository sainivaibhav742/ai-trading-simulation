# 🤖 AI Trading System

> An advanced AI-powered trading platform with real-time signals, ML predictions, and comprehensive backtesting

## 📊 Overview

This is a complete algorithmic trading system built with Python and Streamlit, featuring:

- **Historical Data Ingestion** - Multi-source data fetching (Yahoo Finance, Alpaca, Binance)
- **Feature Engineering** - 50+ technical indicators and custom features
- **Vectorized Backtesting** - Lightning-fast strategy testing
- **Machine Learning Models** - LightGBM/XGBoost for price prediction
- **Live Trading Signals** - Real-time signal generation and paper trading
- **Interactive Dashboard** - Beautiful Streamlit UI for monitoring and control

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- pip package manager
- Virtual environment (recommended)

### Installation

1. **Clone the repository**
```bash
git clone <your-repo-url>
cd sp
```

2. **Create and activate virtual environment**
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
```bash
# Copy example file
cp .env.example .env

# Edit .env with your API keys
notepad .env  # Windows
nano .env     # Linux/Mac
```

5. **Launch the application**
```bash
streamlit run trading_ai/ui/Home.py
```

The app will open in your browser at `http://localhost:8501`

## 📁 Project Structure

```
trading_ai/
├── data/                  # Data storage
│   ├── raw/              # Raw OHLCV data
│   ├── processed/        # Processed features
│   └── models/           # Trained ML models
├── core/                 # Core logic
│   ├── ingestion.py     # Data fetching
│   ├── features.py      # Feature engineering
│   ├── backtester.py    # Backtesting engine
│   ├── strategy.py      # Trading strategies
│   ├── ml_model.py      # ML training/prediction
│   └── live.py          # Live trading
├── utils/               # Utilities
│   ├── config.py        # Configuration
│   ├── logger.py        # Logging
│   ├── helpers.py       # Helper functions
│   ├── indicators.py    # Technical indicators
│   └── plotting.py      # Visualization
├── ui/                  # Streamlit pages
│   ├── Home.py          # Homepage
│   ├── Data_Explorer.py
│   ├── Feature_Viewer.py
│   ├── Backtest.py
│   ├── ML_Training.py
│   ├── ML_Strategy_Backtest.py
│   └── Live_Trading.py
├── tests/               # Unit tests
└── logs/                # Application logs
```

## 🎯 Features

### 1. Data Management
- Multi-source data ingestion (stocks, crypto)
- Automated data cleaning and validation
- Efficient Parquet storage
- Historical data explorer

### 2. Feature Engineering
- 50+ technical indicators (RSI, MACD, Bollinger Bands, etc.)
- Custom feature creation
- Multi-timeframe analysis
- Feature correlation and importance analysis

### 3. Backtesting
- Vectorized backtesting engine (no loops!)
- Multiple strategy types (rule-based, ML-based)
- Comprehensive metrics (Sharpe, Sortino, Max Drawdown, etc.)
- Transaction costs and slippage simulation
- Parameter optimization

### 4. Machine Learning
- Classification and regression models
- LightGBM, XGBoost support
- Automated hyperparameter tuning (Optuna)
- SHAP interpretability
- Walk-forward testing
- Model versioning

### 5. Live Trading
- Real-time data streaming
- Live signal generation
- Paper trading simulation
- Portfolio management
- Risk management (stop-loss, position sizing)
- Alert notifications

### 6. Interactive Dashboard
- Real-time charts and visualizations
- Strategy performance monitoring
- Portfolio analytics
- Signal history
- Trade log

## 📈 Usage Examples

### Data Download
```python
from trading_ai.core.ingestion import fetch_historical_data

# Fetch historical data
df = fetch_historical_data(
    symbol="AAPL",
    start_date="2020-01-01",
    end_date="2023-12-31",
    interval="1d"
)
```

### Feature Engineering
```python
from trading_ai.core.features import create_feature_matrix

# Generate features
features_df = create_feature_matrix("AAPL")
```

### Backtesting
```python
from trading_ai.core.backtester import Backtester
from trading_ai.core.strategy import SMAStrategy

# Run backtest
backtester = Backtester(
    symbol="AAPL",
    initial_capital=100000,
    commission=0.001
)

results = backtester.run_backtest(
    strategy=SMAStrategy,
    params={"fast_period": 20, "slow_period": 50}
)

print(results.metrics)
```

### ML Model Training
```python
from trading_ai.core.ml_model import MLModel

# Train model
model = MLModel(model_type="lightgbm")
model.train(symbol="AAPL", features=feature_list)
model.save("models/aapl_model.pkl")
```

## ⚙️ Configuration

Edit `trading_ai/utils/config.py` or `.env` file to customize:

- **Symbols**: List of trading symbols
- **Data Sources**: Choose between Yahoo Finance, Alpaca, Binance
- **Trading Parameters**: Commission, slippage, initial capital
- **ML Hyperparameters**: Model settings
- **Risk Management**: Position sizing, stop-loss levels

## 🧪 Testing

Run unit tests:
```bash
pytest tests/
```

With coverage:
```bash
pytest --cov=trading_ai tests/
```

## 📊 Performance Metrics

The system tracks comprehensive metrics:

- **Returns**: Total return, CAGR, monthly/yearly returns
- **Risk**: Sharpe ratio, Sortino ratio, max drawdown, volatility
- **Trade Stats**: Win rate, profit factor, avg win/loss
- **ML Metrics**: Accuracy, precision, recall, F1-score, AUC

## 🔐 Security

- Never commit `.env` file with real API keys
- Use environment variables for sensitive data
- Enable 2FA on trading accounts
- Start with paper trading only
- Implement strict risk management

## ⚠️ Disclaimer

**This software is for educational and research purposes only.**

- Not financial advice
- Trading involves significant risk
- Past performance doesn't guarantee future results
- Test thoroughly with paper trading before using real money
- Use at your own risk

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details

## 📞 Support

- **Issues**: [GitHub Issues](your-repo-url/issues)
- **Discussions**: [GitHub Discussions](your-repo-url/discussions)
- **Email**: your-email@example.com

## 🗺️ Roadmap

- [ ] Options trading support
- [ ] Portfolio optimization
- [ ] Sentiment analysis integration
- [ ] Deep learning models (LSTM, Transformers)
- [ ] Multi-asset support
- [ ] Mobile app
- [ ] Cloud deployment

## 🙏 Acknowledgments

- [Streamlit](https://streamlit.io) - Amazing Python web framework
- [LightGBM](https://lightgbm.readthedocs.io) - Fast ML library
- [Plotly](https://plotly.com) - Interactive charts
- [yfinance](https://github.com/ranaroussi/yfinance) - Yahoo Finance data

---

**Built with ❤️ by [Your Name]**

*Last Updated: December 2, 2025*
