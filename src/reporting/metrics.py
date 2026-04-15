from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd

from models import FillEvent


def compute_performance(
    equity_curve: pd.DataFrame,
    fills: list[FillEvent],
    initial_equity: float,
) -> dict[str, float | dict[str, dict[str, float]]]:
    equity = equity_curve["equity"]
    running_peak = equity.cummax()
    drawdown = (equity - running_peak) / running_peak.replace(0.0, np.nan)

    closed_trade_fills = [fill for fill in fills if fill.action in {"stop", "tp1", "tp2", "close"} and fill.pnl != 0.0]
    trade_pnls = [fill.pnl for fill in closed_trade_fills]
    wins = [pnl for pnl in trade_pnls if pnl > 0.0]
    losses = [pnl for pnl in trade_pnls if pnl < 0.0]
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    profit_factor = gross_profit / gross_loss if gross_loss else float("inf")
    expectancy = float(np.mean(trade_pnls)) if trade_pnls else 0.0
    win_rate = (len(wins) / len(trade_pnls)) * 100.0 if trade_pnls else 0.0

    daily = equity_curve.set_index("timestamp")["equity"].resample("1D").last().dropna()
    daily_returns = daily.pct_change().dropna()
    sharpe_like = 0.0
    if not daily_returns.empty and daily_returns.std() > 0:
        sharpe_like = float((daily_returns.mean() / daily_returns.std()) * np.sqrt(252))

    by_regime: dict[str, dict[str, float]] = defaultdict(lambda: {"trades": 0.0, "pnl": 0.0, "win_rate_pct": 0.0})
    wins_by_regime: dict[str, int] = defaultdict(int)
    for fill in closed_trade_fills:
        key = fill.regime.value
        by_regime[key]["trades"] += 1.0
        by_regime[key]["pnl"] += fill.pnl
        if fill.pnl > 0:
            wins_by_regime[key] += 1
    for regime, stats in by_regime.items():
        trades = int(stats["trades"])
        stats["win_rate_pct"] = (wins_by_regime[regime] / trades) * 100.0 if trades else 0.0

    return {
        "final_equity": float(equity.iloc[-1]),
        "return_pct": ((float(equity.iloc[-1]) / initial_equity) - 1.0) * 100.0,
        "max_drawdown_pct": float(drawdown.min()) * 100.0,
        "win_rate_pct": win_rate,
        "expectancy": expectancy,
        "profit_factor": profit_factor,
        "sharpe_like_daily": sharpe_like,
        "by_regime": dict(by_regime),
    }
