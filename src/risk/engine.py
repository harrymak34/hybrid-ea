from __future__ import annotations

from datetime import datetime
from typing import Any

from models import Direction, Position, TradeIntent
from risk.exposure import has_position_in_direction
from risk.kill_switch import KillSwitch
from risk.position_sizing import drawdown_risk_multiplier, size_position


class RiskEngine:
    def __init__(self, config: dict[str, Any], symbol_config: dict[str, Any]) -> None:
        self.config = config
        self.symbol_config = symbol_config
        self.kill_switch = KillSwitch(config)

    def can_open_trade(
        self,
        timestamp: datetime,
        equity: float,
        open_positions: list[Position],
        intent: TradeIntent,
    ) -> bool:
        if not self.kill_switch.can_trade(timestamp, equity):
            return False
        return not has_position_in_direction(open_positions, intent.symbol, intent.direction)

    def position_size(
        self,
        equity: float,
        peak_equity: float,
        intent: TradeIntent,
    ) -> float:
        multiplier = drawdown_risk_multiplier(equity, peak_equity, self.config)
        point_value = float(self.symbol_config.get("point_value", 1.0))
        return size_position(
            equity=equity,
            risk_fraction=float(intent.risk_fraction),
            stop_distance=intent.risk_per_unit,
            point_value=point_value,
            risk_multiplier=multiplier,
        )

    def on_trade_closed(self, pnl: float) -> None:
        self.kill_switch.register_trade_result(pnl)
