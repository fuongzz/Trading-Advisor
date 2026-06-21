from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from statistics import fmean
from typing import Iterable, Mapping

from trading_advisor.domain import (
    MarketContext,
    MarketRegime,
    Recommendation,
    RecommendationAction,
    RecommendationLane,
    RiskLevel,
    StrategyFamily,
    StrategySignal,
)


ACTIONABLE_FAMILIES = frozenset({StrategyFamily.CORE, StrategyFamily.FLOW})


def _collapse_family_votes(signals: Iterable[StrategySignal]) -> list[StrategySignal]:
    """Keep only the strongest signal per correlated strategy family."""

    strongest: dict[StrategyFamily, StrategySignal] = {}
    for signal in signals:
        current = strongest.get(signal.family)
        if current is None or signal.score > current.score:
            strongest[signal.family] = signal
    return list(strongest.values())


def _action_for(current_price: float, primary: StrategySignal) -> RecommendationAction:
    if current_price > primary.entry_high:
        return RecommendationAction.DO_NOT_CHASE
    if current_price < primary.entry_low:
        return RecommendationAction.WAIT_FOR_ENTRY
    return RecommendationAction.CONSIDER_BUY


def _risk_for(primary: StrategySignal, market: MarketContext) -> RiskLevel:
    if primary.invalidation_price is None:
        return RiskLevel.HIGH
    stop_depth = (primary.entry_high - primary.invalidation_price) / primary.entry_high
    if primary.family is StrategyFamily.HOSTILE or market.regime is MarketRegime.HOSTILE:
        return RiskLevel.HIGH
    if stop_depth > 0.10 or primary.family is StrategyFamily.CLASSIC:
        return RiskLevel.HIGH
    if stop_depth > 0.06 or market.regime is MarketRegime.WEAK_NEUTRAL:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def build_recommendations(
    signals: Iterable[StrategySignal],
    market: MarketContext,
    current_prices: Mapping[str, float],
) -> tuple[list[Recommendation], list[str]]:
    """Convert deterministic signals into auditable product recommendations."""

    if not market.data_fresh:
        return [], ["DATA_STALE"]
    if market.universe.upper() != "VN100":
        return [], ["UNSUPPORTED_UNIVERSE"]

    by_symbol: dict[str, list[StrategySignal]] = defaultdict(list)
    for signal in signals:
        by_symbol[signal.symbol.upper()].append(signal)

    recommendations: list[Recommendation] = []
    rejected: list[str] = []
    for symbol, symbol_signals in sorted(by_symbol.items()):
        price = current_prices.get(symbol)
        if price is None or price <= 0:
            rejected.append(f"{symbol}:MISSING_PRICE")
            continue

        family_votes = _collapse_family_votes(symbol_signals)
        actionable_votes = [s for s in family_votes if s.family in ACTIONABLE_FAMILIES]
        lane = (
            RecommendationLane.ACTIONABLE
            if actionable_votes and market.regime is not MarketRegime.HOSTILE
            else RecommendationLane.RESEARCH
        )
        primary_pool = actionable_votes or family_votes
        primary = max(primary_pool, key=lambda item: item.score)
        confidence = min(1.0, fmean(item.score for item in family_votes) + 0.05 * (len(family_votes) - 1))

        warnings: list[str] = []
        if lane is RecommendationLane.RESEARCH:
            warnings.append("RESEARCH_ONLY")
        if market.regime is MarketRegime.HOSTILE:
            warnings.append("HOSTILE_MARKET")
        if any(item.family is StrategyFamily.CLASSIC for item in family_votes):
            warnings.append("CLASSIC_STRATEGY_SHADOW_EVIDENCE")
        if primary.invalidation_price is None:
            warnings.append("NO_FIXED_INVALIDATION_PRICE")
        if primary.target_1 is None:
            warnings.append("NO_FIXED_TARGET_PRICE")

        source = sorted(symbol_signals, key=lambda item: (-item.score, item.strategy_id))
        recommendations.append(
            Recommendation(
                symbol=symbol,
                generated_at=market.as_of,
                signal_date=primary.signal_date,
                lane=lane,
                action=_action_for(float(price), primary),
                current_price=float(price),
                entry_low=primary.entry_low,
                entry_high=primary.entry_high,
                invalidation_price=primary.invalidation_price,
                target_1=primary.target_1,
                max_holding_days=primary.max_holding_days,
                confidence=round(confidence, 4),
                risk_level=_risk_for(primary, market),
                primary_strategy=primary.strategy_id,
                source_strategies=tuple(item.strategy_id for item in source),
                source_families=tuple(sorted({item.family for item in family_votes}, key=str)),
                reasons=tuple(primary.rationale),
                warnings=tuple(warnings),
                audit_trace=(
                    f"market:{market.regime}",
                    f"family_votes:{len(family_votes)}",
                    f"raw_signals:{len(symbol_signals)}",
                    f"primary:{primary.strategy_id}",
                ),
            )
        )

    recommendations.sort(key=lambda item: (item.lane != RecommendationLane.ACTIONABLE, -item.confidence, item.symbol))
    return recommendations, rejected
