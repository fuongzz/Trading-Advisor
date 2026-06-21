from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
from typing import Any

import pandas as pd

from trading_advisor.domain import Recommendation, StrategySignal
from trading_advisor.graph import build_recommendation_graph
from trading_advisor.strategies import (
    FlowV2Config,
    generate_classic_signals,
    generate_core_signals,
    generate_flow_signals,
    generate_hostile_signals,
)
from trading_advisor.strategies.common import (
    DEFAULT_PRICE_UNIT_MULTIPLIER,
    latest_day,
    market_context_from_features,
    to_vnd,
)


@dataclass(frozen=True)
class BatchConfig:
    include_core: bool = True
    include_flow_variants: bool = True
    include_research: bool = True
    core_max_per_strategy: int = 2
    price_unit_multiplier: float = DEFAULT_PRICE_UNIT_MULTIPLIER


@dataclass(frozen=True)
class BatchResult:
    status: str
    signal_date: str
    market: dict[str, Any]
    signals: tuple[StrategySignal, ...]
    recommendations: tuple[Recommendation, ...]
    rejected: tuple[str, ...]
    manifest: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "signal_date": self.signal_date,
            "market": self.market,
            "signals": [item.model_dump(mode="json") for item in self.signals],
            "recommendations": [item.model_dump(mode="json") for item in self.recommendations],
            "rejected": list(self.rejected),
            "manifest": self.manifest,
        }


def run_recommendation_batch(
    features: pd.DataFrame,
    signal_date: str | pd.Timestamp,
    *,
    config: BatchConfig | None = None,
) -> BatchResult:
    config = config or BatchConfig()
    actual_date, day = latest_day(features, signal_date)
    signals: list[StrategySignal] = []
    failures: list[str] = []

    if config.include_core:
        _collect(
            signals,
            failures,
            "core",
            lambda: generate_core_signals(
                features,
                actual_date,
                max_per_strategy=config.core_max_per_strategy,
                price_unit_multiplier=config.price_unit_multiplier,
            ),
        )
    if config.include_flow_variants:
        flow_configs = (
            FlowV2Config(strategy_id="flow_v2", exit_policy="legacy_position_exit_policy"),
            FlowV2Config(strategy_id="flow_v2_baseline", exit_policy="rebalance_10_sessions"),
            FlowV2Config(strategy_id="flow_v2_tiered", exit_policy="flow_momentum_tiered"),
        )
        for flow_config in flow_configs:
            _collect(
                signals,
                failures,
                flow_config.strategy_id,
                lambda flow_config=flow_config: generate_flow_signals(
                    features,
                    actual_date,
                    config=flow_config,
                    price_unit_multiplier=config.price_unit_multiplier,
                ),
            )
    if config.include_research:
        _collect(
            signals,
            failures,
            "classic",
            lambda: generate_classic_signals(
                features,
                actual_date,
                price_unit_multiplier=config.price_unit_multiplier,
            ),
        )
        _collect(
            signals,
            failures,
            "hostile",
            lambda: generate_hostile_signals(
                features,
                actual_date,
                price_unit_multiplier=config.price_unit_multiplier,
            ),
        )

    market = market_context_from_features(features, actual_date)
    prices = {
        str(row["symbol"]).upper(): to_vnd(row["close"], config.price_unit_multiplier)
        for row in day[["symbol", "close"]].dropna().to_dict("records")
    }
    graph_result = build_recommendation_graph().invoke(
        {"market": market, "signals": signals, "current_prices": prices}
    )
    recommendations = tuple(graph_result.get("recommendations", []))
    rejected = tuple([*failures, *graph_result.get("rejected", [])])
    manifest = {
        "run_id": f"vn100-{actual_date:%Y%m%d}",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "market_as_of": actual_date.date().isoformat(),
        "universe": "VN100",
        "universe_size": int(day["symbol"].nunique()),
        "policy_version": "recommendation-policy-v1",
        "graph_version": "recommendation-graph-v1",
        "price_unit_multiplier": config.price_unit_multiplier,
        "signal_count": len(signals),
        "recommendation_count": len(recommendations),
        "partial_failures": failures,
    }
    return BatchResult(
        status=str(graph_result.get("status") or "unknown"),
        signal_date=actual_date.date().isoformat(),
        market=market.model_dump(mode="json"),
        signals=tuple(signals),
        recommendations=recommendations,
        rejected=rejected,
        manifest=manifest,
    )


def write_batch_result(result: BatchResult, output_dir: str | Path) -> Path:
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    payload_path = target / "recommendation_batch.json"
    payload_path.write_text(
        json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    pd.DataFrame(
        [item.model_dump(mode="json") for item in result.recommendations]
    ).to_json(target / "recommendations.json", orient="records", force_ascii=False, indent=2)
    return payload_path


def _collect(
    destination: list[StrategySignal],
    failures: list[str],
    component: str,
    factory,
) -> None:
    try:
        destination.extend(factory())
    except Exception as exc:
        failures.append(f"{component}:{type(exc).__name__}:{exc}")
