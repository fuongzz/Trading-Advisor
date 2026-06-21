"""Streamlit dashboard for the local Trading Advisor product demo."""

from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from trading_advisor.data import ProductExportValidationError, load_product_export
from trading_advisor.graph import build_recommendation_graph


DEFAULT_EXPORT_ROOT = Path(
    os.getenv(
        "TRADING_ADVISOR_EXPORT_ROOT",
        r"C:\Users\NC\Desktop\AI-Trading-Assistant\product_exports",
    )
)

ACTION_LABELS = {
    "consider_buy": "Trong vùng tham chiếu",
    "wait_for_entry": "Chờ vùng giá",
    "do_not_chase": "Không mua đuổi",
}
RISK_LABELS = {"low": "Thấp", "medium": "Trung bình", "high": "Cao"}
REGIME_LABELS = {
    "risk_on": "Thuận lợi",
    "strong_neutral": "Trung tính mạnh",
    "weak_neutral": "Trung tính yếu",
    "hostile": "Rủi ro cao",
    "unknown": "Chưa xác định",
}


def main() -> None:
    st.set_page_config(
        page_title="Trading Advisor",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _inject_styles()

    with st.sidebar:
        st.markdown("## Trading Advisor")
        st.caption("MVP • VN100 • Local demo")
        st.caption("Nguồn tín hiệu: Live MVP only")
        export_root = st.text_input("Nguồn snapshot", str(DEFAULT_EXPORT_ROOT))
        if st.button("Làm mới dữ liệu", width="stretch", type="primary"):
            load_dashboard.clear()
            st.rerun()
        st.divider()
        st.markdown("**Trạng thái dữ liệu**")
        st.caption("Tín hiệu: Core MVP9 + Flow V2 EOD")
        st.caption("Giá: snapshot close T")
        st.caption("API realtime: chưa bật")
        st.info(
            "Refresh hiện tại chỉ đọc batch mới nhất. Nó không biến tín hiệu EOD thành tín hiệu intraday.",
            icon="ℹ️",
        )

    try:
        data = load_dashboard(export_root)
    except (ProductExportValidationError, OSError, ValueError) as exc:
        st.error("Không thể mở snapshot sản phẩm.")
        st.code(str(exc))
        st.stop()

    manifest = data["manifest"]
    market = data["market"]
    recommendations = data["recommendations"]
    _hero(market, manifest)
    _market_alert(market)

    actionable_count = sum(item["lane"] == "actionable" for item in recommendations)
    research_count = len(recommendations) - actionable_count
    cols = st.columns(4)
    cols[0].metric("Cơ hội có thể hành động", actionable_count)
    cols[1].metric("Đang theo dõi nghiên cứu", research_count)
    cols[2].metric("Tín hiệu chiến lược", manifest.get("signal_count", 0))
    cols[3].metric("Ngày dữ liệu", manifest.get("market_date", "—"))

    opportunities, history, detail, system = st.tabs(
        ["Cơ hội hôm nay", "Lệnh backtest gần đây", "Chi tiết cổ phiếu", "Dữ liệu & kiểm toán"]
    )
    with opportunities:
        _opportunity_view(recommendations)
    with history:
        _history_view(data["backtest_orders"], manifest)
    with detail:
        _detail_view(recommendations, market)
    with system:
        _system_view(data)


@st.cache_data(ttl=60, show_spinner="Đang xác minh snapshot và chạy LangGraph…")
def load_dashboard(export_root: str) -> dict[str, Any]:
    """Load only a checksum-verified batch, then generate the current product view."""

    batch = load_product_export(export_root)
    result = build_recommendation_graph().invoke(
        {
            "market": batch.market,
            "signals": list(batch.signals),
            "current_prices": batch.current_prices,
        }
    )
    return {
        "manifest": batch.manifest,
        "market": batch.market.model_dump(mode="json"),
        "signals": [item.model_dump(mode="json") for item in batch.signals],
        "backtest_orders": list(batch.backtest_orders),
        "recommendations": [
            item.model_dump(mode="json") for item in result.get("recommendations", [])
        ],
        "rejected": list(result.get("rejected", [])),
        "status": result.get("status", "unknown"),
        "export_dir": str(batch.export_dir),
    }


def _hero(market: dict[str, Any], manifest: dict[str, Any]) -> None:
    left, right = st.columns([3, 1])
    with left:
        st.markdown('<div class="eyebrow">TRỢ LÝ QUYẾT ĐỊNH • VN100</div>', unsafe_allow_html=True)
        st.title("Cơ hội rõ ràng. Rủi ro nhìn thấy trước.")
        st.caption(
            "Shortlist chiến lược có thể kiểm chứng — không tự đặt lệnh, không cam kết lợi nhuận."
        )
    with right:
        regime = REGIME_LABELS.get(market["regime"], market["regime"])
        st.markdown(
            f'<div class="regime-card"><span>CHẾ ĐỘ THỊ TRƯỜNG</span><strong>{regime}</strong>'
            f'<small>Run {manifest.get("run_id", "—")[-12:]}</small></div>',
            unsafe_allow_html=True,
        )


def _market_alert(market: dict[str, Any]) -> None:
    if market["regime"] == "hostile":
        st.warning(
            "Thị trường đang ở chế độ rủi ro cao. Live Core/Flow không có khuyến nghị "
            "actionable; research signals không được đưa vào user feed.",
            icon="⚠️",
        )
    elif market["regime"] in {"weak_neutral", "unknown"}:
        st.info("Điều kiện thị trường chưa đủ mạnh; ưu tiên quy mô nhỏ và chờ xác nhận.")
    else:
        st.success("Market gate cho phép xem xét các tín hiệu Core/Flow đủ điều kiện.")


def _opportunity_view(recommendations: list[dict[str, Any]]) -> None:
    st.subheader("Danh sách ưu tiên")
    st.caption("Vùng giá là kế hoạch từ close T; trạng thái hành động cần được tính lại khi có giá mới.")
    f1, f2, f3, f4 = st.columns([1.2, 1.4, 1.4, 1])
    lane = f1.selectbox("Phân loại", ["Tất cả", "Actionable", "Research"])
    action = f2.selectbox("Trạng thái", ["Tất cả", *ACTION_LABELS.values()])
    risk = f3.selectbox("Rủi ro", ["Tất cả", *RISK_LABELS.values()])
    minimum = f4.slider("Tin cậy tối thiểu", 0, 100, 0, 5)

    filtered = []
    for item in recommendations:
        if lane != "Tất cả" and item["lane"] != lane.lower():
            continue
        if action != "Tất cả" and ACTION_LABELS[item["action"]] != action:
            continue
        if risk != "Tất cả" and RISK_LABELS[item["risk_level"]] != risk:
            continue
        if item["confidence"] * 100 < minimum:
            continue
        filtered.append(item)

    if not filtered:
        if not recommendations:
            st.info(
                "Hôm nay không có tín hiệu từ Core MVP9 hoặc Flow V2 live. "
                "Hệ thống không dùng Classic/Hostile research để lấp danh sách.",
                icon="✅",
            )
        else:
            st.info("Không có mã phù hợp với bộ lọc hiện tại.")
        return
    for item in filtered:
        _recommendation_card(item)


def _recommendation_card(item: dict[str, Any]) -> None:
    with st.container(border=True):
        title, price, entry, plan, confidence = st.columns([1.25, 1.25, 1.8, 1.5, 1.1])
        lane_label = "CÓ THỂ HÀNH ĐỘNG" if item["lane"] == "actionable" else "NGHIÊN CỨU"
        title.markdown(f"### {item['symbol']}")
        title.caption(f"{lane_label} · {item['primary_strategy']}")
        price.metric("Giá snapshot", _vnd(item["current_price"]))
        entry.markdown("**Vùng tham chiếu**")
        entry.write(f"{_vnd(item['entry_low'])} – {_vnd(item['entry_high'])}")
        plan.markdown(f"**{ACTION_LABELS[item['action']]}**")
        stop = _vnd(item["invalidation_price"]) if item.get("invalidation_price") else "Theo exit policy"
        target = _vnd(item["target_1"]) if item.get("target_1") else "Chưa cố định"
        plan.caption(f"Vô hiệu: {stop} · Mục tiêu: {target}")
        confidence.metric("Độ tin cậy", f"{item['confidence']:.0%}")
        confidence.caption(f"Rủi ro {RISK_LABELS[item['risk_level']].lower()}")
        if item.get("reasons"):
            st.caption(" • ".join(item["reasons"][:2]))


def _detail_view(recommendations: list[dict[str, Any]], market: dict[str, Any]) -> None:
    if not recommendations:
        st.info("Chưa có recommendation để xem chi tiết.")
        return
    symbols = [item["symbol"] for item in recommendations]
    symbol = st.selectbox("Chọn cổ phiếu", symbols)
    item = next(row for row in recommendations if row["symbol"] == symbol)
    st.markdown(f"## {symbol} · {ACTION_LABELS[item['action']]}")
    st.caption(
        f"Tín hiệu {item['signal_date']} · {item['lane'].upper()} · "
        f"Thị trường {REGIME_LABELS.get(market['regime'], market['regime'])}"
    )
    a, b, c, d = st.columns(4)
    a.metric("Giá snapshot", _vnd(item["current_price"]))
    b.metric("Cận dưới", _vnd(item["entry_low"]))
    c.metric("Cận trên", _vnd(item["entry_high"]))
    d.metric("Confidence", f"{item['confidence']:.1%}")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Luận điểm")
        for reason in item.get("reasons", []):
            st.write(f"• {reason}")
        st.markdown("#### Nguồn chiến lược")
        st.write(", ".join(item.get("source_strategies", [])))
    with right:
        st.markdown("#### Kế hoạch rủi ro")
        st.write(f"Vô hiệu: **{_vnd(item['invalidation_price']) if item.get('invalidation_price') else 'theo native exit policy'}**")
        st.write(f"Mục tiêu 1: **{_vnd(item['target_1']) if item.get('target_1') else 'chưa cố định'}**")
        st.write(f"Thời gian tối đa: **{item.get('max_holding_days') or 'theo strategy'}**")
        for warning in item.get("warnings", []):
            st.caption(f"⚠ {warning}")
    with st.expander("Audit trace"):
        st.code("\n".join(item.get("audit_trace", [])))


def _history_view(orders: list[dict[str, Any]], manifest: dict[str, Any]) -> None:
    st.subheader("Lệnh mô phỏng gần 3 tháng")
    st.warning(
        "Đây là lệnh từ backtest đã kiểm chứng để xem hành vi gần đây, không phải lệnh broker "
        "và không phải khuyến nghị hiện tại.",
        icon="🧪",
    )
    history = manifest.get("backtest_history", {})
    st.caption(
        f"Cửa sổ từ {history.get('cutoff_date', '—')} · "
        f"{history.get('lookback_days', '—')} ngày lịch · chỉ Core MVP9 và Flow V2"
    )
    if not orders:
        st.info("Snapshot chưa có lịch sử lệnh backtest.")
        return

    frame = pd.DataFrame(orders)
    frame["event_date"] = pd.to_datetime(frame["event_date"])
    pnl_pct = pd.to_numeric(frame["pnl_pct"], errors="coerce")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Sự kiện lệnh", len(frame))
    m2.metric("Lệnh mua", int(frame["side"].eq("BUY").sum()))
    m3.metric("Lệnh bán", int(frame["side"].eq("SELL").sum()))
    closed = pnl_pct.dropna()
    winners = int(closed.gt(0).sum())
    m4.metric("Lệnh bán có lãi", f"{winners}/{len(closed)}")

    f1, f2 = st.columns(2)
    sleeve_options = ["Tất cả", "Core MVP9", "Flow V2"]
    selected_sleeve = f1.selectbox("Nguồn MVP", sleeve_options, key="history_sleeve")
    selected_side = f2.selectbox("Loại lệnh", ["Tất cả", "BUY", "SELL"], key="history_side")
    if selected_sleeve == "Core MVP9":
        frame = frame[frame["sleeve_id"].eq("core_mvp9_rank2")]
    elif selected_sleeve == "Flow V2":
        frame = frame[frame["sleeve_id"].eq("flow_v2")]
    if selected_side != "Tất cả":
        frame = frame[frame["side"].eq(selected_side)]

    display = frame.copy()
    display["Ngày"] = display["event_date"].dt.strftime("%d/%m/%Y")
    display["MVP"] = display["sleeve_id"].map(
        {"core_mvp9_rank2": "Core MVP9", "flow_v2": "Flow V2"}
    )
    display["Giá"] = display["price"].map(_vnd)
    display["Giá trị"] = display["gross_value"].map(_vnd)
    display["PnL %"] = display["pnl_pct"].map(
        lambda value: f"{value:+.2f}%" if pd.notna(value) else "—"
    )
    st.dataframe(
        display[["Ngày", "MVP", "symbol", "side", "Giá", "shares", "PnL %", "reason"]]
        .rename(columns={"symbol": "Mã", "side": "Lệnh", "shares": "Khối lượng", "reason": "Lý do"}),
        hide_index=True,
        width="stretch",
    )

    with st.expander("Nguồn và giới hạn backtest"):
        for source in history.get("sources", []):
            st.markdown(
                f"**{source.get('sleeve_id')}** — {source.get('status')} — tới {source.get('through')}"
            )
            st.caption(source.get("caveat", ""))


def _system_view(data: dict[str, Any]) -> None:
    manifest = data["manifest"]
    st.subheader("Snapshot đã được xác minh")
    a, b, c = st.columns(3)
    a.metric("Contract", manifest.get("contract_version", "—"))
    b.metric("Trạng thái", manifest.get("status", "—"))
    b.caption("Manifest là commit marker")
    c.metric("Strategy contracts", len(manifest.get("strategy_contracts", [])))
    st.caption(f"Product scope: {manifest.get('product_scope', '—')}")
    st.caption(f"Nguồn: {data['export_dir']}")

    rows = []
    for name, meta in manifest.get("files", {}).items():
        rows.append({
            "Tệp": name,
            "Số dòng": meta.get("row_count"),
            "Kích thước": f"{meta.get('size_bytes', 0) / 1024:.1f} KB",
            "SHA-256": f"{meta.get('sha256', '')[:16]}…",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    with st.expander("Snapshot atomic hoạt động thế nào?"):
        st.markdown(
            """
1. Repo nghiên cứu ghi mọi file vào một thư mục tạm.
2. Mỗi file được băm SHA-256; chỉ cần đổi một byte là mã băm thay đổi.
3. `manifest.json` được ghi cuối cùng, giống như con dấu **batch COMPLETE**.
4. Thư mục được đổi tên nguyên khối và `LATEST` chỉ trỏ sang batch mới sau khi thành công.
5. Product kiểm tra version, checksum, số byte và ngày dữ liệu trước khi chạy LangGraph.

Vì vậy product hoặc đọc batch cũ hoàn chỉnh, hoặc batch mới hoàn chỉnh — không đọc một batch đang viết dở.
            """
        )
    if data["rejected"]:
        st.warning("Rejected: " + ", ".join(data["rejected"]))


def _vnd(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):,.0f} ₫".replace(",", ".")


def _inject_styles() -> None:
    st.markdown(
        """
<style>
  .stApp { background: #f5f7f4; }
  [data-testid="stSidebar"] { background: #102820; }
  [data-testid="stSidebar"] * { color: #f4f7ef; }
  .block-container { max-width: 1320px; padding-top: 2.4rem; }
  h1, h2, h3 { letter-spacing: -0.035em; color: #102820; }
  .eyebrow { color: #557364; font-size: .76rem; font-weight: 750; letter-spacing: .16em; }
  .regime-card { background: #102820; border-radius: 18px; color: #fff; padding: 18px 20px; }
  .regime-card span, .regime-card small { display: block; color: #a9c1b5; font-size: .7rem; }
  .regime-card strong { display: block; color: #f2c14e; font-size: 1.3rem; margin: 5px 0; }
  [data-testid="stMetric"] { background: #fff; border: 1px solid #e2e8e3; border-radius: 14px; padding: 12px 16px; }
  [data-testid="stVerticalBlockBorderWrapper"] { background: #fff; border-color: #e0e7e1; border-radius: 16px; }
  button[kind="primary"] { background: #e9b949 !important; color: #102820 !important; border: none; }
</style>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
