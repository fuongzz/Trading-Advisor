from __future__ import annotations

from datetime import datetime, time
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from trading_advisor.domain import MarketContext, MarketRegime


VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
DEFAULT_PRICE_UNIT_MULTIPLIER = 1000.0
INDICATIVE_ENTRY_BAND_PCT = 0.01


def latest_day(features: pd.DataFrame, signal_date: str | pd.Timestamp) -> tuple[pd.Timestamp, pd.DataFrame]:
    if features.empty:
        raise ValueError("feature table is empty")
    frame = features.copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.tz_localize(None).dt.normalize()
    requested = pd.Timestamp(signal_date).tz_localize(None).normalize()
    eligible = frame[frame["date"] <= requested]
    if eligible.empty:
        raise ValueError(f"no features available on or before {requested.date()}")
    actual = pd.Timestamp(eligible["date"].max()).normalize()
    return actual, eligible[eligible["date"] == actual].copy()


def to_vnd(value: Any, multiplier: float = DEFAULT_PRICE_UNIT_MULTIPLIER) -> float:
    result = float(value) * float(multiplier)
    if result <= 0:
        raise ValueError(f"invalid price: {value!r}")
    return round(result, 2)


def entry_band(reference_price: float, band_pct: float = INDICATIVE_ENTRY_BAND_PCT) -> tuple[float, float]:
    return (
        round(reference_price * (1.0 - band_pct), 2),
        round(reference_price * (1.0 + band_pct), 2),
    )


def normalized_rank_score(row: pd.Series, rank_rules: list[dict[str, Any]]) -> float:
    denominator = sum(abs(float(item.get("weight", 1.0))) for item in rank_rules) or 1.0
    raw = float(row.get("_edge_rank") or 0.0)
    return round(max(0.0, min(1.0, raw / denominator)), 6)


def market_context_from_features(
    features: pd.DataFrame,
    signal_date: str | pd.Timestamp,
    *,
    universe: str = "VN100",
    max_age_days: int = 4,
) -> MarketContext:
    requested = pd.Timestamp(signal_date).tz_localize(None).normalize()
    actual, day = latest_day(features, requested)
    row = day.iloc[0]
    raw_state = str(row.get("mkt_regime_state") or "UNKNOWN").upper()
    score = safe_float(row.get("mkt_regime_score"), 0.0)
    if raw_state == "RISK_ON":
        regime = MarketRegime.RISK_ON
    elif raw_state == "NEUTRAL" and score >= 55:
        regime = MarketRegime.STRONG_NEUTRAL
    elif raw_state == "NEUTRAL":
        regime = MarketRegime.WEAK_NEUTRAL
    elif raw_state in {"RISK_OFF", "HOSTILE"}:
        regime = MarketRegime.HOSTILE
    else:
        regime = MarketRegime.UNKNOWN
    age_days = int((requested - actual).days)
    as_of = datetime.combine(actual.date(), time(18, 0), tzinfo=VN_TZ)
    return MarketContext(
        as_of=as_of,
        regime=regime,
        data_fresh=age_days <= max_age_days,
        universe=universe,
        notes=(
            f"source_regime={raw_state}",
            f"source_regime_score={score:.2f}",
            f"feature_date={actual.date().isoformat()}",
            f"data_age_days={age_days}",
        ),
    )


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or pd.isna(value):
            return float(default)
        return float(value)
    except (TypeError, ValueError):
        return float(default)

