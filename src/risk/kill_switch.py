from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any


@dataclass
class KillSwitchState:
    consecutive_losses: int = 0
    day_start_equity: float = 0.0
    current_day: date | None = None
    blocked_until_day: date | None = None


class KillSwitch:
    def __init__(self, config: dict[str, Any]) -> None:
        self.daily_loss_cap = float(config["daily_loss_cap"])
        self.max_consecutive_losses = int(config["max_consecutive_losses"])
        self.state = KillSwitchState()

    def reset_day(self, timestamp: datetime, equity: float) -> None:
        trade_day = timestamp.date()
        if self.state.current_day != trade_day:
            self.state.current_day = trade_day
            self.state.day_start_equity = equity
            self.state.blocked_until_day = None
            self.state.consecutive_losses = 0

    def can_trade(self, timestamp: datetime, equity: float) -> bool:
        self.reset_day(timestamp, equity)
        if self.state.blocked_until_day == timestamp.date():
            return False
        if self.state.day_start_equity <= 0.0:
            self.state.day_start_equity = equity
        daily_loss = max(0.0, (self.state.day_start_equity - equity) / self.state.day_start_equity)
        if daily_loss >= self.daily_loss_cap:
            self.state.blocked_until_day = timestamp.date()
            return False
        if self.state.consecutive_losses >= self.max_consecutive_losses:
            self.state.blocked_until_day = timestamp.date()
            return False
        return True

    def register_trade_result(self, pnl: float) -> None:
        if pnl < 0.0:
            self.state.consecutive_losses += 1
        elif pnl > 0.0:
            self.state.consecutive_losses = 0
