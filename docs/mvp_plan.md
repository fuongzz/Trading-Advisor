# Trading Advisor MVP Plan

## 1. Tóm tắt sản phẩm

Trading Advisor là sản phẩm hỗ trợ nhà đầu tư Việt Nam trả lời hai câu hỏi thực tế:

1. **Hôm nay cổ phiếu nào có thể xem xét mua?** Mua trong vùng nào, khi nào nên chờ và
   khi nào không nên mua đuổi?
2. **Với cổ phiếu đang nắm giữ, nên làm gì tiếp theo?** Giữ, nâng stop, giảm tỷ trọng hay
   bán khi luận điểm đầu tư không còn đúng?

Sản phẩm không phải bot đặt lệnh và không phải hệ thống để LLM tự sáng tạo chiến lược.
Các strategy engine xác định tín hiệu và mức giá bằng logic có thể backtest. LangGraph điều
phối dữ liệu, evidence, risk gate, audit và cách trình bày cho người dùng.

### Product promise

Trong khoảng 30 giây, người dùng phải hiểu được:

- Mã nào đáng chú ý.
- Hành động hiện tại là gì.
- Vùng giá nào phù hợp.
- Khi nào nhận định bị vô hiệu.
- Khi nào cần xem xét bán.
- Tín hiệu đến từ đâu và dữ liệu mới đến thời điểm nào.

## 2. Real-world problems cần giải quyết

### 2.1 Quá nhiều cổ phiếu, quá ít thời gian

Nhà đầu tư cá nhân không thể đọc và theo dõi toàn bộ VN100 mỗi ngày. Screener thông thường
chỉ đưa ra danh sách thỏa điều kiện, nhưng không giải thích danh sách đó có thể hành động ra sao.

**Giải pháp MVP:** danh sách ưu tiên ngắn, có vùng mua, risk plan và thời hạn tín hiệu.

### 2.2 Biết mua nhưng không biết bán

Nhiều người vào lệnh dựa trên một tín hiệu nhưng không xác định trước điều kiện thoát. Sau khi
giá thay đổi, quyết định bị chi phối bởi lãi/lỗ hiện tại thay vì luận điểm ban đầu.

**Giải pháp MVP:** tạo exit plan cùng lúc với buy recommendation; khi người dùng nhập giá vốn,
hệ thống đánh giá vị thế theo đúng strategy đã tạo ra tín hiệu.

### 2.3 Mua đuổi vì nhìn thấy tín hiệu quá muộn

Một tín hiệu tốt tại close T có thể không còn hấp dẫn nếu giá mở cửa hoặc tăng quá xa vào T+1.

**Giải pháp MVP:** phân biệt `CONSIDER_BUY`, `WAIT_FOR_ENTRY` và `DO_NOT_CHASE`; không biến mọi
tín hiệu thành lệnh mua.

### 2.4 Khuyến nghị thiếu nguồn gốc và khó kiểm chứng

Người dùng thường chỉ thấy kết luận mà không biết chiến lược, ngày tín hiệu, dữ liệu hay giả định
thực thi phía sau.

**Giải pháp MVP:** mỗi recommendation có strategy source, signal date, data timestamp, market
regime và audit trace.

### 2.5 Một tín hiệu không phù hợp với mọi người

Hai người có giá vốn, tiền mặt, mức chịu drawdown và tỷ trọng ngành khác nhau không nên nhận cùng
một hành động cho vị thế đang nắm giữ.

**Giải pháp sau lõi MVP:** position review dựa trên hồ sơ rủi ro và danh mục của từng người dùng.

## 3. Phạm vi MVP

### 3.1 Có trong MVP

- Universe mặc định: VN100.
- Danh sách cơ hội được cập nhật sau EOD.
- Giá hiện tại hoặc giá tham chiếu để xác định có đang trong vùng mua hay không.
- Hai lane: `ACTIONABLE` và `RESEARCH`.
- Entry zone, invalidation, target đầu tiên và thời gian giữ tối đa.
- Market-regime gate và data-freshness gate.
- Strategy-family aggregation để tránh đếm trùng biến thể tương quan cao.
- Trang cơ hội hôm nay.
- Trang danh mục cá nhân và position review cơ bản.
- Lịch sử recommendations và kết quả sau khuyến nghị.
- Audit log cho tín hiệu được xuất bản hoặc bị từ chối.
- Paper/shadow evaluation trước khi mở beta cho người dùng thật.

### 3.2 Chưa có trong MVP

- Tự động đặt lệnh tại công ty chứng khoán.
- Cam kết lợi nhuận hoặc mô tả sản phẩm như tư vấn đầu tư được bảo đảm.
- LLM tự tạo entry, stop, target hoặc sửa luật strategy.
- Tự động promotion một strategy chỉ vì backtest gần đây tốt.
- Margin recommendation.
- Portfolio optimization phức tạp.
- Social/community features.
- Mobile app native.
- Bao phủ toàn thị trường ngoài VN100.

## 4. Người dùng mục tiêu

### Persona A — Nhà đầu tư bận rộn

- Theo dõi 5–20 mã.
- Có thời gian kiểm tra thị trường một hoặc hai lần mỗi ngày.
- Cần shortlist và lý do rõ ràng.

### Persona B — Nhà đầu tư mới có kỷ luật

- Chưa xây dựng được quy trình mua/bán nhất quán.
- Cần risk plan và cảnh báo không mua đuổi.
- Cần ngôn ngữ dễ hiểu hơn báo cáo định lượng.

### Persona C — Nhà đầu tư có danh mục

- Đã có giá vốn và nhiều vị thế.
- Cần biết vị thế nào còn đúng luận điểm, vị thế nào phải giảm rủi ro.

MVP không tối ưu cho scalper, day trader hoặc người muốn hệ thống tự đặt lệnh.

## 5. Trải nghiệm người dùng

### 5.1 Trang “Cơ hội hôm nay”

Mỗi thẻ hoặc dòng recommendation hiển thị:

- Mã cổ phiếu.
- Trạng thái hành động.
- Giá hiện tại.
- Vùng mua tham khảo.
- Mức không nên mua đuổi.
- Invalidation/stop tham khảo.
- Target đầu tiên.
- Thời gian nắm giữ dự kiến.
- Risk level.
- Confidence có diễn giải.
- Strategy chính và các strategy xác nhận.
- Trạng thái thị trường.
- Ngày tín hiệu, thời điểm cập nhật và thời hạn hiệu lực.
- Một đến ba lý do chính.
- Cảnh báo nếu tín hiệu chỉ thuộc research/shadow lane.

### 5.2 Trang “Danh mục của tôi”

Người dùng nhập:

- Mã cổ phiếu.
- Giá vốn.
- Số lượng.
- Ngày mua, nếu biết.
- Khẩu vị rủi ro: thận trọng, cân bằng hoặc mạo hiểm.

Hệ thống trả về:

- `HOLD` — luận điểm còn hiệu lực.
- `RAISE_STOP` — vị thế đang thuận lợi và có thể bảo vệ lợi nhuận.
- `REDUCE` — rủi ro tăng hoặc tỷ trọng quá cao.
- `EXIT` — strategy exit hoặc invalidation đã kích hoạt.
- PnL hiện tại, stop mới, exit trigger và thời điểm đánh giá tiếp theo.

### 5.3 Trang chi tiết cổ phiếu

- Biểu đồ giá và các mốc entry/invalidation/target.
- Timeline signal → recommendation → các lần review.
- Evidence theo nhóm: xu hướng, dòng tiền, thị trường và rủi ro.
- Strategy source và version.
- Kết quả lịch sử của cùng setup, chỉ dùng để tham khảo.

### 5.4 Trang lịch sử và minh bạch

- Danh sách recommendation đã xuất bản.
- Recommendation hết hạn hoặc bị vô hiệu.
- Giá sau 5, 10, 20 và 60 phiên.
- MFE, MAE, target hit, stop hit và time exit.
- Không xóa các recommendation thất bại.

## 6. Chính sách chiến lược ban đầu

### 6.1 Strategy families

| Family | Strategy/variant ban đầu | Lane | Vai trò |
|---|---|---|---|
| Core | `core_mvp9_rank2` và các Core MVP edge signals bên trong | Actionable | Nguồn candidate chính |
| Flow | `flow_v2`, `flow_v2_baseline`, `flow_v2_tiered` | Actionable | Nguồn candidate chính; chỉ tính một family vote |
| Hostile | `hostile_combo_long` | Research | Quan sát leadership trong thị trường xấu; rủi ro cao |
| Classic | `ema100_trend` | Research | Trend baseline và confirmation |
| Classic | `ema_cross_20_50` | Research | Trend-transition baseline |
| Classic | `turtle_55_20` | Research | Breakout baseline |
| Classic | `dca_dip_ema50` | Research | Dip/mean-reversion baseline |

### 6.2 Quy tắc actionable ban đầu

- Một mã phải có ít nhất một signal từ Core hoặc Flow.
- Nhiều biến thể trong cùng Flow family chỉ tạo một vote.
- Classic signal có thể tăng hoặc giảm confidence nhưng không tự tạo actionable recommendation.
- Hostile signal luôn có cảnh báo rủi ro cao và ban đầu chỉ nằm trong research lane.
- Hostile market có thể chuyển mọi candidate về research hoặc chặn publication, tùy policy version.
- Strategy signal quá cũ hoặc không có giá hiện tại hợp lệ phải bị reject.
- Numeric plan lấy từ primary deterministic signal, không lấy trung bình tùy ý giữa các strategy.

### 6.3 Promotion gate cho research strategy

Một strategy chỉ được chuyển từ `RESEARCH` sang `ACTIONABLE` khi đạt tất cả:

- Không có lookahead.
- Signal close T và fill/recommendation từ T+1.
- Phí, thuế bán, slippage và lô 100 được mô phỏng.
- Có kiểm tra full-history và recent period.
- Có shadow run tối thiểu 20–40 phiên.
- Không dựa chỉ vào current-list survivorship-biased result mà không ghi caveat.
- Có mức drawdown phù hợp với policy sản phẩm.
- Contract của backtest khớp contract chạy hằng ngày.
- Được promotion rõ ràng; agent không được tự promotion.

## 7. Kiến trúc mục tiêu

```mermaid
flowchart TD
    A["vnstock_data / local snapshots"] --> B["Data Quality Service"]
    B --> C["Market Intelligence"]
    B --> D["Deterministic Strategy Adapters"]
    C --> E["LangGraph Recommendation Graph"]
    D --> E
    E --> F["Strategy-family Aggregator"]
    F --> G["Evidence Agents"]
    G --> H["Risk & Suitability Agent"]
    H --> I["Exit Plan Agent"]
    I --> J["Critic / Audit Agent"]
    J --> K{"Rule-based Final Gate"}
    K -->|Pass| L["Recommendation Store"]
    K -->|Reject| M["Rejected Decision Log"]
    L --> N["FastAPI"]
    N --> O["Internal Streamlit / Product Web UI"]
    N --> P["Alerts"]
```

### 7.1 Data layer

- `vnstock_data >= 3.0.0` Unified UI là nguồn ưu tiên trong môi trường Sponsored.
- `Reference().equity.list_by_group("VN100")` cho universe hiện tại.
- `Market().equity(symbol).ohlcv(...)` cho OHLCV.
- Fundamental, Insights, News và Macro được thêm qua đúng Unified UI layer khi cần.
- Vendor calls chỉ nằm sau adapter/service; agent không gọi vendor library trực tiếp.
- Snapshot đầu vào của mỗi run phải được lưu với `as_of`, source và checksum/version.
- Local Parquet phù hợp cho market/features; PostgreSQL phù hợp cho user state và audit.

### 7.2 Deterministic strategy layer

Mỗi adapter thực hiện interface chung:

```python
class StrategyAdapter(Protocol):
    strategy_id: str

    def signals_for(self, signal_date: date) -> Sequence[StrategySignal]:
        ...
```

Adapter có trách nhiệm:

- Chạy hoặc đọc output từ strategy engine.
- Chuẩn hóa mã, ngày, price unit và strategy version.
- Cung cấp entry zone, invalidation, target và max holding days.
- Không chứa logic UI hoặc prompt LLM.

### 7.3 Product service layer

- Gom signals theo symbol.
- Collapse signals theo family.
- Chọn primary signal.
- Tính lane, action, confidence và risk level theo policy version.
- Kiểm tra giá hiện tại so với entry zone.
- Tạo immutable recommendation record.

### 7.4 API và UI

Trình tự đề xuất:

1. Streamlit nội bộ để xác thực product contract nhanh.
2. FastAPI cho recommendation, portfolio, history và audit endpoints.
3. Next.js hoặc web frontend tương đương khi bắt đầu beta user thật.

Không đưa business rule vào UI. UI chỉ gọi API và trình bày record đã được audit.

## 8. LangGraph và multi-agent design

### 8.1 Nguyên tắc

- LangGraph là workflow runtime, không phải alpha model.
- Nodes truyền structured state, không truyền văn bản tự do làm nguồn sự thật.
- Nodes có thể retry riêng, cache riêng và để lại trace.
- Final gate luôn deterministic.
- LLM failure không được làm hỏng strategy run hoặc sinh recommendation không kiểm soát.

### 8.2 Graph mục tiêu

```text
load_snapshot
  -> validate_data
  -> market_regime
  -> run_strategy_adapters (parallel)
  -> normalize_signals
  -> aggregate_families
  -> build_evidence (parallel)
       -> flow_analyst
       -> technical_analyst
       -> fundamental_analyst
       -> news_event_analyst
  -> risk_and_suitability
  -> build_exit_plan
  -> critic_review
  -> final_rule_gate
       -> publish
       -> reject_with_reason
  -> persist_audit
```

### 8.3 Vai trò từng agent/node

#### Data Quality Node

- Kiểm tra stale, missing, duplicated bars và price unit.
- Kiểm tra ngày thị trường mới nhất.
- Kiểm tra universe membership và symbol mapping.
- Chặn pipeline nếu dữ liệu không đáng tin cậy.

#### Market Regime Node

- Tạo state: risk-on, strong-neutral, weak-neutral, hostile hoặc unknown.
- Dùng engine deterministic hiện có; LLM chỉ diễn giải nếu cần.

#### Strategy Runner Node

- Gọi adapters độc lập, ưu tiên chạy song song.
- Mỗi output có strategy ID, version và signal date.
- Failure của một research adapter không làm dừng Core/Flow nếu policy cho phép.

#### Evidence Agents

- Flow analyst: dòng tiền, relative strength và liquidity.
- Technical analyst: cấu trúc giá và khoảng cách đến invalidation.
- Fundamental analyst: chất lượng và rủi ro cơ bản, không sửa entry signal.
- News/event analyst: sự kiện có thể làm signal mất hiệu lực.

Các agent trả structured evidence và `support`, `neutral`, `object`, không trả lệnh mua bán.

#### Risk & Suitability Agent

- Thanh khoản và khả năng khớp lô 100.
- Gap risk và stop depth.
- Market regime.
- Tỷ trọng symbol/ngành trong danh mục người dùng.
- Mức chịu drawdown và thời gian nắm giữ của người dùng.

#### Exit Plan Agent

- Giữ numeric exit contract của primary strategy.
- Theo dõi invalidation, hard stop, trailing stop, target và time stop.
- Với position review, tính hành động từ giá vốn và trạng thái vị thế.

#### Critic/Audit Agent

- Tìm mâu thuẫn giữa signal, market state và evidence.
- Phát hiện mua đuổi, signal stale, target không còn đủ reward/risk.
- Không được tự sửa numeric plan; chỉ đề xuất pass/reject/research.

#### Publisher

- Tạo bản giải thích ngắn bằng tiếng Việt.
- Không thêm fact hoặc con số không có trong structured state.
- Lưu cả structured record và text explanation.

## 9. Data contracts

### 9.1 `StrategySignal` — đã có trong code

Các trường lõi:

- `symbol`
- `strategy_id`
- `family`
- `signal_date`
- `score`
- `reference_price`
- `entry_low`, `entry_high`
- `invalidation_price`
- `target_1`
- `max_holding_days`
- `rationale`
- `metadata`

### 9.2 `Recommendation` — đã có bản đầu

Các trường lõi:

- `lane`
- `action`
- `current_price`
- Kế hoạch giá từ primary strategy.
- `confidence`, `risk_level`
- `primary_strategy`
- `source_strategies`, `source_families`
- `reasons`, `warnings`, `audit_trace`

### 9.3 `Position` — cần bổ sung

```text
position_id
user_id
symbol
entry_date
entry_price
quantity
strategy_id hoặc recommendation_id
status
highest_price_since_entry
current_stop
```

### 9.4 `PositionReview` — cần bổ sung

```text
reviewed_at
position_id
action: HOLD | RAISE_STOP | REDUCE | EXIT
current_price
unrealized_pnl_pct
new_stop
exit_trigger
reasons
warnings
next_review_at
audit_trace
```

### 9.5 `RunManifest` — cần bổ sung

```text
run_id
started_at / completed_at
market_as_of
universe_version
data_sources
strategy_versions
policy_version
graph_version
status
input_snapshot_paths/checksums
```

## 10. Lịch vận hành dự kiến

### EOD pipeline

1. Sau khi dữ liệu cuối ngày ổn định, cập nhật VN100 snapshot.
2. Chạy data-quality checks.
3. Tính market state và features.
4. Chạy strategy adapters.
5. Tạo signals tại close T.
6. LangGraph review và publication cho hiệu lực T+1.
7. Lưu run manifest, recommendation và rejected decisions.

### Trước phiên T+1

- Kiểm tra corporate events, trading restrictions và dữ liệu mới.
- Recommendation vẫn là `WAIT_FOR_ENTRY` cho đến khi có giá phù hợp.

### Trong phiên

- Cập nhật current price và trạng thái `CONSIDER_BUY`/`DO_NOT_CHASE`.
- Không tái chạy hoặc sửa strategy signal giữa phiên nếu contract không cho phép.
- Theo dõi invalidation và position alerts.

### Cuối tuần

- Báo cáo hiệu suất theo strategy family và market regime.
- Kiểm tra signal failures, stale runs và agent objections.
- Research hypotheses không tự động tác động production policy.

## 11. Persistence và audit

### MVP nội bộ

- Parquet/JSON cho snapshots và strategy outputs.
- SQLite hoặc DuckDB cho recommendation history và run manifest.

### Beta người dùng thật

- PostgreSQL cho users, portfolios, recommendations và audit events.
- Object storage cho immutable snapshots và reports.
- Mỗi recommendation có ID ổn định, không overwrite record cũ.
- Correction phải tạo revision/event mới thay vì sửa lịch sử im lặng.

## 12. API dự kiến

```text
GET  /health
GET  /market/context
GET  /recommendations?lane=actionable
GET  /recommendations/{recommendation_id}
GET  /symbols/{symbol}/timeline
POST /portfolios
POST /portfolios/{portfolio_id}/positions
GET  /portfolios/{portfolio_id}/reviews
POST /runs/eod                 # internal/admin
GET  /runs/{run_id}/audit      # internal/admin
```

Mọi response có `data_as_of`, `generated_at` và `policy_version`.

## 13. Bảo mật, an toàn và ranh giới sản phẩm

- Không lưu API key trong code hoặc audit payload.
- Tách user data khỏi market snapshot.
- Không log thông tin nhạy cảm của người dùng.
- Có role admin cho run/audit và role user cho portfolio riêng.
- Rate limit API khi public.
- Cần legal/compliance review trước khi mô tả sản phẩm là khuyến nghị cá nhân hóa.
- UI phải hiển thị dữ liệu quá khứ không đảm bảo kết quả tương lai.
- Không dùng ngôn ngữ cam kết lợi nhuận.
- Recommendation phải có ngày hết hạn và trạng thái dữ liệu.

## 14. Testing strategy

### Unit tests

- Model validation.
- Family vote collapse.
- Lane policy.
- Action theo entry zone.
- Risk classification.
- Position review transitions.

### Contract tests

- Mỗi adapter trả đúng `StrategySignal`.
- Price unit là VND.
- Signal date và market date không bị lookahead.
- Strategy version có trong metadata/manifest.

### Graph tests

- Happy path.
- Stale data path.
- Không có giá.
- Một strategy adapter lỗi.
- Hostile market.
- LLM/evidence agent timeout.
- Final gate reject.

### Replay tests

- Chạy lại cùng snapshot phải cho cùng structured recommendation.
- So sánh signal output mới với frozen golden files.
- Kiểm tra backtest contract và daily contract parity.

### UI tests

- Không hiển thị actionable khi lane là research.
- Data timestamp luôn thấy được.
- Không mua đuổi được trình bày rõ.
- Position exit alert không bị che bởi text giải thích.

## 15. Product metrics

### Reliability

- Tỷ lệ EOD runs thành công.
- Data freshness failures.
- Adapter failures.
- Số recommendation bị reject theo nguyên nhân.
- Tỷ lệ recommendations tái lập được từ snapshot.

### Signal quality

- MFE/MAE sau 5, 10, 20 và 60 phiên.
- Target-hit và invalidation-hit rate.
- Return, Sharpe và drawdown theo family/regime.
- Turnover và thời gian giữ.
- Actionable lane so với research lane.

### User value

- Thời gian từ mở app đến hiểu quyết định.
- Tỷ lệ người dùng mở chi tiết recommendation.
- Tỷ lệ tạo portfolio và dùng position review.
- Lý do người dùng bỏ qua recommendation.
- Mức độ hiểu entry/invalidation/exit qua user feedback.

Không tối ưu sản phẩm chỉ bằng win rate. Một strategy có win rate thấp vẫn có thể tốt nếu reward/risk
phù hợp; một strategy win rate cao vẫn có thể nguy hiểm nếu tail loss lớn.

## 16. Lộ trình triển khai

### Phase 0 — Foundation scaffold — đã hoàn thành

Đã có:

- Repo độc lập `trading_advisor`.
- Domain models `StrategySignal`, `Recommendation`, `MarketContext`.
- Strategy family và actionable/research lanes.
- Family-vote collapse.
- Entry-zone actions.
- LangGraph tối thiểu: validate → recommend/reject.
- Raw signal adapter và `vnstock_data` Unified UI adapter.
- CLI demo.
- Unit/graph tests ban đầu.

Exit criteria: `python -m trading_advisor --demo` chạy được và toàn bộ tests pass.

### Phase 1 — Real strategy integration

**Trạng thái 2026-06-21: phần port code lõi đã hoàn thành trong migration đầu tiên.**
Core MVP9, Flow V2, bốn Classic strategies, Hostile Combo, feature builder và
position-exit policy đã được đưa vào repo sản phẩm. Parity đã được kiểm tra trên
ngày 2026-06-19 và 2026-06-17. Phần còn lại của Phase 1 là mở rộng frozen
fixtures và xác nhận daily contract qua nhiều market regimes.

Tasks:

- Viết `CoreMVP9Adapter`.
- Viết `FlowV2Adapter` và collapse variants theo family.
- Viết `ClassicStrategiesAdapter` cho bốn strategy mới.
- Viết `HostileComboAdapter` ở research lane.
- Chuẩn hóa strategy version, signal date và VND price unit.
- Tạo fixtures từ output frozen của repo nghiên cứu cũ.
- Xác nhận parity giữa adapter output và HTML/paper output.

Exit criteria:

- Demo không còn dùng signal giả lập.
- Ít nhất Core và Flow tạo `StrategySignal` từ snapshot thật.
- Contract tests và golden-file tests pass.

Ước lượng kỹ thuật: 5–8 ngày làm việc, tùy mức tách rời của engine cũ.

### Phase 2 — Data pipeline và run manifest

**Trạng thái 2026-06-21: nền tảng hand-off đã chạy end-to-end.** Repo nghiên cứu
đã xuất batch versioned có SHA-256 và atomic `LATEST`; repo sản phẩm đã có strict
validator và CLI ingest. Bước kế tiếp của phase này là persistence, retry policy
và point-in-time universe version.

**Policy update 2026-06-22:** user product feed chỉ nhận live Core MVP9 và
primary Flow V2. Classic, Hostile và Flow comparison variants vẫn được giữ cho
research/replay nhưng không được dùng để lấp danh sách khuyến nghị.

Tasks:

- Data snapshot service cho VN100.
- Data quality checks.
- Market context service.
- `RunManifest` và immutable run folder.
- Scheduler EOD.
- Retry và partial-failure policy.

Exit criteria:

- Có thể chạy một command để tạo recommendation batch cho một market date.
- Mỗi output truy ngược được về snapshot và strategy version.
- Stale hoặc incomplete data bị chặn.

Ước lượng: 4–6 ngày.

### Phase 3 — Position Advisor

Tasks:

- Thêm `Position` và `PositionReview` models.
- Position state store.
- Exit evaluation theo strategy gốc.
- HOLD, RAISE_STOP, REDUCE, EXIT rules.
- Portfolio concentration và user risk profile cơ bản.

Exit criteria:

- Người dùng nhập giá vốn và nhận position review tái lập được.
- Exit alert luôn có trigger và audit trace.

Ước lượng: 5–7 ngày.

### Phase 4 — Multi-agent evidence graph

Tasks:

- Mở rộng LangGraph theo graph mục tiêu.
- Flow/technical/fundamental/news evidence nodes.
- Critic node.
- Structured LLM outputs và timeout fallback.
- Deterministic final gate.
- Checkpointing và trace IDs.

Exit criteria:

- Tắt LLM vẫn tạo được structured baseline recommendation.
- LLM chỉ thêm evidence/explanation, không thay numeric plan.
- Agent timeout không làm mất Core/Flow batch.

Ước lượng: 6–10 ngày.

### Phase 5 — Internal dashboard

Tasks:

- Streamlit “Cơ hội hôm nay”.
- Danh mục và position review.
- Trang chi tiết và timeline.
- Audit/rejected decision view cho admin.
- Cache đúng theo market date/run ID.

Exit criteria:

- Nhóm nội bộ có thể dùng hằng ngày mà không cần mở file HTML/CSV.
- Actionable và research được phân biệt rõ.

Ước lượng: 5–7 ngày.

### Phase 6 — Shadow beta

Tasks:

- Chạy 20–40 phiên liên tục.
- Theo dõi recommendation lifecycle.
- Đo MFE/MAE, target/stop/time exits.
- Thu user feedback nội bộ.
- Freeze policy trong giai đoạn đo.
- Viết beta readiness report.

Exit criteria:

- Không có lookahead hoặc stale publication incident nghiêm trọng.
- Daily run reliability đạt mức chấp nhận đã thống nhất.
- Recommendation history đầy đủ, không xóa thất bại.
- Product copy và risk disclosure được review.

### Phase 7 — User-facing beta

Tasks:

- FastAPI + PostgreSQL.
- Authentication và portfolio isolation.
- Web frontend.
- Monitoring, alerting, backups và rate limiting.
- Legal/compliance review.

## 17. Backlog ưu tiên tiếp theo

Thứ tự thực hiện đề xuất:

1. `CoreMVP9Adapter`.
2. `FlowV2Adapter`.
3. Frozen fixtures và parity tests.
4. Batch command cho một `signal_date`.
5. Run manifest.
6. Classic research adapters.
7. Market context và data-quality nodes.
8. Recommendation history store.
9. Position models và exit review.
10. Streamlit nội bộ.
11. Evidence agents.
12. Shadow beta.

Không nên xây UI lớn hoặc nhiều LLM agents trước khi Core/Flow adapter parity được xác nhận.

## 18. MVP acceptance checklist

### Data và reproducibility

- [ ] Universe là VN100 và có version/as-of.
- [ ] Dữ liệu stale bị chặn.
- [ ] Price unit được kiểm tra là VND.
- [ ] Signal close T không được sử dụng như fill cùng ngày.
- [ ] Cùng snapshot + policy version cho cùng structured output.

### Strategy

- [ ] Core/Flow adapter parity với nguồn hiện tại.
- [ ] Flow variants không bị đếm nhiều phiếu.
- [ ] Classic và Hostile chưa tự tạo actionable recommendation.
- [ ] Strategy version có trong run manifest.

### Recommendation

- [ ] Có entry zone.
- [ ] Có invalidation.
- [ ] Có target hoặc exit contract.
- [ ] Có max holding/time stop.
- [ ] Có action `CONSIDER_BUY`, `WAIT_FOR_ENTRY` hoặc `DO_NOT_CHASE`.
- [ ] Có data timestamp và signal date.
- [ ] Có audit trace và rejection reason.

### Position review

- [ ] Có giá vốn và quantity.
- [ ] Có HOLD/RAISE_STOP/REDUCE/EXIT.
- [ ] Exit dựa trên strategy gốc hoặc explicit fallback policy.
- [ ] Không để LLM tự tạo stop/target.

### Product readiness

- [ ] Lịch sử recommendation giữ cả thành công và thất bại.
- [ ] Actionable và research được phân biệt rõ trên UI.
- [ ] Có disclosure và không cam kết lợi nhuận.
- [ ] Shadow beta hoàn thành trước user beta.

## 19. Các rủi ro chính

| Rủi ro | Tác động | Cách kiểm soát |
|---|---|---|
| Survivorship bias của current VN100 | Kết quả lịch sử bị lạc quan | Ghi caveat, xây point-in-time universe khi có dữ liệu |
| Backtest/daily contract lệch nhau | Khuyến nghị thật không giống nghiên cứu | Adapter parity và golden replay tests |
| Ba Flow variants bị đếm trùng | Confidence giả tạo | Collapse theo family |
| LLM hallucination | Con số/lý do sai | Structured inputs, no numeric authority, final rule gate |
| Dữ liệu stale hoặc sai đơn vị | Recommendation nguy hiểm | Data quality hard gate |
| Mua đuổi T+1 | Reward/risk xấu | Entry-zone state và `DO_NOT_CHASE` |
| Overfitting classic strategies | Research result không bền | Shadow lane và promotion checklist |
| User hiểu confidence như xác suất thắng | Kỳ vọng sai | Diễn giải confidence là evidence/consensus quality |
| Recommendation không phù hợp danh mục | Tăng concentration risk | Position/portfolio suitability phase |

## 20. Quyết định kiến trúc đã khóa

1. Repo sản phẩm độc lập với repo nghiên cứu.
2. Universe mặc định là VN100.
3. `vnstock_data` Unified UI nằm sau adapter.
4. Deterministic strategy/risk engines sở hữu các con số.
5. LangGraph điều phối workflow và audit.
6. LLM chỉ phân tích, phản biện và giải thích.
7. Final gate là rule-based.
8. Flow variants được collapse thành một family vote.
9. Classic/Hostile bắt đầu ở research lane.
10. Recommendation thất bại không bị xóa khỏi lịch sử.
11. Xây adapter parity trước UI lớn và trước agent graph phức tạp.

## 21. Definition of Done cho MVP đầu tiên

MVP đầu tiên được xem là hoàn thành khi một người dùng nội bộ có thể:

1. Mở dashboard sau EOD.
2. Thấy một danh sách VN100 ngắn được phân loại actionable/research.
3. Hiểu vùng mua, invalidation, target, thời hạn và lý do.
4. Nhập một vị thế đang nắm giữ và nhận HOLD/RAISE_STOP/REDUCE/EXIT.
5. Xem data timestamp, strategy source và audit trace.
6. Mở lịch sử để thấy recommendation trước đây đã diễn biến ra sao.

Đồng thời đội phát triển phải có thể tái tạo mọi recommendation từ snapshot, strategy version,
policy version và graph version đã lưu.
