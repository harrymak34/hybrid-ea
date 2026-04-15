from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class Regime(str, Enum):
    TREND = "TREND"
    RANGE = "RANGE"
    NO_TRADE = "NO_TRADE"


class Direction(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


@dataclass
class TradeIntent:
    symbol: str
    strategy_name: str
    regime: Regime
    direction: Direction
    entry_price: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: float | None
    risk_fraction: float
    trail_mode: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def risk_per_unit(self) -> float:
        if self.direction is Direction.LONG:
            return self.entry_price - self.stop_loss
        return self.stop_loss - self.entry_price


@dataclass
class Position:
    symbol: str
    strategy_name: str
    regime: Regime
    direction: Direction
    opened_at: datetime
    entry_price: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: float | None
    quantity: float
    remaining_quantity: float
    risk_fraction: float
    risk_per_unit: float
    trail_mode: str
    partial_taken: bool = False
    realized_pnl: float = 0.0
    commission_paid: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class FillEvent:
    timestamp: datetime
    symbol: str
    strategy_name: str
    regime: Regime
    direction: Direction
    action: str
    price: float
    quantity: float
    pnl: float
    commission: float
    slippage: float
    note: str
