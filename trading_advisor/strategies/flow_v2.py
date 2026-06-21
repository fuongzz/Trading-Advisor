from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from trading_advisor.domain import StrategyFamily, StrategySignal
from trading_advisor.strategies.common import (
    DEFAULT_PRICE_UNIT_MULTIPLIER,
    entry_band,
    latest_day,
    to_vnd,
)


FLOW_VERSION = "ai-trading-assistant-flow-v2-2026-06-21"


@dataclass(frozen=True)
class FlowV2Config:
    strategy_id: str = "flow_v2"
    positions: int = 2
    market_gate: str = "risk_on_or_strong_neutral"
    pool_filter: str = "high_rs"
    score_mode: str = "flow_heavy"
    exit_policy: str = "rebalance_10_sessions"


def add_flow_v2_scores(features: pd.DataFrame) -> pd.DataFrame:
    out = features.copy()
    out["value_rank"] = out.groupby("date", sort=False)["value_ratio_20"].rank(pct=True)
    out["dist_rank"] = out.groupby("date", sort=False)["distribution_pressure_score"].rank(pct=True)
    out["flow_v2_rotation_score_balanced"] = (
        0.28 * out["sector_cycle_score"].fillna(50.0)
        + 0.24 * out["flow_sponsorship_score"].fillna(50.0)
        + 0.18 * out["flow_absorption_score"].fillna(50.0)
        + 0.15 * (out["rs_percentile_20"].fillna(0.5) * 100.0)
        + 0.15 * (out["value_rank"].fillna(0.5) * 100.0)
        - 0.15 * (out["dist_rank"].fillna(0.5) * 100.0)
    )
    out["flow_v2_rotation_score_flow_heavy"] = (
        0.20 * out["sector_cycle_score"].fillna(50.0)
        + 0.30 * out["flow_sponsorship_score"].fillna(50.0)
        + 0.22 * out["flow_absorption_score"].fillna(50.0)
        + 0.13 * (out["rs_percentile_20"].fillna(0.5) * 100.0)
        + 0.10 * (out["value_rank"].fillna(0.5) * 100.0)
        - 0.17 * (out["dist_rank"].fillna(0.5) * 100.0)
    )
    out["flow_v2_rotation_score_momentum_heavy"] = (
        0.22 * out["sector_cycle_score"].fillna(50.0)
        + 0.20 * out["flow_sponsorship_score"].fillna(50.0)
        + 0.15 * out["flow_absorption_score"].fillna(50.0)
        + 0.25 * (out["rs_percentile_20"].fillna(0.5) * 100.0)
        + 0.12 * (out["value_rank"].fillna(0.5) * 100.0)
        - 0.16 * (out["dist_rank"].fillna(0.5) * 100.0)
    )
    out["flow_v2_rotation_score_sector_heavy"] = (
        0.35 * out["sector_cycle_score"].fillna(50.0)
        + 0.20 * out["flow_sponsorship_score"].fillna(50.0)
        + 0.15 * out["flow_absorption_score"].fillna(50.0)
        + 0.15 * (out["rs_percentile_20"].fillna(0.5) * 100.0)
        + 0.10 * (out["value_rank"].fillna(0.5) * 100.0)
        - 0.15 * (out["dist_rank"].fillna(0.5) * 100.0)
    )
    return out


def eligible_flow_pool(day: pd.DataFrame, config: FlowV2Config) -> pd.DataFrame:
    if config.market_gate == "none":
        market_mask = pd.Series(True, index=day.index)
    elif config.market_gate == "strict":
        market_mask = (
            (day["mkt_regime_state"] == "RISK_ON")
            & (day["mkt_regime_score"] >= 60)
            & (day["mkt_CHDM20"] > 50)
            & (day["mkt_DS20"] <= 0.45)
            & (day["mkt_DS50"] <= 0.50)
        )
    elif config.market_gate == "risk_on_or_strong_neutral":
        market_mask = (
            day["mkt_regime_state"].isin(["RISK_ON", "NEUTRAL"])
            & (day["mkt_regime_score"] >= 55)
            & (day["mkt_CHDM20"] > 48)
            & (day["mkt_DS20"] <= 0.50)
        )
    else:
        market_mask = (
            (day["mkt_regime_state"] != "RISK_OFF")
            & (day["mkt_regime_score"] >= 50)
            & (day["mkt_DS20"] <= 0.60)
        )

    if config.pool_filter == "clean_flow":
        stock_mask = (
            (day["above_ma50"] == True)
            & (day["distribution_pressure_score"] <= 55)
            & (day["flow_sponsorship_score"] >= 50)
            & (day["flow_absorption_score"] >= 45)
            & (day["value_ratio_20"] >= 0.90)
            & (day["rs_percentile_20"] >= 0.50)
        )
    elif config.pool_filter == "high_rs":
        stock_mask = (
            (day["above_ma50"] == True)
            & (day["distribution_pressure_score"] <= 65)
            & (day["flow_sponsorship_score"] >= 45)
            & (day["value_ratio_20"] >= 0.80)
            & (day["rs_percentile_20"] >= 0.60)
        )
    elif config.pool_filter == "loose_flow":
        stock_mask = (
            (day["above_ma50"] == True)
            & (day["distribution_pressure_score"] <= 70)
            & (day["flow_sponsorship_score"] >= 42)
            & (day["value_ratio_20"] >= 0.70)
            & (day["rs_percentile_20"] >= 0.40)
        )
    else:
        raise ValueError(f"unsupported Flow pool_filter={config.pool_filter!r}")
    return day[(market_mask & stock_mask).fillna(False)].copy()


def generate_flow_signals(
    features: pd.DataFrame,
    signal_date: str | pd.Timestamp,
    *,
    config: FlowV2Config | None = None,
    price_unit_multiplier: float = DEFAULT_PRICE_UNIT_MULTIPLIER,
) -> list[StrategySignal]:
    config = config or FlowV2Config()
    scored = add_flow_v2_scores(features)
    actual_date, day = latest_day(scored, signal_date)
    score_col = f"flow_v2_rotation_score_{config.score_mode}"
    pool = eligible_flow_pool(day, config).sort_values(score_col, ascending=False).head(config.positions)
    signals: list[StrategySignal] = []
    for row in pool.to_dict("records"):
        reference = to_vnd(row["close"], price_unit_multiplier)
        low, high = entry_band(reference)
        score = max(0.0, min(1.0, float(row[score_col]) / 100.0))
        signals.append(
            StrategySignal(
                symbol=str(row["symbol"]).upper(),
                strategy_id=config.strategy_id,
                family=StrategyFamily.FLOW,
                signal_date=actual_date.date(),
                score=round(score, 6),
                reference_price=reference,
                entry_low=low,
                entry_high=high,
                invalidation_price=None,
                target_1=None,
                max_holding_days=None,
                rationale=(
                    f"Flow V2 {config.pool_filter}/{config.score_mode} rank",
                    f"sponsorship={float(row['flow_sponsorship_score']):.1f}; "
                    f"absorption={float(row['flow_absorption_score']):.1f}; "
                    f"RS20={float(row['rs_percentile_20']):.2f}",
                ),
                metadata={
                    "strategy_version": FLOW_VERSION,
                    "market_gate": config.market_gate,
                    "pool_filter": config.pool_filter,
                    "score_mode": config.score_mode,
                    "exit_policy": config.exit_policy,
                    "feature_date": actual_date.date().isoformat(),
                    "price_unit_multiplier": price_unit_multiplier,
                    "source": "ported_flow_v2_rotation_engine",
                },
            )
        )
    return signals

