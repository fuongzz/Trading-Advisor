from trading_advisor.demo import demo_state
from trading_advisor.graph import build_recommendation_graph


def test_demo_graph_publishes_actionable_and_research_lanes() -> None:
    result = build_recommendation_graph().invoke(demo_state())
    assert result["status"] == "published"
    assert [item.symbol for item in result["recommendations"]] == ["FPT", "VCB"]
    assert result["recommendations"][0].lane.value == "actionable"
    assert result["recommendations"][1].lane.value == "research"


def test_graph_rejects_stale_market_data() -> None:
    state = demo_state()
    state["market"] = state["market"].model_copy(update={"data_fresh": False})
    result = build_recommendation_graph().invoke(state)
    assert result["status"] == "rejected"
    assert result["recommendations"] == []
    assert "DATA_STALE" in result["rejected"]


def test_graph_publishes_valid_empty_live_mvp_day() -> None:
    state = demo_state()
    state["signals"] = []
    result = build_recommendation_graph().invoke(state)
    assert result["status"] == "published"
    assert result["recommendations"] == []
    assert result["rejected"] == []
