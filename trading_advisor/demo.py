from __future__ import annotations

from datetime import date, datetime, timezone

from trading_advisor.domain import MarketContext, MarketRegime, StrategyFamily, StrategySignal


def demo_state() -> dict:
    signal_date = date(2026, 6, 19)
    common = {
        "symbol": "FPT",
        "signal_date": signal_date,
        "reference_price": 115_000,
        "entry_low": 112_000,
        "entry_high": 116_000,
        "invalidation_price": 105_000,
        "target_1": 132_000,
        "max_holding_days": 45,
    }
    signals = [
        StrategySignal(
            **common,
            strategy_id="core_mvp9_rank2",
            family=StrategyFamily.CORE,
            score=0.86,
            rationale=("Core MVP9 phát hiện setup hợp lệ",),
        ),
        StrategySignal(
            **common,
            strategy_id="flow_v2_baseline",
            family=StrategyFamily.FLOW,
            score=0.82,
            rationale=("Dòng tiền và sức mạnh tương đối đồng thuận",),
        ),
        StrategySignal(
            **common,
            strategy_id="flow_v2_tiered",
            family=StrategyFamily.FLOW,
            score=0.79,
            rationale=("Biến thể Flow tương quan được gộp một phiếu",),
        ),
        StrategySignal(
            symbol="VCB",
            strategy_id="ema100_trend",
            family=StrategyFamily.CLASSIC,
            signal_date=signal_date,
            score=0.74,
            reference_price=62_000,
            entry_low=60_500,
            entry_high=62_500,
            invalidation_price=56_000,
            target_1=70_000,
            max_holding_days=60,
            rationale=("EMA100 trend signal đang ở shadow lane",),
        ),
    ]
    return {
        "market": MarketContext(
            as_of=datetime(2026, 6, 21, 10, 0, tzinfo=timezone.utc),
            regime=MarketRegime.RISK_ON,
            data_fresh=True,
        ),
        "signals": signals,
        "current_prices": {"FPT": 114_500, "VCB": 61_500},
    }
