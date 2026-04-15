from __future__ import annotations

from dataclasses import dataclass

from models import Direction


@dataclass
class OrderRequest:
    symbol: str
    direction: Direction
    volume: float
    price: float
    stop_loss: float
    take_profit: float | None
