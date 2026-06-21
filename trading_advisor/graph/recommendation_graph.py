from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from trading_advisor.domain import MarketContext, Recommendation, StrategySignal
from trading_advisor.services.recommendations import build_recommendations


class RecommendationState(TypedDict, total=False):
    market: MarketContext
    signals: list[StrategySignal]
    current_prices: dict[str, float]
    recommendations: list[Recommendation]
    rejected: list[str]
    status: str


def validate_input(state: RecommendationState) -> dict[str, Any]:
    market = state["market"]
    errors: list[str] = []
    if not market.data_fresh:
        errors.append("DATA_STALE")
    if not state.get("signals"):
        errors.append("NO_SIGNALS")
    if not state.get("current_prices"):
        errors.append("NO_PRICES")
    return {"rejected": errors, "status": "rejected" if errors else "validated"}


def route_after_validation(state: RecommendationState) -> str:
    return "stop" if state.get("status") == "rejected" else "recommend"


def make_recommendations(state: RecommendationState) -> dict[str, Any]:
    recommendations, rejected = build_recommendations(
        signals=state["signals"],
        market=state["market"],
        current_prices=state["current_prices"],
    )
    return {
        "recommendations": recommendations,
        "rejected": [*state.get("rejected", []), *rejected],
        "status": "published",
    }


def stop_pipeline(state: RecommendationState) -> dict[str, Any]:
    return {"recommendations": [], "status": "rejected"}


def build_recommendation_graph():
    graph = StateGraph(RecommendationState)
    graph.add_node("validate_input", validate_input)
    graph.add_node("make_recommendations", make_recommendations)
    graph.add_node("stop_pipeline", stop_pipeline)
    graph.set_entry_point("validate_input")
    graph.add_conditional_edges(
        "validate_input",
        route_after_validation,
        {"recommend": "make_recommendations", "stop": "stop_pipeline"},
    )
    graph.add_edge("make_recommendations", END)
    graph.add_edge("stop_pipeline", END)
    return graph.compile()
