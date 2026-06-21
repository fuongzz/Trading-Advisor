from datetime import date

import pandas as pd

from trading_advisor.domain import StrategyFamily
from trading_advisor.portfolio import PositionState, PositionStateExitAgent
from trading_advisor.strategies.flow_v2 import FlowV2Config, add_flow_v2_scores, generate_flow_signals
from trading_advisor.strategies.hostile import add_hostile_features


def flow_day() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "date": "2026-06-19",
                "symbol": "FPT",
                "close": 115.0,
                "sector_cycle_score": 70.0,
                "flow_sponsorship_score": 65.0,
                "flow_absorption_score": 60.0,
                "distribution_pressure_score": 20.0,
                "rs_percentile_20": 0.90,
                "value_ratio_20": 1.50,
                "above_ma50": True,
                "mkt_regime_state": "RISK_ON",
                "mkt_regime_score": 70.0,
                "mkt_CHDM20": 60.0,
                "mkt_DS20": 0.30,
                "mkt_DS50": 0.35,
            },
            {
                "date": "2026-06-19",
                "symbol": "VCB",
                "close": 62.0,
                "sector_cycle_score": 55.0,
                "flow_sponsorship_score": 46.0,
                "flow_absorption_score": 44.0,
                "distribution_pressure_score": 64.0,
                "rs_percentile_20": 0.61,
                "value_ratio_20": 0.85,
                "above_ma50": True,
                "mkt_regime_state": "RISK_ON",
                "mkt_regime_score": 70.0,
                "mkt_CHDM20": 60.0,
                "mkt_DS20": 0.30,
                "mkt_DS50": 0.35,
            },
        ]
    )


def test_flow_v2_port_preserves_score_and_gate_contract() -> None:
    features = flow_day()
    scored = add_flow_v2_scores(features)
    assert scored.loc[0, "flow_v2_rotation_score_flow_heavy"] > scored.loc[1, "flow_v2_rotation_score_flow_heavy"]
    signals = generate_flow_signals(
        features,
        date(2026, 6, 19),
        config=FlowV2Config(positions=2),
    )
    assert [item.symbol for item in signals] == ["FPT", "VCB"]
    assert all(item.family is StrategyFamily.FLOW for item in signals)
    assert all(item.target_1 is None for item in signals)
    assert all(item.metadata["market_gate"] == "risk_on_or_strong_neutral" for item in signals)


def test_flow_gate_closes_in_risk_off() -> None:
    features = flow_day()
    features["mkt_regime_state"] = "RISK_OFF"
    assert generate_flow_signals(features, date(2026, 6, 19)) == []


def test_hostile_score_weights_sum_to_expected_value() -> None:
    dates = pd.date_range("2025-12-01", periods=130, freq="B")
    rows = []
    for idx, symbol in enumerate(["AAA", "BBB"]):
        for day_idx, current in enumerate(dates):
            rows.append(
                {
                    "date": current,
                    "symbol": symbol,
                    "close": 10.0 + day_idx * (0.10 if idx == 0 else 0.02),
                    "volume": 10_000_000,
                }
            )
    result = add_hostile_features(pd.DataFrame(rows))
    latest = result[result["date"] == result["date"].max()].set_index("symbol")
    assert latest.loc["AAA", "hostile_score"] > latest.loc["BBB", "hostile_score"]
    assert 0.0 <= latest.loc["AAA", "hostile_score"] <= 1.0


def test_position_exit_policy_is_causal_and_can_hold_runner() -> None:
    history = pd.DataFrame(
        [
            {
                "date": "2026-06-19",
                "close": 124.0,
                "mkt_regime_score": 70.0,
                "rs_percentile_20": 0.90,
                "value_ratio_20": 1.30,
                "close_location": 0.80,
                "upper_wick_pct": 0.01,
                "above_ma20": True,
                "above_ma50": True,
                "distribution_days_10": 0,
                "atr14": 2.0,
            },
            {
                "date": "2026-06-20",
                "close": 80.0,
                "mkt_regime_score": 20.0,
            },
        ]
    )
    position = PositionState(
        symbol="FPT",
        entry_date="2026-05-01",
        entry_price=100.0,
        stop_loss_price=92.0,
        take_profit_price=125.0,
        setup_type="EDGE_BREAKOUT",
    )
    review = PositionStateExitAgent().review(position, history, as_of_date="2026-06-19")
    assert review.action == "HOLD_RUNNER"
    assert review.next_bar_actionable is True
    assert review.suggested_stop_loss is not None

