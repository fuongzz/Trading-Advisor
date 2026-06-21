from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrategyFamily(StrEnum):
    CORE = "core"
    FLOW = "flow"
    HOSTILE = "hostile"
    CLASSIC = "classic"


class MarketRegime(StrEnum):
    RISK_ON = "risk_on"
    STRONG_NEUTRAL = "strong_neutral"
    WEAK_NEUTRAL = "weak_neutral"
    HOSTILE = "hostile"
    UNKNOWN = "unknown"


class RecommendationLane(StrEnum):
    ACTIONABLE = "actionable"
    RESEARCH = "research"


class RecommendationAction(StrEnum):
    CONSIDER_BUY = "consider_buy"
    WAIT_FOR_ENTRY = "wait_for_entry"
    DO_NOT_CHASE = "do_not_chase"


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MarketContext(BaseModel):
    model_config = ConfigDict(frozen=True)

    as_of: datetime
    regime: MarketRegime
    data_fresh: bool = True
    universe: str = "VN100"
    notes: tuple[str, ...] = ()


class StrategySignal(BaseModel):
    """A deterministic strategy output. Numeric trade levels originate here."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(min_length=3, max_length=12)
    strategy_id: str = Field(min_length=3)
    family: StrategyFamily
    signal_date: date
    score: float = Field(ge=0.0, le=1.0)
    reference_price: float = Field(gt=0)
    entry_low: float = Field(gt=0)
    entry_high: float = Field(gt=0)
    invalidation_price: float | None = Field(default=None, gt=0)
    target_1: float | None = Field(default=None, gt=0)
    max_holding_days: int | None = Field(default=None, gt=0, le=100_000)
    rationale: tuple[str, ...] = ()
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_price_plan(self) -> "StrategySignal":
        if self.entry_low > self.entry_high:
            raise ValueError("entry_low must be <= entry_high")
        if self.invalidation_price is not None and self.invalidation_price >= self.entry_high:
            raise ValueError("invalidation_price must be below the entry zone")
        if self.target_1 is not None and self.target_1 <= self.entry_low:
            raise ValueError("target_1 must be above the entry zone")
        return self


class Recommendation(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol: str
    generated_at: datetime
    signal_date: date
    lane: RecommendationLane
    action: RecommendationAction
    current_price: float = Field(gt=0)
    entry_low: float = Field(gt=0)
    entry_high: float = Field(gt=0)
    invalidation_price: float | None = Field(default=None, gt=0)
    target_1: float | None = Field(default=None, gt=0)
    max_holding_days: int | None = Field(default=None, gt=0)
    confidence: float = Field(ge=0.0, le=1.0)
    risk_level: RiskLevel
    primary_strategy: str
    source_strategies: tuple[str, ...]
    source_families: tuple[StrategyFamily, ...]
    reasons: tuple[str, ...]
    warnings: tuple[str, ...] = ()
    audit_trace: tuple[str, ...] = ()
