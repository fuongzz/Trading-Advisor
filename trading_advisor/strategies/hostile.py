from __future__ import annotations

import pandas as pd

from trading_advisor.domain import StrategyFamily, StrategySignal
from trading_advisor.strategies.common import (
    DEFAULT_PRICE_UNIT_MULTIPLIER,
    entry_band,
    latest_day,
    to_vnd,
)


HOSTILE_VERSION = "ai-trading-assistant-hostile-combo-long-2026-05-31"


def add_hostile_features(prices: pd.DataFrame) -> pd.DataFrame:
    out = prices.copy().sort_values(["symbol", "date"])
    out["date"] = pd.to_datetime(out["date"]).dt.tz_localize(None).dt.normalize()
    group = out.groupby("symbol", sort=False)
    out["ma20"] = group["close"].transform(lambda series: series.rolling(20).mean())
    out["ret20"] = group["close"].pct_change(20)
    out["ret60"] = group["close"].pct_change(60)
    out["ret120"] = group["close"].pct_change(120)
    value = out["close"] * DEFAULT_PRICE_UNIT_MULTIPLIER * out["volume"]
    out["value20"] = value.groupby(out["symbol"]).transform(lambda series: series.rolling(20).mean())
    out["rs20"] = out.groupby("date")["ret20"].rank(pct=True)
    out["rs60"] = out.groupby("date")["ret60"].rank(pct=True)
    out["rs120"] = out.groupby("date")["ret120"].rank(pct=True)
    out["value_rank"] = out.groupby("date")["value20"].rank(pct=True)
    out["hostile_score"] = (
        0.35 * out["rs60"].fillna(0.0)
        + 0.35 * out["rs120"].fillna(0.0)
        + 0.20 * out["rs20"].fillna(0.0)
        + 0.10 * out["value_rank"].fillna(0.0)
    )
    return out


def generate_hostile_signals(
    prices: pd.DataFrame,
    signal_date: str | pd.Timestamp,
    *,
    min_value_vnd: float = 40_000_000_000.0,
    price_unit_multiplier: float = DEFAULT_PRICE_UNIT_MULTIPLIER,
) -> list[StrategySignal]:
    features = add_hostile_features(prices)
    actual_date, day = latest_day(features, signal_date)
    pool = day[day["value20"].ge(min_value_vnd)].sort_values("hostile_score", ascending=False).head(1)
    if pool.empty:
        return []
    row = pool.iloc[0]
    reference = to_vnd(row["close"], price_unit_multiplier)
    low, high = entry_band(reference)
    ma20 = row.get("ma20")
    invalidation = to_vnd(ma20, price_unit_multiplier) if pd.notna(ma20) and float(ma20) < float(row["close"]) else None
    return [
        StrategySignal(
            symbol=str(row["symbol"]).upper(),
            strategy_id="hostile_combo_long",
            family=StrategyFamily.HOSTILE,
            signal_date=actual_date.date(),
            score=round(float(row["hostile_score"]), 6),
            reference_price=reference,
            entry_low=low,
            entry_high=high,
            invalidation_price=invalidation,
            target_1=None,
            max_holding_days=None,
            rationale=("Hostile-market relative-strength leadership candidate",),
            metadata={
                "strategy_version": HOSTILE_VERSION,
                "exit_policy": "close_below_ma20_then_exit_next_open",
                "rebalance_sessions": 3,
                "feature_date": actual_date.date().isoformat(),
                "price_unit_multiplier": price_unit_multiplier,
                "source": "ported_hostile_combo_long_engine",
            },
        )
    ]

