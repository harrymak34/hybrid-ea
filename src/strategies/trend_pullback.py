from __future__ import annotations

from typing import Any

import pandas as pd

from execution.sltp import build_partial_targets
from models import Direction, Regime, TradeIntent
from triggers.candle_trigger import bearish_trigger_candle, bullish_trigger_candle


class TrendPullbackStrategy:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config["strategies"]["trend"]

    def generate_intent(self, row: pd.Series) -> TradeIntent | None:
        if row["regime"] is not Regime.TREND:
            return None

        value_zone_low = min(float(row["ema20"]), float(row["ema50"]))
        value_zone_high = max(float(row["ema20"]), float(row["ema50"]))
        in_value_zone = value_zone_low <= float(row["close"]) <= value_zone_high
        stop_buffer = max(float(row["atr"]) * float(self.config["atr_stop_multiple"]), 0.0003)

        long_trigger = bullish_trigger_candle(row["open"], row["high"], row["low"], row["close"])
        short_trigger = bearish_trigger_candle(row["open"], row["high"], row["low"], row["close"])

        if int(row["h1_trend_bias"]) > 0 and in_value_zone and long_trigger:
            entry = float(row["close"])
            stop = float(row["low"]) - stop_buffer
            tp1, tp2 = build_partial_targets(entry, stop, Direction.LONG, reward_multiple_2=2.0)
            return TradeIntent(
                symbol=str(row["symbol"]),
                strategy_name="trend_pullback",
                regime=Regime.TREND,
                direction=Direction.LONG,
                entry_price=entry,
                stop_loss=stop,
                take_profit_1=tp1,
                take_profit_2=tp2,
                risk_fraction=float(self.config["risk_fraction"]),
                trail_mode=str(self.config["trail_mode"]),
                metadata={"timeframe_setup": "M15", "timeframe_trigger": "M5"},
            )

        if int(row["h1_trend_bias"]) < 0 and in_value_zone and short_trigger:
            entry = float(row["close"])
            stop = float(row["high"]) + stop_buffer
            tp1, tp2 = build_partial_targets(entry, stop, Direction.SHORT, reward_multiple_2=2.0)
            return TradeIntent(
                symbol=str(row["symbol"]),
                strategy_name="trend_pullback",
                regime=Regime.TREND,
                direction=Direction.SHORT,
                entry_price=entry,
                stop_loss=stop,
                take_profit_1=tp1,
                take_profit_2=tp2,
                risk_fraction=float(self.config["risk_fraction"]),
                trail_mode=str(self.config["trail_mode"]),
                metadata={"timeframe_setup": "M15", "timeframe_trigger": "M5"},
            )
        return None
