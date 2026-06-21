from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest
from trading_advisor.ui.app import load_dashboard


def test_local_dashboard_renders_verified_snapshot(monkeypatch) -> None:
    export_root = Path(r"C:\Users\NC\Desktop\AI-Trading-Assistant\product_exports")
    if not export_root.exists():
        return
    monkeypatch.setenv("TRADING_ADVISOR_EXPORT_ROOT", str(export_root))
    app_path = Path(__file__).parents[1] / "trading_advisor" / "ui" / "app.py"
    app = AppTest.from_file(str(app_path), default_timeout=20).run()

    assert not app.exception
    assert app.title[0].value == "Cơ hội rõ ràng. Rủi ro nhìn thấy trước."
    assert "Lệnh backtest gần đây" in [tab.label for tab in app.tabs]
    metrics = {metric.label: metric.value for metric in app.metric[:4]}
    data = load_dashboard(str(export_root))
    actionable = sum(item["lane"] == "actionable" for item in data["recommendations"])
    assert metrics["Tín hiệu chiến lược"] == str(data["manifest"]["signal_count"])
    assert metrics["Cơ hội có thể hành động"] == str(actionable)
