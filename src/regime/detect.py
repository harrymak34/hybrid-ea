from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from models import Regime


@dataclass
class RegimeDetector:
    trend_adx_min: float
    range_adx_max: float
    atr_min: float
    ema_separation_min: float
    range_width_atr_max: float
    max_spread_points: float

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> "RegimeDetector":
        regime_cfg = config["regime"]
        return cls(
            trend_adx_min=float(regime_cfg["trend_adx_min"]),
            range_adx_max=float(regime_cfg["range_adx_max"]),
            atr_min=float(regime_cfg["atr_min"]),
            ema_separation_min=float(regime_cfg["ema_separation_min"]),
            range_width_atr_max=float(regime_cfg["range_width_atr_max"]),
            max_spread_points=float(config["sessions"]["max_spread_points"]),
        )

    def classify_row(self, row: pd.Series) -> Regime:
        if not bool(row["session_allowed"]):
            return Regime.NO_TRADE
        if float(row["spread_points"]) > self.max_spread_points:
            return Regime.NO_TRADE
        if float(row["atr"]) < self.atr_min:
            return Regime.NO_TRADE

        ema_gap = abs(float(row["ema20"]) - float(row["ema50"]))
        adx = float(row["adx"])
        range_width = float(row["range_width"])
        atr = max(float(row["atr"]), 1e-9)

        if adx >= self.trend_adx_min and ema_gap >= self.ema_separation_min:
            return Regime.TREND
        if adx <= self.range_adx_max and (range_width / atr) <= self.range_width_atr_max:
            return Regime.RANGE
        return Regime.NO_TRADE

    def annotate(self, frame: pd.DataFrame) -> pd.DataFrame:
        result = frame.copy()
        result["regime"] = result.apply(self.classify_row, axis=1)
        return result
