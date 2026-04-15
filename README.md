# hybrid-ea

Modular Python trading system for MetaTrader 5 with regime detection, trend and range strategies, a risk engine, an MT5 execution adapter, and event-driven backtesting.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Components

- `config/`: strategy, symbol, and risk configuration
- `src/regime/`: TREND, RANGE, and NO_TRADE classification
- `src/strategies/`: trend pullback and range reversion logic
- `src/risk/`: fixed-fractional sizing, kill switches, drawdown-based risk reduction
- `src/execution/`: MT5 adapter, order models, stop/TP helpers
- `src/backtest.py`: event-driven backtest with spread, slippage, and commissions
- `src/walkforward.py`: rolling walk-forward evaluation
- `src/reporting/`: metrics and output plots
- `tests/`: unit tests

## Run

```bash
python src/main.py
python src/backtest.py
python src/walkforward.py
pytest
```

## MT5 usage

- The repo runs without broker credentials by default using generated sample data.
- To use live terminal data, install the `MetaTrader5` Python package in an environment where MT5 is supported and call `MT5ExecutionAdapter.get_market_data(...)`.
- If you want backtests to use exported or collected data, set `config/default.yaml -> backtest.data_file` to a CSV path relative to the repo root.

## Metrics

- win rate
- expectancy
- max drawdown
- profit factor
- Sharpe-like daily metric
- by-regime performance
