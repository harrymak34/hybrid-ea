from __future__ import annotations

from models import Direction, Position


def build_partial_targets(
    entry_price: float,
    stop_loss: float,
    direction: Direction,
    reward_multiple_2: float,
) -> tuple[float, float]:
    risk_per_unit = abs(entry_price - stop_loss)
    if direction is Direction.LONG:
        return entry_price + risk_per_unit, entry_price + (risk_per_unit * reward_multiple_2)
    return entry_price - risk_per_unit, entry_price - (risk_per_unit * reward_multiple_2)


def trail_stop(position: Position, latest_high: float, latest_low: float, atr: float) -> float:
    if position.direction is Direction.LONG:
        candidate = latest_low - atr
        return max(position.stop_loss, candidate)
    candidate = latest_high + atr
    return min(position.stop_loss, candidate)
