from __future__ import annotations

from datetime import date
from typing import Protocol, Sequence

from trading_advisor.domain import StrategySignal


class StrategyAdapter(Protocol):
    """Boundary between versioned strategy engines and the product pipeline."""

    strategy_id: str

    def signals_for(self, signal_date: date) -> Sequence[StrategySignal]: ...
