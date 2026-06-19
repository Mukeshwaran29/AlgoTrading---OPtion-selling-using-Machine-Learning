# ML Option Selling Platform

**ML-Assisted Defined-Risk Option Selling Platform for NIFTY/Nifty 50**

A production-grade research and trading platform for machine-learning-assisted option selling on NIFTY/Nifty 50. Supports backtesting, paper trading, and live trading via Zerodha Kite Connect with strict defined-risk structures.

## Features

### 📊 Backtesting Engine
- Parameterized backtesting for credit spreads and iron condors
- Realistic fills, slippage, and commission modeling
- Comprehensive performance metrics (CAGR, Sharpe, Sortino, Drawdown)
- Walk-forward validation support

### 🤖 ML Layer
- XGBoost and Logistic Regression classifiers
- Probability calibration and confidence scoring
- Time-series aware cross-validation
- Feature importance analysis
- Model registry and versioning

### 📡 Live Trading
- **Defined-risk structures only** (bull put spreads, bear call spreads, iron condors)
- Naked option selling disabled by default
- Kite Connect integration
- Paper trading mode for testing
- Kill switch for emergency stops

### 📈 Advanced Features
- **Volume Profile**: POC, VAH, VAL computation
- **Gamma Exposure**: Per-strike GEX, gamma walls, flip detection
- **CVD**: Cumulative Volume Delta, divergence detection
- **Regime Detection**: Bullish/bearish/range-bound classification

### 🖥️ Dashboard
- Streamlit-based multi-page dashboard
- Client-friendly reporting with DeepSeek LLM summaries
- Real-time signals and positions view
- Model insights and feature importance

## Architecture

```
AlgoTrading/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── config.py             # Centralized configuration
│   ├── api/                  # REST API routes
│   ├── core/                 # Enums, metrics, utilities
│   ├── data/                 # Data ingestion & storage
│   ├── db/                   # Database models & sessions
│   ├── features/             # Feature engineering
│   ├── models/               # ML training & inference
│   ├── strategy/             # Strategy engine
│   ├── risk/                 # Risk engine
│   ├── backtest/             # Backtesting engine
│   ├── execution/            # Broker integration
│   ├── llm/                  # DeepSeek integration
│   └── services/             # Business logic services
├── ui/
│   └── streamlit_app.py      # Streamlit dashboard
├── scripts/                  # Run scripts
├── tests/                    # Test suite
├── data/                     # Data storage
├── models/                   # Trained models
└── .env.example              # Environment template
```

## Quick Start

### 1. Setup Environment

```bash
# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials
```

### 2. Generate Sample Data

```bash
python scripts/generate_data.py
```

### 3. Train Model

```bash
python scripts/train_model.py
```

### 4. Run Backtest

```bash
python scripts/run_backtest.py
```

### 5. Launch Dashboard

```bash
streamlit run ui/streamlit_app.py
```

### 6. Start API Server

```bash
uvicorn app.main:app --reload --port 8000
```

## Strategy Principles

- **Defined-risk structures only** by default
- Supported: Bull Put Spreads, Bear Call Spreads, Iron Condors
- Naked option selling is **disabled by default**
- Every trade must have **known maximum loss**
- **Strict margin and risk controls** at all levels

## Risk Controls

### Position-Level
- Max risk per trade
- Spread width limits
- Minimum liquidity thresholds
- Bid-ask spread checks

### Portfolio-Level
- Max margin utilization
- Max concurrent positions
- Daily/weekly loss limits
- Max drawdown threshold

### Safety
- Pre-trade margin checks
- Kill switch
- Emergency flatten
- Duplicate order prevention

## Configuration

Key settings in `.env`:

| Variable | Description |
|----------|-------------|
| `KITE_API_KEY` | Zerodha Kite Connect API key |
| `DEEPSEEK_API_KEY` | DeepSeek LLM API key |
| `INITIAL_CAPITAL` | Starting capital for backtests |
| `MAX_MARGIN_UTILIZATION_PCT` | Max margin usage |
| `MIN_PROBABILITY_THRESHOLD` | ML confidence threshold |
| `LIVE_MODE` | Toggle live trading |

## Tech Stack

- **Backend**: Python, FastAPI, SQLAlchemy
- **Frontend**: Streamlit, Plotly
- **ML**: XGBoost, scikit-learn
- **Broker**: Kite Connect (Zerodha)
- **LLM**: DeepSeek API
- **Database**: PostgreSQL / SQLite
- **Task Scheduling**: APScheduler

## License

Proprietary - For authorized use only.
