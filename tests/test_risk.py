from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from risk.kill_switch import KillSwitch
from risk.position_sizing import drawdown_risk_multiplier, size_position


def test_position_size_and_drawdown_reduction() -> None:
    config = {
        "drawdown_risk_reduction_threshold": 0.05,
        "drawdown_risk_multiplier": 0.5,
    }
    multiplier = drawdown_risk_multiplier(94000.0, 100000.0, config)
    assert multiplier == 0.5
    size = size_position(
        equity=100000.0,
        risk_fraction=0.005,
        stop_distance=0.0020,
        point_value=100000.0,
        risk_multiplier=multiplier,
    )
    assert round(size, 2) == 1.25


def test_kill_switch_blocks_after_daily_loss_and_consecutive_losses() -> None:
    kill_switch = KillSwitch({"daily_loss_cap": 0.02, "max_consecutive_losses": 2})
    morning = datetime(2026, 4, 15, 9, 0)

    assert kill_switch.can_trade(morning, 100000.0) is True
    kill_switch.register_trade_result(-100.0)
    kill_switch.register_trade_result(-50.0)
    assert kill_switch.can_trade(datetime(2026, 4, 15, 10, 0), 99850.0) is False

    next_day = datetime(2026, 4, 16, 9, 0)
    assert kill_switch.can_trade(next_day, 100000.0) is True
    assert kill_switch.can_trade(datetime(2026, 4, 16, 12, 0), 97000.0) is False
