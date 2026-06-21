import json
import os
from pathlib import Path

import pytest

from trading_advisor.data import load_legacy_feature_table
from trading_advisor.strategies.core_mvp import generate_core_signals
from trading_advisor.strategies.flow_v2 import generate_flow_signals


FIXTURE = Path(__file__).parent / "fixtures" / "legacy_parity.json"


@pytest.mark.skipif(not os.getenv("TRADING_ADVISOR_LEGACY_ROOT"), reason="legacy snapshot not configured")
def test_migrated_core_and_flow_match_frozen_legacy_expectations() -> None:
    expected = json.loads(FIXTURE.read_text(encoding="utf-8"))
    root = os.environ["TRADING_ADVISOR_LEGACY_ROOT"]
    features = load_legacy_feature_table(root, max(expected))
    for as_of, values in expected.items():
        core = generate_core_signals(features, as_of, max_per_strategy=2)
        flow = generate_flow_signals(features, as_of)
        assert sorted({item.symbol for item in core}) == sorted(values["core_rank2_symbols"])
        assert sorted({item.symbol for item in flow}) == sorted(values["flow_symbols"])
