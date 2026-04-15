from __future__ import annotations

from pathlib import Path
from typing import Any

from data.loader import generate_sample_data, load_yaml_configs
from backtest import run_backtest


def run_walkforward(project_root: Path) -> list[dict[str, Any]]:
    config = load_yaml_configs(project_root / "config")["default"]
    wf = config["walkforward"]
    data = generate_sample_data(rows=wf["dataset_bars"], symbol=config["default_symbol"])

    windows: list[dict[str, Any]] = []
    start = 0
    while start + wf["train_bars"] + wf["test_bars"] <= len(data):
        test_start = start + wf["train_bars"]
        test_end = test_start + wf["test_bars"]
        test_data = data.iloc[test_start:test_end].reset_index(drop=True)
        summary = run_backtest(project_root, data=test_data)
        windows.append(
            {
                "train_start": start,
                "train_end": test_start,
                "test_end": test_end,
                "return_pct": summary["metrics"]["return_pct"],
                "max_drawdown_pct": summary["metrics"]["max_drawdown_pct"],
            }
        )
        start += wf["step_bars"]
    return windows


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    for window in run_walkforward(root):
        print(window)
