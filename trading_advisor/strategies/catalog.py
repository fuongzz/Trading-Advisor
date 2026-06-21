"""Product strategy catalog migrated from AI-Trading-Assistant.

Only strategies required by the Trading Advisor MVP are enabled here. Research
config may contain more hypotheses, but they cannot enter the product pipeline
unless they are explicitly listed in this module.
"""

from __future__ import annotations


MVP_EDGE_STRATEGIES: tuple[str, ...] = (
    "leader_pullback_market_regime_v3",
    "leader_pullback_market_healthy_v2",
    "breakout_55_smt_v1",
    "money_cycle_reset_smt_confirm",
    "smart_money_strong_market_healthy",
    "accumulation_breakout_smt_v1",
    "breakout_after_accumulation_v3",
    "compression_breakout_smt_v1",
    "mean_reversion_uptrend_ma50_v1",
)

CLASSIC_STRATEGIES: tuple[str, ...] = (
    "ema100_trend",
    "ema_cross_20_50",
    "turtle_55_20",
    "dca_dip_ema50",
)

FLOW_VARIANTS: tuple[str, ...] = (
    "flow_v2",
    "flow_v2_baseline",
    "flow_v2_tiered",
)

RESEARCH_ONLY_STRATEGIES: frozenset[str] = frozenset(
    {"hostile_combo_long", *CLASSIC_STRATEGIES}
)

