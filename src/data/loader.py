from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_yaml_configs(config_dir: Path) -> dict[str, dict[str, Any]]:
    return {
        "default": load_config(config_dir / "default.yaml"),
        "symbols": load_config(config_dir / "symbols.yaml"),
        "risk": load_config(config_dir / "risk.yaml"),
    }


def load_csv_data(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, parse_dates=["timestamp"])
    required = {"timestamp", "open", "high", "low", "close"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")

    if "spread_points" not in frame.columns:
        frame["spread_points"] = 0.8
    if "symbol" not in frame.columns:
        frame["symbol"] = "EURUSD"

    return frame.sort_values("timestamp").reset_index(drop=True)


def generate_sample_data(rows: int = 800, symbol: str = "EURUSD") -> pd.DataFrame:
    rng = np.random.default_rng(17)
    timestamps = pd.date_range("2026-01-05", periods=rows, freq="5min")

    price = 1.0800
    closes: list[float] = []
    regime_blocks = ["trend_up", "range", "trend_down", "range"]
    block_size = max(rows // len(regime_blocks), 1)
    for index in range(rows):
        block = regime_blocks[min(index // block_size, len(regime_blocks) - 1)]
        if block == "trend_up":
            drift = 0.00018
        elif block == "trend_down":
            drift = -0.00015
        else:
            drift = 0.0
        noise = rng.normal(0.0, 0.00045)
        mean_reversion = (1.0840 - price) * 0.03 if block == "range" else 0.0
        price += drift + noise + mean_reversion
        closes.append(price)

    close = pd.Series(closes)
    open_ = close.shift(1).fillna(close.iloc[0])
    high = pd.concat([open_, close], axis=1).max(axis=1) + rng.uniform(0.0001, 0.0008, rows)
    low = pd.concat([open_, close], axis=1).min(axis=1) - rng.uniform(0.0001, 0.0008, rows)
    volume = rng.integers(200, 3000, rows)
    spread = rng.choice([0.6, 0.8, 1.0, 1.6, 2.4], size=rows, p=[0.30, 0.35, 0.20, 0.10, 0.05])

    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "symbol": symbol,
            "open": open_.to_numpy(),
            "high": high.to_numpy(),
            "low": low.to_numpy(),
            "close": close.to_numpy(),
            "volume": volume,
            "spread_points": spread,
        }
    )
