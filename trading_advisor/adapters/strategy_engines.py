from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

from trading_advisor.domain import StrategySignal
from trading_advisor.strategies import (
    FlowV2Config,
    generate_classic_signals,
    generate_core_signals,
    generate_flow_signals,
    generate_hostile_signals,
)


@dataclass
class CoreMVP9Adapter:
    features: pd.DataFrame
    max_per_strategy: int = 2
    strategy_id: str = "core_mvp9_rank2"

    def signals_for(self, signal_date: date) -> tuple[StrategySignal, ...]:
        return tuple(
            generate_core_signals(
                self.features,
                signal_date,
                max_per_strategy=self.max_per_strategy,
            )
        )


@dataclass
class FlowV2Adapter:
    features: pd.DataFrame
    config: FlowV2Config = FlowV2Config()

    @property
    def strategy_id(self) -> str:
        return self.config.strategy_id

    def signals_for(self, signal_date: date) -> tuple[StrategySignal, ...]:
        return tuple(generate_flow_signals(self.features, signal_date, config=self.config))


@dataclass
class ClassicStrategiesAdapter:
    prices: pd.DataFrame
    strategy_id: str = "four_classic_vn100"

    def signals_for(self, signal_date: date) -> tuple[StrategySignal, ...]:
        return tuple(generate_classic_signals(self.prices, signal_date))


@dataclass
class HostileComboAdapter:
    prices: pd.DataFrame
    strategy_id: str = "hostile_combo_long"

    def signals_for(self, signal_date: date) -> tuple[StrategySignal, ...]:
        return tuple(generate_hostile_signals(self.prices, signal_date))
