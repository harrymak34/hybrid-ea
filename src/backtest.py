from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

import pandas as pd

from data.features import add_features
from data.loader import generate_sample_data, load_csv_data, load_yaml_configs
from execution.sltp import trail_stop
from models import Direction, FillEvent, Position, TradeIntent
from regime.detect import RegimeDetector
from reporting.metrics import compute_performance
from reporting.plots import plot_results
from risk.engine import RiskEngine
from strategies.range_reversion import RangeReversionStrategy
from strategies.trend_pullback import TrendPullbackStrategy


def _build_strategies(config: dict[str, Any]) -> list[object]:
    return [
        TrendPullbackStrategy(config),
        RangeReversionStrategy(config),
    ]


def _get_price_with_costs(base_price: float, direction: Direction, spread_points: float, slippage_points: float) -> float:
    spread_cost = spread_points / 10000.0
    slip_cost = slippage_points / 10000.0
    if direction is Direction.LONG:
        return base_price + spread_cost + slip_cost
    return base_price - spread_cost - slip_cost


def _close_partial(
    position: Position,
    timestamp: pd.Timestamp,
    price: float,
    quantity: float,
    action: str,
    commission_per_unit: float,
    slippage_points: float,
) -> FillEvent:
    signed_move = price - position.entry_price if position.direction is Direction.LONG else position.entry_price - price
    pnl = signed_move * quantity
    commission = quantity * commission_per_unit
    position.remaining_quantity -= quantity
    position.realized_pnl += pnl - commission
    position.commission_paid += commission
    return FillEvent(
        timestamp=timestamp.to_pydatetime(),
        symbol=position.symbol,
        strategy_name=position.strategy_name,
        regime=position.regime,
        direction=position.direction,
        action=action,
        price=price,
        quantity=quantity,
        pnl=pnl - commission,
        commission=commission,
        slippage=slippage_points,
        note="",
    )


def _handle_position_bar(
    row: pd.Series,
    position: Position,
    backtest_cfg: dict[str, Any],
) -> tuple[list[FillEvent], bool]:
    fills: list[FillEvent] = []
    commission_per_unit = float(backtest_cfg["commission_per_unit"])
    slippage = float(backtest_cfg["slippage_points"])
    latest_price = float(row["close"])

    if position.direction is Direction.LONG:
        if float(row["low"]) <= position.stop_loss:
            fills.append(
                _close_partial(
                    position,
                    row["timestamp"],
                    position.stop_loss,
                    position.remaining_quantity,
                    "stop",
                    commission_per_unit,
                    slippage,
                )
            )
            return fills, True

        if not position.partial_taken and float(row["high"]) >= position.take_profit_1:
            half = position.remaining_quantity / 2.0
            fills.append(
                _close_partial(
                    position,
                    row["timestamp"],
                    position.take_profit_1,
                    half,
                    "tp1",
                    commission_per_unit,
                    slippage,
                )
            )
            position.partial_taken = True

        if position.partial_taken and position.trail_mode != "none":
            position.stop_loss = trail_stop(position, float(row["high"]), float(row["low"]), float(row["atr"]))

        if position.take_profit_2 is not None and float(row["high"]) >= position.take_profit_2:
            fills.append(
                _close_partial(
                    position,
                    row["timestamp"],
                    position.take_profit_2,
                    position.remaining_quantity,
                    "tp2",
                    commission_per_unit,
                    slippage,
                )
            )
            return fills, True

    else:
        if float(row["high"]) >= position.stop_loss:
            fills.append(
                _close_partial(
                    position,
                    row["timestamp"],
                    position.stop_loss,
                    position.remaining_quantity,
                    "stop",
                    commission_per_unit,
                    slippage,
                )
            )
            return fills, True

        if not position.partial_taken and float(row["low"]) <= position.take_profit_1:
            half = position.remaining_quantity / 2.0
            fills.append(
                _close_partial(
                    position,
                    row["timestamp"],
                    position.take_profit_1,
                    half,
                    "tp1",
                    commission_per_unit,
                    slippage,
                )
            )
            position.partial_taken = True

        if position.partial_taken and position.trail_mode != "none":
            position.stop_loss = trail_stop(position, float(row["high"]), float(row["low"]), float(row["atr"]))

        if position.take_profit_2 is not None and float(row["low"]) <= position.take_profit_2:
            fills.append(
                _close_partial(
                    position,
                    row["timestamp"],
                    position.take_profit_2,
                    position.remaining_quantity,
                    "tp2",
                    commission_per_unit,
                    slippage,
                )
            )
            return fills, True

    if row["regime"].value == "NO_TRADE" and position.partial_taken:
        fills.append(
            _close_partial(
                position,
                row["timestamp"],
                latest_price,
                position.remaining_quantity,
                "close",
                commission_per_unit,
                slippage,
            )
        )
        return fills, True

    return fills, False


def run_backtest(project_root: Path, data: pd.DataFrame | None = None) -> dict[str, Any]:
    configs = load_yaml_configs(project_root / "config")
    default_cfg = configs["default"]
    risk_cfg = configs["risk"]["risk"]
    symbol_cfg = configs["symbols"]["symbols"][default_cfg["default_symbol"]]

    if data is None:
        data_path = default_cfg["backtest"].get("data_file")
        if data_path:
            frame = load_csv_data(project_root / data_path)
        else:
            frame = generate_sample_data(symbol=default_cfg["default_symbol"])
    else:
        frame = data.copy()

    frame = add_features(frame, default_cfg)
    frame["prev_close"] = frame["close"].shift(1).bfill()
    frame = RegimeDetector.from_config(default_cfg).annotate(frame)

    risk_engine = RiskEngine(risk_cfg, symbol_cfg)
    strategies = _build_strategies(default_cfg)
    backtest_cfg = default_cfg["backtest"]

    equity = float(default_cfg["initial_equity"])
    peak_equity = equity
    open_positions: list[Position] = []
    fills: list[FillEvent] = []
    equity_records: list[dict[str, Any]] = []

    for _, raw_row in frame.iterrows():
        row = raw_row.copy()

        for position in open_positions[:]:
            position_fills, should_close = _handle_position_bar(row, position, backtest_cfg)
            for fill in position_fills:
                equity += fill.pnl
                fills.append(fill)
            if should_close or position.remaining_quantity <= 0.0:
                risk_engine.on_trade_closed(position.realized_pnl)
                open_positions.remove(position)

        for strategy in strategies:
            intent = strategy.generate_intent(row)
            if intent is None:
                continue
            if not risk_engine.can_open_trade(row["timestamp"].to_pydatetime(), equity, open_positions, intent):
                continue

            quantity = risk_engine.position_size(equity, peak_equity, intent)
            if quantity <= 0.0:
                continue

            entry_price = _get_price_with_costs(
                intent.entry_price,
                intent.direction,
                float(row["spread_points"]),
                float(backtest_cfg["slippage_points"]),
            )
            commission = quantity * float(backtest_cfg["commission_per_unit"])
            equity -= commission
            position = Position(
                symbol=intent.symbol,
                strategy_name=intent.strategy_name,
                regime=intent.regime,
                direction=intent.direction,
                opened_at=row["timestamp"].to_pydatetime(),
                entry_price=entry_price,
                stop_loss=intent.stop_loss,
                take_profit_1=intent.take_profit_1,
                take_profit_2=intent.take_profit_2,
                quantity=quantity,
                remaining_quantity=quantity,
                risk_fraction=intent.risk_fraction,
                risk_per_unit=intent.risk_per_unit,
                trail_mode=intent.trail_mode,
                commission_paid=commission,
                metadata=intent.metadata,
            )
            open_positions.append(position)
            fills.append(
                FillEvent(
                    timestamp=row["timestamp"].to_pydatetime(),
                    symbol=intent.symbol,
                    strategy_name=intent.strategy_name,
                    regime=intent.regime,
                    direction=intent.direction,
                    action="open",
                    price=entry_price,
                    quantity=quantity,
                    pnl=-commission,
                    commission=commission,
                    slippage=float(backtest_cfg["slippage_points"]),
                    note="entry",
                )
            )

        unrealized = 0.0
        for position in open_positions:
            move = float(row["close"]) - position.entry_price if position.direction is Direction.LONG else position.entry_price - float(row["close"])
            unrealized += move * position.remaining_quantity
        marked_equity = equity + unrealized
        peak_equity = max(peak_equity, marked_equity)
        equity_records.append(
            {
                "timestamp": row["timestamp"],
                "equity": marked_equity,
                "regime": row["regime"].value,
                "open_positions": len(open_positions),
            }
        )

    if open_positions:
        last_row = frame.iloc[-1]
        for position in open_positions:
            close_price = float(last_row["close"])
            final_fill = _close_partial(
                position,
                last_row["timestamp"],
                close_price,
                position.remaining_quantity,
                "close",
                float(backtest_cfg["commission_per_unit"]),
                float(backtest_cfg["slippage_points"]),
            )
            equity += final_fill.pnl
            fills.append(final_fill)
            risk_engine.on_trade_closed(position.realized_pnl)

    equity_curve = pd.DataFrame(equity_records)
    results_dir = project_root / "results"
    plot_results(equity_curve, results_dir)
    metrics = compute_performance(equity_curve, fills, float(default_cfg["initial_equity"]))
    pd.DataFrame([asdict(fill) for fill in fills]).to_csv(results_dir / "fills.csv", index=False)
    return {
        "metrics": metrics,
        "equity_curve": equity_curve,
        "fills": fills,
    }


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    summary = run_backtest(root)
    for key, value in summary["metrics"].items():
        print(f"{key}={value}")
