from __future__ import annotations

import numpy as np
import pandas as pd

from trading_advisor.domain import StrategyFamily, StrategySignal
from trading_advisor.strategies.catalog import CLASSIC_STRATEGIES
from trading_advisor.strategies.common import (
    DEFAULT_PRICE_UNIT_MULTIPLIER,
    entry_band,
    latest_day,
    to_vnd,
)


CLASSIC_VERSION = "ai-trading-assistant-four-classic-2026-06-18"
DEFAULT_MAX_SIGNALS = {
    "dca_dip_ema50": 8,
    "ema100_trend": 3,
    "ema_cross_20_50": 2,
    "turtle_55_20": 3,
}


def add_classic_features(prices: pd.DataFrame) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    frame_in = prices.copy().sort_values(["symbol", "date"])
    frame_in["date"] = pd.to_datetime(frame_in["date"]).dt.tz_localize(None).dt.normalize()
    for _, group in frame_in.groupby("symbol", sort=False):
        frame = group.sort_values("date").copy()
        close = frame["close"]
        high = frame["high"]
        low = frame["low"]
        volume = frame["volume"].replace(0, np.nan)
        value = frame.get("value", close * frame["volume"])
        frame["ema20"] = close.ewm(span=20, adjust=False, min_periods=20).mean()
        frame["ema50"] = close.ewm(span=50, adjust=False, min_periods=50).mean()
        frame["ema100"] = close.ewm(span=100, adjust=False, min_periods=100).mean()
        frame["ema200"] = close.ewm(span=200, adjust=False, min_periods=200).mean()
        frame["ema20_prev"] = frame["ema20"].shift(1)
        frame["ema50_prev"] = frame["ema50"].shift(1)
        frame["high55_prev"] = high.rolling(55, min_periods=55).max().shift(1)
        frame["low20_prev"] = low.rolling(20, min_periods=20).min().shift(1)
        frame["ret20"] = close.pct_change(20)
        frame["ret60"] = close.pct_change(60)
        frame["value_ma20"] = value.rolling(20, min_periods=10).mean()
        frame["distance_ema50"] = close / frame["ema50"].replace(0, np.nan) - 1.0
        frame["distance_ema100"] = close / frame["ema100"].replace(0, np.nan) - 1.0
        frames.append(frame)
    out = pd.concat(frames, ignore_index=True)
    out["rs20_rank"] = out.groupby("date", sort=False)["ret20"].rank(pct=True)
    out["rs60_rank"] = out.groupby("date", sort=False)["ret60"].rank(pct=True)
    out["value_rank"] = out.groupby("date", sort=False)["value_ma20"].rank(pct=True)
    out["ema_cross_entry"] = (
        (out["ema20"] > out["ema50"])
        & (out["ema20_prev"] <= out["ema50_prev"])
        & (out["close"] > out["ema50"])
    )
    out["ema100_eligible"] = out["close"] > out["ema100"]
    out["turtle_entry"] = out["close"] > out["high55_prev"]
    out["dca_entry"] = (
        (out["close"] < out["ema50"])
        & (out["close"] > out["ema200"] * 0.85)
        & (out["ret60"] > -0.30)
        & (out["value_rank"] >= 0.40)
    )
    return out.sort_values(["date", "symbol"]).reset_index(drop=True)


def rank_classic_entries(day: pd.DataFrame, strategy_id: str) -> pd.DataFrame:
    candidates = day.copy()
    if strategy_id == "ema_cross_20_50":
        candidates = candidates[candidates["ema_cross_entry"] == True].copy()
        candidates["entry_score"] = (
            55.0 * candidates["rs60_rank"].fillna(0.0)
            + 25.0 * candidates["rs20_rank"].fillna(0.0)
            + 20.0 * candidates["value_rank"].fillna(0.0)
            + 100.0 * (candidates["ema20"] / candidates["ema50"] - 1.0).fillna(0.0).clip(-0.05, 0.10)
        )
    elif strategy_id == "ema100_trend":
        candidates = candidates[candidates["ema100_eligible"] == True].copy()
        candidates["entry_score"] = (
            50.0 * candidates["rs60_rank"].fillna(0.0)
            + 30.0 * candidates["rs20_rank"].fillna(0.0)
            + 20.0 * candidates["value_rank"].fillna(0.0)
            - 80.0 * candidates["distance_ema100"].fillna(0.0).clip(lower=0.20)
        )
    elif strategy_id == "turtle_55_20":
        candidates = candidates[candidates["turtle_entry"] == True].copy()
        candidates["entry_score"] = (
            45.0 * candidates["rs60_rank"].fillna(0.0)
            + 30.0 * candidates["value_rank"].fillna(0.0)
            + 25.0 * (candidates["close"] / candidates["high55_prev"] - 1.0).fillna(0.0).clip(0.0, 0.12)
        )
    elif strategy_id == "dca_dip_ema50":
        candidates = candidates[candidates["dca_entry"] == True].copy()
        dip_quality = (1.0 - candidates["distance_ema50"].abs() / 0.18).clip(0.0, 1.0)
        candidates["entry_score"] = (
            40.0 * candidates["rs60_rank"].fillna(0.0)
            + 30.0 * candidates["value_rank"].fillna(0.0)
            + 30.0 * dip_quality.fillna(0.0)
        )
    else:
        raise ValueError(f"unsupported classic strategy={strategy_id!r}")
    candidates["normalized_score"] = candidates["entry_score"].rank(pct=True)
    return candidates.sort_values("entry_score", ascending=False)


def generate_classic_signals(
    prices: pd.DataFrame,
    signal_date: str | pd.Timestamp,
    *,
    price_unit_multiplier: float = DEFAULT_PRICE_UNIT_MULTIPLIER,
) -> list[StrategySignal]:
    features = add_classic_features(prices)
    actual_date, day = latest_day(features, signal_date)
    signals: list[StrategySignal] = []
    for strategy_id in CLASSIC_STRATEGIES:
        ranked = rank_classic_entries(day, strategy_id).head(DEFAULT_MAX_SIGNALS[strategy_id])
        for row in ranked.to_dict("records"):
            reference = to_vnd(row["close"], price_unit_multiplier)
            low, high = entry_band(reference)
            invalidation, target, exit_policy = _native_plan(row, strategy_id, reference, price_unit_multiplier)
            signals.append(
                StrategySignal(
                    symbol=str(row["symbol"]).upper(),
                    strategy_id=strategy_id,
                    family=StrategyFamily.CLASSIC,
                    signal_date=actual_date.date(),
                    score=round(float(row["normalized_score"]), 6),
                    reference_price=reference,
                    entry_low=low,
                    entry_high=high,
                    invalidation_price=invalidation,
                    target_1=target,
                    max_holding_days=None,
                    rationale=(f"Classic research signal: {strategy_id}",),
                    metadata={
                        "strategy_version": CLASSIC_VERSION,
                        "exit_policy": exit_policy,
                        "feature_date": actual_date.date().isoformat(),
                        "price_unit_multiplier": price_unit_multiplier,
                        "source": "ported_four_classic_strategy_engine",
                    },
                )
            )
    return sorted(signals, key=lambda item: (-item.score, item.strategy_id, item.symbol))


def _native_plan(
    row: dict,
    strategy_id: str,
    reference: float,
    multiplier: float,
) -> tuple[float | None, float | None, str]:
    if strategy_id == "ema_cross_20_50":
        return to_vnd(row["ema50"], multiplier), None, "exit_when_ema20_below_ema50"
    if strategy_id == "ema100_trend":
        return to_vnd(row["ema100"], multiplier), None, "exit_when_close_below_ema100"
    if strategy_id == "turtle_55_20":
        return to_vnd(row["low20_prev"], multiplier), None, "exit_when_close_below_prior_low20"
    return None, round(reference * 1.08, 2), "dca_cluster_take_profit_8pct"

