from datetime import date, datetime, timezone

from trading_advisor.domain import (
    MarketContext,
    MarketRegime,
    RecommendationAction,
    RecommendationLane,
    StrategyFamily,
    StrategySignal,
)
from trading_advisor.services import build_recommendations


def make_signal(strategy_id: str, family: StrategyFamily, score: float = 0.8) -> StrategySignal:
    return StrategySignal(
        symbol="FPT",
        strategy_id=strategy_id,
        family=family,
        signal_date=date(2026, 6, 19),
        score=score,
        reference_price=115_000,
        entry_low=112_000,
        entry_high=116_000,
        invalidation_price=105_000,
        target_1=132_000,
        max_holding_days=45,
    )


def market(*, fresh: bool = True, regime: MarketRegime = MarketRegime.RISK_ON) -> MarketContext:
    return MarketContext(
        as_of=datetime(2026, 6, 21, tzinfo=timezone.utc),
        regime=regime,
        data_fresh=fresh,
    )


def test_correlated_flow_variants_count_as_one_family_vote() -> None:
    signals = [
        make_signal("flow_v2", StrategyFamily.FLOW, 0.75),
        make_signal("flow_v2_baseline", StrategyFamily.FLOW, 0.84),
        make_signal("flow_v2_tiered", StrategyFamily.FLOW, 0.81),
        make_signal("core_mvp9", StrategyFamily.CORE, 0.82),
    ]
    result, rejected = build_recommendations(signals, market(), {"FPT": 114_000})
    assert not rejected
    assert result[0].lane is RecommendationLane.ACTIONABLE
    assert "family_votes:2" in result[0].audit_trace
    assert result[0].primary_strategy == "flow_v2_baseline"


def test_classic_only_signal_stays_in_research_lane() -> None:
    result, _ = build_recommendations(
        [make_signal("ema100_trend", StrategyFamily.CLASSIC)],
        market(),
        {"FPT": 114_000},
    )
    assert result[0].lane is RecommendationLane.RESEARCH
    assert "RESEARCH_ONLY" in result[0].warnings


def test_price_above_entry_zone_is_not_chased() -> None:
    result, _ = build_recommendations(
        [make_signal("core_mvp9", StrategyFamily.CORE)],
        market(),
        {"FPT": 120_000},
    )
    assert result[0].action is RecommendationAction.DO_NOT_CHASE


def test_stale_data_blocks_all_recommendations() -> None:
    result, rejected = build_recommendations(
        [make_signal("core_mvp9", StrategyFamily.CORE)],
        market(fresh=False),
        {"FPT": 114_000},
    )
    assert result == []
    assert rejected == ["DATA_STALE"]
