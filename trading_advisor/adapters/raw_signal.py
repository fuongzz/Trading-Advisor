from __future__ import annotations

from datetime import date
from typing import Iterable, Mapping, Any

from trading_advisor.domain import StrategySignal


class RawSignalAdapter:
    """Temporary adapter for CSV/JSON outputs produced by existing research engines."""

    def __init__(self, strategy_id: str, rows: Iterable[Mapping[str, Any]]) -> None:
        self.strategy_id = strategy_id
        self._signals = tuple(StrategySignal.model_validate(row) for row in rows)

    def signals_for(self, signal_date: date) -> tuple[StrategySignal, ...]:
        return tuple(signal for signal in self._signals if signal.signal_date == signal_date)
