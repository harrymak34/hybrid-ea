from __future__ import annotations

from typing import Any


def drawdown_risk_multiplier(current_equity: float, peak_equity: float, config: dict[str, Any]) -> float:
    if peak_equity <= 0.0:
        return 1.0
    drawdown = max(0.0, (peak_equity - current_equity) / peak_equity)
    threshold = float(config["drawdown_risk_reduction_threshold"])
    reduced = float(config["drawdown_risk_multiplier"])
    return reduced if drawdown >= threshold else 1.0


def size_position(
    equity: float,
    risk_fraction: float,
    stop_distance: float,
    point_value: float = 1.0,
    risk_multiplier: float = 1.0,
) -> float:
    if stop_distance <= 0.0:
        raise ValueError("stop_distance must be positive")
    if point_value <= 0.0:
        raise ValueError("point_value must be positive")
    risk_amount = equity * risk_fraction * risk_multiplier
    return max(risk_amount / (stop_distance * point_value), 0.0)
