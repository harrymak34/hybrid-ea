from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(".venv/.mplconfig").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def plot_results(equity_curve: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    running_peak = equity_curve["equity"].cummax()
    drawdown = (equity_curve["equity"] - running_peak) / running_peak.replace(0.0, 1.0)

    plt.figure(figsize=(12, 6))
    plt.plot(equity_curve["timestamp"], equity_curve["equity"], color="navy")
    plt.title("Equity Curve")
    plt.tight_layout()
    plt.savefig(output_dir / "equity_curve.png")
    plt.close()

    plt.figure(figsize=(12, 4))
    plt.fill_between(equity_curve["timestamp"], drawdown * 100.0, 0.0, color="firebrick", alpha=0.35)
    plt.title("Drawdown")
    plt.tight_layout()
    plt.savefig(output_dir / "drawdown.png")
    plt.close()

    equity_curve.to_csv(output_dir / "equity_curve.csv", index=False)
