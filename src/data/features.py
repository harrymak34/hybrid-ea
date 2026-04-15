from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def add_features(data: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    frame = data.copy()
    regime_cfg = config["regime"]

    frame["ema20"] = frame["close"].ewm(span=20, adjust=False).mean()
    frame["ema50"] = frame["close"].ewm(span=50, adjust=False).mean()

    previous_close = frame["close"].shift(1)
    true_range = pd.concat(
        [
            frame["high"] - frame["low"],
            (frame["high"] - previous_close).abs(),
            (frame["low"] - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    frame["atr"] = true_range.rolling(regime_cfg["atr_period"]).mean().bfill()

    up_move = frame["high"].diff()
    down_move = -frame["low"].diff()
    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0.0), up_move, 0.0),
        index=frame.index,
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0.0), down_move, 0.0),
        index=frame.index,
    )
    atr_sum = true_range.rolling(regime_cfg["adx_period"]).mean().replace(0.0, np.nan)
    plus_di = 100.0 * plus_dm.rolling(regime_cfg["adx_period"]).mean() / atr_sum
    minus_di = 100.0 * minus_dm.rolling(regime_cfg["adx_period"]).mean() / atr_sum
    dx = ((plus_di - minus_di).abs() / (plus_di + minus_di).replace(0.0, np.nan)) * 100.0
    frame["adx"] = dx.rolling(regime_cfg["adx_period"]).mean().bfill().fillna(0.0)

    window = regime_cfg["range_window"]
    frame["range_high"] = frame["high"].rolling(window).max().bfill()
    frame["range_low"] = frame["low"].rolling(window).min().bfill()
    frame["range_mid"] = (frame["range_high"] + frame["range_low"]) / 2.0
    frame["range_width"] = frame["range_high"] - frame["range_low"]

    frame["session_allowed"] = frame["timestamp"].dt.hour.isin(config["sessions"]["allowed_hours"])

    h1 = (
        frame.set_index("timestamp")[["open", "high", "low", "close"]]
        .resample("1h")
        .agg({"open": "first", "high": "max", "low": "min", "close": "last"})
        .dropna()
    )
    h1["h1_ema20"] = h1["close"].ewm(span=20, adjust=False).mean()
    h1["h1_ema50"] = h1["close"].ewm(span=50, adjust=False).mean()
    h1["h1_trend_bias"] = np.where(
        h1["h1_ema20"] > h1["h1_ema50"],
        1,
        np.where(h1["h1_ema20"] < h1["h1_ema50"], -1, 0),
    )
    frame = frame.merge(
        h1[["h1_ema20", "h1_ema50", "h1_trend_bias"]],
        left_on=frame["timestamp"].dt.floor("1h"),
        right_index=True,
        how="left",
    ).drop(columns=["key_0"])

    frame["trigger_bull"] = (frame["close"] > frame["open"]) & (
        (frame["open"] - frame["low"]) > (frame["close"] - frame["open"]).abs()
    )
    frame["trigger_bear"] = (frame["close"] < frame["open"]) & (
        (frame["high"] - frame["open"]) > (frame["close"] - frame["open"]).abs()
    )
    frame["reclaimed_high"] = (frame["close"].shift(1) > frame["range_high"].shift(1)) & (
        frame["close"] <= frame["range_high"]
    )
    frame["reclaimed_low"] = (frame["close"].shift(1) < frame["range_low"].shift(1)) & (
        frame["close"] >= frame["range_low"]
    )
    return frame.ffill().bfill()
