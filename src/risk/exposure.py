from __future__ import annotations

from models import Direction, Position


def has_position_in_direction(
    open_positions: list[Position],
    symbol: str,
    direction: Direction,
) -> bool:
    return any(position.symbol == symbol and position.direction is direction for position in open_positions)
