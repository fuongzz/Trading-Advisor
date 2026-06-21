from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys

from trading_advisor.data import load_legacy_feature_table, load_product_export
from trading_advisor.demo import demo_state
from trading_advisor.graph import build_recommendation_graph
from trading_advisor.services.batch import BatchConfig, run_recommendation_batch, write_batch_result


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Run the Trading Advisor recommendation pipeline")
    parser.add_argument("--demo", action="store_true", help="Run with deterministic sample data")
    parser.add_argument(
        "--legacy-root",
        default="",
        help="AI-Trading-Assistant root containing the audited local Parquet snapshot",
    )
    parser.add_argument(
        "--product-export",
        default="",
        help="Versioned export directory or export root containing LATEST (production path)",
    )
    parser.add_argument("--as-of", default="", help="Signal date YYYY-MM-DD; defaults to today")
    parser.add_argument("--output", default="", help="Artifact directory for a real snapshot run")
    parser.add_argument("--no-research", action="store_true", help="Skip Classic and Hostile lanes")
    args = parser.parse_args()
    if args.demo:
        result = build_recommendation_graph().invoke(demo_state())
        payload = {
            "status": result["status"],
            "rejected": result.get("rejected", []),
            "recommendations": [item.model_dump(mode="json") for item in result["recommendations"]],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    if args.product_export:
        batch = load_product_export(args.product_export)
        graph_result = build_recommendation_graph().invoke(
            {
                "market": batch.market,
                "signals": list(batch.signals),
                "current_prices": batch.current_prices,
            }
        )
        output = (
            Path(args.output)
            if args.output
            else Path("reports") / "ingested" / batch.market_date / batch.run_id
        )
        output.mkdir(parents=True, exist_ok=True)
        artifact = output / "recommendation_batch.json"
        payload = {
            "status": graph_result.get("status", "unknown"),
            "source_manifest": batch.manifest,
            "market": batch.market.model_dump(mode="json"),
            "signals": [item.model_dump(mode="json") for item in batch.signals],
            "backtest_orders": list(batch.backtest_orders),
            "recommendations": [
                item.model_dump(mode="json") for item in graph_result.get("recommendations", [])
            ],
            "rejected": graph_result.get("rejected", []),
        }
        artifact.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({
            "status": payload["status"], "run_id": batch.run_id,
            "signals": len(batch.signals), "recommendations": len(payload["recommendations"]),
            "artifact": str(artifact.resolve()),
        }, ensure_ascii=False, indent=2))
        return

    if not args.legacy_root:
        parser.error("Choose --demo, --product-export, or --legacy-root")
    as_of = args.as_of or date.today().isoformat()
    features = load_legacy_feature_table(args.legacy_root, as_of)
    result = run_recommendation_batch(
        features,
        as_of,
        config=BatchConfig(include_research=not args.no_research),
    )
    output = Path(args.output) if args.output else Path("reports") / "generated" / result.signal_date
    payload_path = write_batch_result(result, output)
    summary = {
        "status": result.status,
        "signal_date": result.signal_date,
        "signals": len(result.signals),
        "recommendations": len(result.recommendations),
        "rejected": list(result.rejected),
        "artifact": str(payload_path.resolve()),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
