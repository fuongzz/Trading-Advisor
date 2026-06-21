# AI-Trading-Assistant → Trading Advisor Migration Manifest

Ngày migration: 2026-06-21

## Kiến trúc vận hành đã chốt

- `AI-Trading-Assistant` tiếp tục là source of truth cho strategy computation và
  paper HTML hằng ngày.
- Sau khi mọi sleeve hoàn tất, repo nghiên cứu xuất contract `1.0.0` theo cơ chế
  atomic publish: JSON/Parquet → checksum → `manifest.json` → `LATEST`.
- `trading_advisor.data.product_export` kiểm tra toàn bộ contract trước khi gọi
  LangGraph. Product không import package của repo nghiên cứu lúc runtime.
- Strategy code đã port trong repo này được giữ cho replay, parity và khả năng
  tách hẳn về sau; không chạy trùng trong daily serving path.

## Mục tiêu

Đưa các phần lõi đã được nghiên cứu và kiểm chứng từ repo
`AI-Trading-Assistant` sang repo sản phẩm `trading_advisor`, nhưng không kéo theo
toàn bộ backtest harness, dashboard HTML, paper ledger hoặc dependency runtime
vào repo cũ.

Nguyên tắc migration:

- Port strategy logic, không port report generator.
- Port deterministic risk/exit policy, không port LLM trade-decision code.
- Dùng shared data contract `StrategySignal`.
- Repo mới không import `multiagents_trading_assistant` hoặc `scripts`.
- Snapshot cũ chỉ là nguồn dữ liệu/parity; code mới chạy độc lập.
- Những khác biệt có chủ đích phải được ghi rõ.

## Thành phần đã migrate

| Nguồn AI-Trading-Assistant | Đích Trading Advisor | Trạng thái | Ghi chú |
|---|---|---|---|
| `edge_lab/features.py` | `strategies/feature_builder.py` | Port đầy đủ | Đổi data path sang adapter/env của repo mới |
| `edge_lab/hypothesis.py` | `strategies/hypothesis.py` | Port đầy đủ | Filter/rank evaluator giữ nguyên |
| `edge_lab/configs/vn30_money_smt_hypotheses.json` | `strategies/configs/core_mvp_hypotheses.json` | Port đầy đủ config | Product chỉ allow-list chín MVP strategies |
| `edge_lab/strategy_sleeves.MVP_EDGE_STRATEGIES` | `strategies/catalog.py` | Port chọn lọc | Chín Core MVP edge strategies |
| `edge_lab/live_signal.py` | `strategies/core_mvp.py` | Viết lại có parity | Bỏ router/research không dùng; tạo `StrategySignal` trực tiếp |
| `backtest_flow_v2_rotation_production_like.py` | `strategies/flow_v2.py` | Port công thức/gate | Giữ score modes, active gate và pool filters |
| `backtest_four_classic_strategies_vn100.py` | `strategies/classic.py` | Port signal/ranking | Không port portfolio backtest loop |
| `backtest_hostile_combo_long.py` | `strategies/hostile.py` | Port signal/ranking | Luôn research lane |
| `agentic/position_exit_agent.py` | `portfolio/exit_policy.py` | Port đầy đủ | Deterministic, causal, next-bar actionable |
| `fetcher.get_vn100_symbols` fallback | `data/universe.py` | Port fallback | Runtime ưu tiên `vnstock_data` Reference layer |
| Local Parquet layout | `data/legacy_snapshot.py` | Boundary adapter | Chỉ đọc snapshot, không import code repo cũ |

## Product adapters đã thêm

- `CoreMVP9Adapter`
- `FlowV2Adapter`
- `ClassicStrategiesAdapter`
- `HostileComboAdapter`

Tất cả thực hiện contract:

```python
def signals_for(signal_date: date) -> Sequence[StrategySignal]:
    ...
```

## Khác biệt có chủ đích

### Core MVP9

- Product adapter dùng `max_per_strategy=2`, tương ứng contract rank-2 của
  `core_mvp9_rank2`.
- Score `_edge_rank` được chuẩn hóa về 0–1 vì `Recommendation.confidence` không
  nhận raw weighted-rank lớn hơn 1.
- Vùng entry tham khảo ±1% quanh close T, đúng convention của HTML dashboard cũ.
- Stop/target/max-hold lấy từ risk contract của hypothesis.

### Flow V2

- Ba variants được tạo để lưu source/audit nhưng aggregator chỉ tính một Flow
  family vote.
- `flow_v2_baseline` và `flow_v2_tiered` không có fixed stop/target trong contract
  được kiểm chứng. Model mới giữ `None` thay vì bịa mức giá.
- Exit policy được lưu trong metadata: legacy exit, rebalance hoặc tiered flow exit.

### Classic strategies

- Chỉ port feature, entry eligibility và ranking.
- Không port backtest portfolio accounting.
- Native exit được giữ dưới dạng metadata/price level:
  - EMA20/50: EMA20 xuống dưới EMA50.
  - EMA100: close xuống dưới EMA100.
  - Turtle: close xuống dưới prior low-20.
  - DCA: cluster TP 8%; không tạo hard stop giả.
- Tất cả ở research lane.

### Hostile Combo Long

- Port đúng score 35% RS60 + 35% RS120 + 20% RS20 + 10% liquidity rank.
- Chỉ chọn top-1 đủ thanh khoản.
- Exit metadata là close dưới MA20, thực thi next open.
- Không có fixed target và luôn research-only.

## Thành phần không migrate

| Thành phần | Lý do |
|---|---|
| HTML report exporters | Presentation của repo nghiên cứu, không phải domain logic |
| Combined paper ledger | Sẽ xây persistence mới theo `RunManifest`/Recommendation IDs |
| Backtest execution loops | Chỉ dùng làm parity/reference; product không cần chạy portfolio simulator mỗi ngày |
| Discord notification code | Sẽ thay bằng notification adapter riêng |
| Broker/order execution | Ngoài phạm vi MVP |
| Legacy SQLite schema | Không phù hợp user/portfolio/audit contract mới |
| LLM trader/risk prompts | Numeric authority phải deterministic; evidence agents sẽ thêm sau |
| Legacy Streamlit dashboard | UI mới sẽ đọc recommendation API/records |
| Intraday monitors | Hoãn đến sau EOD MVP và position-review ổn định |

## Parity evidence

### 2026-06-19/20 — hostile market

Engine gốc:

- Core passed: 0.
- Flow active-gate pool: 0.

Engine migrate:

- Core signals: 0.
- Flow signals: 0.
- Classic/Hostile vẫn tạo research observations.
- Final recommendations đều research vì market context là hostile.

### 2026-06-17 — positive Core day

Engine gốc có các Core passes. Contract sản phẩm `rank2` giữ hai mã cao nhất
trong mỗi strategy. Frozen expected symbol set:

```text
DGW, SSB, STB, SSI, VPB
```

Integration test đọc fixture `tests/fixtures/legacy_parity.json` và chạy khi
`TRADING_ADVISOR_LEGACY_ROOT` được đặt.

## Chạy parity integration test

```powershell
$env:TRADING_ADVISOR_LEGACY_ROOT = "C:\Users\NC\Desktop\AI-Trading-Assistant"
pytest tests/test_legacy_parity.py -q
```

## Chạy batch dữ liệu thật

```powershell
python -m trading_advisor `
  --legacy-root C:\Users\NC\Desktop\AI-Trading-Assistant `
  --as-of 2026-06-20
```

Output:

```text
reports/generated/<signal-date>/recommendation_batch.json
reports/generated/<signal-date>/recommendations.json
```

## Việc còn lại sau migration này

1. Thay legacy snapshot boundary bằng EOD ingestion trực tiếp từ `vnstock_data`.
2. Lưu point-in-time universe version trong run manifest.
3. Thêm persistent recommendation/audit store.
4. Tạo `Position` và `PositionReview` product models quanh exit policy đã port.
5. Backtest/validate indicative ±1% entry band như một product execution policy.
6. Thêm Streamlit internal dashboard.
7. Chỉ sau đó mới thêm evidence agents và LLM explanation.
