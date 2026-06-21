"""Strict reader for immutable AI-Trading-Assistant product exports."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Any

from trading_advisor.domain import MarketContext, StrategySignal


SUPPORTED_CONTRACTS = {"1.0.0"}


class ProductExportValidationError(RuntimeError):
    """The export is incomplete, unsupported, or has been modified."""


@dataclass(frozen=True)
class ProductExportBatch:
    export_dir: Path
    manifest: dict[str, Any]
    market: MarketContext
    signals: tuple[StrategySignal, ...]
    current_prices: dict[str, float]

    @property
    def run_id(self) -> str:
        return str(self.manifest["run_id"])

    @property
    def market_date(self) -> str:
        return str(self.manifest["market_date"])


def load_product_export(path: str | Path) -> ProductExportBatch:
    export_dir = resolve_export_dir(path)
    manifest_path = export_dir / "manifest.json"
    if not manifest_path.is_file():
        raise ProductExportValidationError(f"Missing commit marker: {manifest_path}")
    manifest = _read_json(manifest_path)
    if manifest.get("contract_version") not in SUPPORTED_CONTRACTS:
        raise ProductExportValidationError(
            f"Unsupported contract_version={manifest.get('contract_version')!r}"
        )
    if manifest.get("status") != "COMPLETE":
        raise ProductExportValidationError("Export status is not COMPLETE")
    if Path(str(manifest.get("run_id", ""))).name != manifest.get("run_id"):
        raise ProductExportValidationError("Invalid run_id")

    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise ProductExportValidationError("Manifest has no files")
    for name, expected in files.items():
        if Path(name).name != name:
            raise ProductExportValidationError(f"Unsafe file name: {name!r}")
        file_path = export_dir / name
        if not file_path.is_file():
            raise ProductExportValidationError(f"Missing export file: {name}")
        size = file_path.stat().st_size
        digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
        if size != expected.get("size_bytes"):
            raise ProductExportValidationError(f"Size mismatch: {name}")
        if digest != expected.get("sha256"):
            raise ProductExportValidationError(f"Checksum mismatch: {name}")

    market = MarketContext.model_validate(_read_json(export_dir / "market_context.json"))
    raw_signals = _read_json(export_dir / "strategy_signals.json")
    raw_prices = _read_json(export_dir / "current_prices.json")
    if not isinstance(raw_signals, list) or not isinstance(raw_prices, dict):
        raise ProductExportValidationError("Invalid signal or price payload shape")
    signals = tuple(StrategySignal.model_validate(item) for item in raw_signals)
    prices = {str(k).upper(): float(v) for k, v in raw_prices.items()}

    market_date = str(manifest.get("market_date"))
    try:
        expected_date = date.fromisoformat(market_date)
    except ValueError as exc:
        raise ProductExportValidationError("Invalid manifest market_date") from exc
    if market.as_of.date() != expected_date:
        raise ProductExportValidationError("Market context date differs from manifest")
    if any(signal.signal_date != expected_date for signal in signals):
        raise ProductExportValidationError("Signal date differs from manifest")
    if int(manifest.get("signal_count", -1)) != len(signals):
        raise ProductExportValidationError("Signal count differs from manifest")
    missing_prices = sorted({signal.symbol for signal in signals} - prices.keys())
    if missing_prices:
        raise ProductExportValidationError(f"Missing current prices: {missing_prices}")

    return ProductExportBatch(export_dir, manifest, market, signals, prices)


def resolve_export_dir(path: str | Path) -> Path:
    root = Path(path).expanduser().resolve()
    if (root / "manifest.json").is_file():
        return root
    pointer = root / "LATEST"
    if not pointer.is_file():
        raise ProductExportValidationError(f"Neither manifest.json nor LATEST found at {root}")
    relative = Path(pointer.read_text(encoding="utf-8").strip())
    if relative.is_absolute() or ".." in relative.parts:
        raise ProductExportValidationError("Unsafe LATEST pointer")
    resolved = (root / relative).resolve()
    if root != resolved and root not in resolved.parents:
        raise ProductExportValidationError("LATEST escapes export root")
    return resolved


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProductExportValidationError(f"Cannot read valid JSON: {path.name}") from exc
