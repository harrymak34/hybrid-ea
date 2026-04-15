from __future__ import annotations


def failed_break_reclaim_long(previous_close: float, current_close: float, range_low: float) -> bool:
    return previous_close < range_low <= current_close


def failed_break_reclaim_short(previous_close: float, current_close: float, range_high: float) -> bool:
    return previous_close > range_high >= current_close
