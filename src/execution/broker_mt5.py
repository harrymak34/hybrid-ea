from __future__ import annotations

from dataclasses import asdict, dataclass
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from execution.orders import OrderRequest

try:
    import MetaTrader5 as mt5  # type: ignore
except ImportError:  # pragma: no cover - exercised only when package is installed
    mt5 = None


@dataclass
class ExecutionLog:
    action: str
    symbol: str
    price: float
    volume: float
    slippage: float
    stop_loss: float | None
    take_profit: float | None
    error: str | None = None


class MT5ExecutionAdapter:
    def __init__(self, log_path: Path | None = None) -> None:
        self.logger = logging.getLogger("mt5_execution")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            target = log_path or Path("results") / "mt5_execution.log"
            target.parent.mkdir(parents=True, exist_ok=True)
            handler = logging.FileHandler(target)
            handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
            self.logger.addHandler(handler)

    def connect(self) -> bool:
        if mt5 is None:
            return False
        return bool(mt5.initialize())

    def shutdown(self) -> None:
        if mt5 is not None:
            mt5.shutdown()

    def get_market_data(self, symbol: str, timeframe: Any, count: int = 500) -> pd.DataFrame:
        if mt5 is None:
            raise RuntimeError("MetaTrader5 package is not installed in this environment.")
        rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
        frame = pd.DataFrame(rates)
        frame["timestamp"] = pd.to_datetime(frame["time"], unit="s")
        frame = frame.rename(columns={"tick_volume": "volume", "spread": "spread_points"})
        return frame[["timestamp", "open", "high", "low", "close", "volume", "spread_points"]]

    def send_order(self, request: OrderRequest) -> dict[str, Any]:
        payload = asdict(request)
        self._log(
            ExecutionLog(
                action="send_order",
                symbol=request.symbol,
                price=request.price,
                volume=request.volume,
                slippage=0.0,
                stop_loss=request.stop_loss,
                take_profit=request.take_profit,
            )
        )
        return payload

    def modify_order(self, ticket: int, stop_loss: float | None, take_profit: float | None) -> dict[str, Any]:
        self._log(
            ExecutionLog(
                action=f"modify_order:{ticket}",
                symbol="",
                price=0.0,
                volume=0.0,
                slippage=0.0,
                stop_loss=stop_loss,
                take_profit=take_profit,
            )
        )
        return {"ticket": ticket, "stop_loss": stop_loss, "take_profit": take_profit}

    def close_order(self, ticket: int, symbol: str, volume: float, price: float, slippage: float) -> dict[str, Any]:
        self._log(
            ExecutionLog(
                action=f"close_order:{ticket}",
                symbol=symbol,
                price=price,
                volume=volume,
                slippage=slippage,
                stop_loss=None,
                take_profit=None,
            )
        )
        return {"ticket": ticket, "symbol": symbol, "volume": volume, "price": price}

    def _log(self, event: ExecutionLog) -> None:
        self.logger.info(asdict(event))
