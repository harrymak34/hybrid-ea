from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".venv" / ".mplconfig"))

from backtest import run_backtest
from walkforward import run_walkforward


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    summary = run_backtest(project_root)
    print("Backtest metrics")
    for key, value in summary["metrics"].items():
        print(f"{key}: {value}")

    print("\nWalk-forward windows")
    for window in run_walkforward(project_root)[:3]:
        print(window)


if __name__ == "__main__":
    main()
