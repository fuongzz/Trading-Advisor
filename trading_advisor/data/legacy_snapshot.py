from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
from typing import Iterator

import pandas as pd

from trading_advisor.data.universe import VN100_FALLBACK
from trading_advisor.strategies.feature_builder import build_feature_table


@dataclass(frozen=True)
class LegacySnapshotPaths:
    root: Path
    ohlcv: Path
    index: Path
    research: Path

    @classmethod
    def from_root(cls, root: str | Path) -> "LegacySnapshotPaths":
        resolved = Path(root).expanduser().resolve()
        return cls(
            root=resolved,
            ohlcv=resolved / "multiagents_trading_assistant" / "data" / "ohlcv_master.parquet",
            index=resolved / "multiagents_trading_assistant" / "data" / "index_master.parquet",
            research=resolved / "data" / "research",
        )

    def validate(self) -> None:
        required = (
            self.ohlcv,
            self.index,
            self.research / "money_cycle" / "chdm_by_symbol.parquet",
            self.research / "money_cycle" / "ds_by_symbol.parquet",
            self.research / "money_cycle" / "money_cycle_market.parquet",
            self.research / "smart_money_trace" / "smart_money_by_symbol.parquet",
        )
        missing = [str(path) for path in required if not path.exists()]
        if missing:
            raise FileNotFoundError("legacy snapshot is incomplete:\n- " + "\n- ".join(missing))


@contextmanager
def legacy_snapshot_environment(paths: LegacySnapshotPaths) -> Iterator[None]:
    paths.validate()
    keys = {
        "TRADING_ADVISOR_OHLCV": str(paths.ohlcv),
        "TRADING_ADVISOR_INDEX": str(paths.index),
        "TRADING_ADVISOR_RESEARCH": str(paths.research),
    }
    previous = {key: os.environ.get(key) for key in keys}
    os.environ.update(keys)
    try:
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def load_legacy_feature_table(
    root: str | Path,
    as_of_date: str,
    *,
    symbols: list[str] | None = None,
) -> pd.DataFrame:
    paths = LegacySnapshotPaths.from_root(root)
    end = pd.Timestamp(as_of_date).normalize()
    start = end - pd.Timedelta(days=30)
    selected = symbols or list(VN100_FALLBACK)
    with legacy_snapshot_environment(paths):
        features, _ = build_feature_table(selected, start, end, root=paths.root)
    return features

