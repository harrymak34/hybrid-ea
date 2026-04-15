from __future__ import annotations


def allocate_capital(capital: float, symbols: list[str]) -> dict[str, float]:
    per_symbol = capital / max(len(symbols), 1)
    return {symbol: per_symbol for symbol in symbols}
