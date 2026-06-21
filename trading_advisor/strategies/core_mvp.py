from __future__ import annotations

from pathlib import Path

import pandas as pd

from trading_advisor.domain import StrategyFamily, StrategySignal
from trading_advisor.strategies.catalog import MVP_EDGE_STRATEGIES
from trading_advisor.strategies.common import (
    DEFAULT_PRICE_UNIT_MULTIPLIER,
    entry_band,
    latest_day,
    normalized_rank_score,
    safe_float,
    to_vnd,
)
from trading_advisor.strategies.hypothesis import evaluate_filters, load_hypotheses, rank_candidates


DEFAULT_CONFIG = Path(__file__).resolve().parent / "configs" / "core_mvp_hypotheses.json"
CORE_CONFIG_VERSION = "ai-trading-assistant-core-mvp9-2026-06-21"


def generate_core_signals(
    features: pd.DataFrame,
    signal_date: str | pd.Timestamp,
    *,
    config_path: str | Path = DEFAULT_CONFIG,
    max_per_strategy: int = 10,
    price_unit_multiplier: float = DEFAULT_PRICE_UNIT_MULTIPLIER,
) -> list[StrategySignal]:
    actual_date, day = latest_day(features, signal_date)
    hypotheses = {
        item.name: item
        for item in load_hypotheses(config_path)
        if item.name in MVP_EDGE_STRATEGIES
    }
    missing = sorted(set(MVP_EDGE_STRATEGIES) - set(hypotheses))
    if missing:
        raise ValueError(f"missing Core MVP hypotheses: {missing}")

    signals: list[StrategySignal] = []
    for strategy_id in MVP_EDGE_STRATEGIES:
        hypothesis = hypotheses[strategy_id]
        passed = day[evaluate_filters(day, hypothesis)].copy()
        ranked = rank_candidates(passed, hypothesis).head(max_per_strategy)
        for row in ranked.to_dict("records"):
            series = pd.Series(row)
            reference = to_vnd(row["close"], price_unit_multiplier)
            low, high = entry_band(reference)
            stop_pct = safe_float(hypothesis.risk.get("stop_loss"), 0.08)
            target_pct = safe_float(hypothesis.risk.get("take_profit"), 0.25)
            max_holding = int(hypothesis.risk.get("max_holding_bars") or 60)
            signals.append(
                StrategySignal(
                    symbol=str(row["symbol"]).upper(),
                    strategy_id=strategy_id,
                    family=StrategyFamily.CORE,
                    signal_date=actual_date.date(),
                    score=normalized_rank_score(series, hypothesis.rank),
                    reference_price=reference,
                    entry_low=low,
                    entry_high=high,
                    invalidation_price=round(reference * (1.0 - stop_pct), 2),
                    target_1=round(reference * (1.0 + target_pct), 2),
                    max_holding_days=max_holding,
                    rationale=(
                        hypothesis.description or strategy_id,
                        f"Core filter pass; normalized rank={normalized_rank_score(series, hypothesis.rank):.3f}",
                    ),
                    metadata={
                        "strategy_version": CORE_CONFIG_VERSION,
                        "setup_type": _setup_type(hypothesis.tags),
                        "risk_contract": hypothesis.risk,
                        "feature_date": actual_date.date().isoformat(),
                        "price_unit_multiplier": price_unit_multiplier,
                        "source": "ported_core_mvp_hypothesis_engine",
                    },
                )
            )
    return sorted(signals, key=lambda item: (-item.score, item.strategy_id, item.symbol))


def _setup_type(tags: list[str]) -> str:
    values = set(tags)
    if "compression" in values:
        return "EDGE_COMPRESSION"
    if "breakout" in values:
        return "EDGE_BREAKOUT"
    if "mean_reversion" in values:
        return "EDGE_MEAN_REVERSION"
    if "trend" in values or "continuation" in values:
        return "EDGE_TREND"
    return "EDGE"

