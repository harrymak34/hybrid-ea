from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from backtest import run_backtest


def test_backtest_returns_required_metrics() -> None:
    summary = run_backtest(PROJECT_ROOT)
    metrics = summary["metrics"]
    assert "win_rate_pct" in metrics
    assert "expectancy" in metrics
    assert "max_drawdown_pct" in metrics
    assert "profit_factor" in metrics
    assert "sharpe_like_daily" in metrics
    assert "by_regime" in metrics
