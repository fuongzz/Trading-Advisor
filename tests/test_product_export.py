from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path

import pytest

from trading_advisor.data import ProductExportValidationError, load_product_export
from trading_advisor.graph import build_recommendation_graph


def _write_export(root: Path) -> Path:
    run_id = "vn100-20260619-test"
    batch = root / "2026-06-19" / run_id
    batch.mkdir(parents=True)
    payloads = {
        "market_context.json": {
            "as_of": "2026-06-19T18:00:00+07:00",
            "regime": "risk_on",
            "data_fresh": True,
            "universe": "VN100",
            "notes": [],
        },
        "strategy_signals.json": [{
            "symbol": "VCB", "strategy_id": "flow_v2", "family": "flow",
            "signal_date": "2026-06-19", "score": 0.8,
            "reference_price": 60000, "entry_low": 59400, "entry_high": 60600,
            "invalidation_price": 55200, "target_1": 75000, "max_holding_days": 20,
            "rationale": ["fixture"], "metadata": {},
        }],
        "current_prices.json": {"VCB": 60000},
        "backtest_orders.json": [],
    }
    files = {}
    for name, payload in payloads.items():
        target = batch / name
        target.write_text(json.dumps(payload), encoding="utf-8")
        files[name] = {
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            "size_bytes": target.stat().st_size,
            "row_count": 1,
        }
    manifest = {
        "contract_version": "1.2.0", "product_scope": "live_mvp_only",
        "status": "COMPLETE", "run_id": run_id,
        "market_date": "2026-06-19", "universe": "VN100", "signal_count": 1,
        "files": files,
    }
    (batch / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (root / "LATEST").write_text(f"2026-06-19/{run_id}", encoding="utf-8")
    return batch


def test_load_latest_export_and_run_graph(tmp_path: Path) -> None:
    _write_export(tmp_path)
    batch = load_product_export(tmp_path)
    assert batch.market_date == date(2026, 6, 19).isoformat()
    assert batch.backtest_orders == ()
    result = build_recommendation_graph().invoke({
        "market": batch.market,
        "signals": list(batch.signals),
        "current_prices": batch.current_prices,
    })
    assert result["status"] == "published"
    assert result["recommendations"][0].symbol == "VCB"


def test_rejects_tampered_file(tmp_path: Path) -> None:
    batch_dir = _write_export(tmp_path)
    (batch_dir / "current_prices.json").write_text('{"VCB": 1}', encoding="utf-8")
    with pytest.raises(ProductExportValidationError, match="mismatch"):
        load_product_export(tmp_path)


def test_rejects_unsafe_latest_pointer(tmp_path: Path) -> None:
    (tmp_path / "LATEST").write_text("../other", encoding="utf-8")
    with pytest.raises(ProductExportValidationError, match="Unsafe"):
        load_product_export(tmp_path)


def test_rejects_research_enriched_feed(tmp_path: Path) -> None:
    batch_dir = _write_export(tmp_path)
    manifest_path = batch_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["product_scope"] = "research_enriched"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ProductExportValidationError, match="product_scope"):
        load_product_export(tmp_path)
