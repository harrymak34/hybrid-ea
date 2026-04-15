from __future__ import annotations


def bullish_trigger_candle(open_price: float, high_price: float, low_price: float, close_price: float) -> bool:
    body = close_price - open_price
    lower_wick = min(open_price, close_price) - low_price
    candle_range = max(high_price - low_price, 1e-9)
    return close_price > open_price and lower_wick >= abs(body) and body / candle_range > 0.2


def bearish_trigger_candle(open_price: float, high_price: float, low_price: float, close_price: float) -> bool:
    body = open_price - close_price
    upper_wick = high_price - max(open_price, close_price)
    candle_range = max(high_price - low_price, 1e-9)
    return close_price < open_price and upper_wick >= abs(body) and body / candle_range > 0.2
