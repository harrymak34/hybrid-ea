from __future__ import annotations

from typing import Any

import pandas as pd

from execution.sltp import build_partial_targets
from models import Direction, Regime, TradeIntent
from triggers.candle_trigger import bearish_trigger_candle, bullish_trigger_candle
from triggers.reclaim_trigger import failed_break_reclaim_long, failed_break_reclaim_short


class RangeReversionStrategy:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config["strategies"]["range"]

    def generate_intent(self, row: pd.Series) -> TradeIntent | None:
        if row["regime"] is not Regime.RANGE:
            return None

        edge_buffer = max(float(row["atr"]) * float(self.config["edge_buffer_atr"]), 0.0002)
        at_lower_edge = float(row["close"]) <= float(row["range_low"]) + edge_buffer
        at_upper_edge = float(row["close"]) >= float(row["range_high"]) - edge_buffer
        stop_buffer = max(float(row["atr"]) * float(self.config["atr_stop_multiple"]), 0.0003)
        previous_close = float(row["prev_close"])

        if at_lower_edge and (
            bullish_trigger_candle(row["open"], row["high"], row["low"], row["close"])
            or failed_break_reclaim_long(previous_close, row["close"], row["range_low"])
        ):
            entry = float(row["close"])
            stop = float(row["range_low"]) - stop_buffer
            tp1 = float(row["range_mid"])
            tp2 = float(row["range_high"]) if bool(self.config["use_opposite_edge_tp"]) else None
            return TradeIntent(
                symbol=str(row["symbol"]),
                strategy_name="range_reversion",
                regime=Regime.RANGE,
                direction=Direction.LONG,
                entry_price=entry,
                stop_loss=stop,
                take_profit_1=tp1,
                take_profit_2=tp2,
                risk_fraction=float(self.config["risk_fraction"]),
                trail_mode="none",
                metadata={"timeframe_setup": "M15", "timeframe_trigger": "M5"},
            )

        if at_upper_edge and (
            bearish_trigger_candle(row["open"], row["high"], row["low"], row["close"])
            or failed_break_reclaim_short(previous_close, row["close"], row["range_high"])
        ):
            entry = float(row["close"])
            stop = float(row["range_high"]) + stop_buffer
            tp1 = float(row["range_mid"])
            tp2 = float(row["range_low"]) if bool(self.config["use_opposite_edge_tp"]) else None
            return TradeIntent(
                symbol=str(row["symbol"]),
                strategy_name="range_reversion",
                regime=Regime.RANGE,
                direction=Direction.SHORT,
                entry_price=entry,
                stop_loss=stop,
                take_profit_1=tp1,
                take_profit_2=tp2,
                risk_fraction=float(self.config["risk_fraction"]),
                trail_mode="none",
                metadata={"timeframe_setup": "M15", "timeframe_trigger": "M5"},
            )
        return None
