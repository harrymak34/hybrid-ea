from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from models import Regime
from regime.detect import RegimeDetector


def test_regime_detector_classifies_trend_range_and_no_trade() -> None:
    detector = RegimeDetector(
        trend_adx_min=22.0,
        range_adx_max=18.0,
        atr_min=0.0005,
        ema_separation_min=0.0006,
        range_width_atr_max=4.0,
        max_spread_points=2.0,
    )

    trend_row = pd.Series(
        {
            "session_allowed": True,
            "spread_points": 0.8,
            "atr": 0.0012,
            "ema20": 1.1050,
            "ema50": 1.1038,
            "adx": 28.0,
            "range_width": 0.0040,
        }
    )
    range_row = pd.Series(
        {
            "session_allowed": True,
            "spread_points": 1.0,
            "atr": 0.0011,
            "ema20": 1.1040,
            "ema50": 1.1038,
            "adx": 14.0,
            "range_width": 0.0030,
        }
    )
    blocked_row = pd.Series(
        {
            "session_allowed": False,
            "spread_points": 0.8,
            "atr": 0.0012,
            "ema20": 1.1050,
            "ema50": 1.1038,
            "adx": 28.0,
            "range_width": 0.0040,
        }
    )

    assert detector.classify_row(trend_row) is Regime.TREND
    assert detector.classify_row(range_row) is Regime.RANGE
    assert detector.classify_row(blocked_row) is Regime.NO_TRADE
