# Trading Advisor MVP

Sản phẩm hỗ trợ nhà đầu tư trả lời hai câu hỏi thực tế:

1. Hôm nay cổ phiếu nào **có thể xem xét mua**, ở vùng nào và khi nào không nên mua đuổi?
2. Với cổ phiếu đang nắm giữ, khi nào nên **giữ, giảm tỷ trọng hoặc bán**?

Đây là repo sản phẩm độc lập. Nó không sinh code giao dịch và không để LLM tự quyết định
giá mua/bán. Strategy engines tạo tín hiệu có cấu trúc; LangGraph điều phối kiểm tra dữ
liệu, đồng thuận, risk gate và audit.

## Nguyên tắc MVP

- Universe mặc định: VN100.
- Tín hiệu sau close T chỉ có hiệu lực từ T+1.
- Flow/Core là nguồn actionable; classic strategies bắt đầu ở research/shadow lane.
- Ba biến thể Flow chỉ tạo một phiếu strategy-family, tránh đếm trùng.
- Mỗi recommendation có entry zone, invalidation, target, thời hạn và audit trace.
- Dữ liệu stale hoặc risk gate không đạt thì không xuất khuyến nghị hành động.

## Chạy nhanh

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m trading_advisor
pytest
```

Demo dùng dữ liệu giả lập có chủ đích để kiểm tra pipeline, không gọi API và không phải
khuyến nghị đầu tư.

Đường chạy hằng ngày (khuyến nghị) đọc export bất biến đã được repo nghiên cứu ký
bằng checksum:

```powershell
python -m trading_advisor `
  --product-export C:\Users\NC\Desktop\AI-Trading-Assistant\product_exports
```

CLI chỉ chạy LangGraph sau khi kiểm tra contract version, trạng thái `COMPLETE`,
checksum, market date và price coverage. Output nằm trong
`reports/ingested/<market-date>/<run-id>/`.

User feed chỉ chấp nhận `product_scope=live_mvp_only`: Core MVP9 rank-2 và
primary Flow V2 live. Classic, Hostile, baseline/tiered comparison sleeves bị
loại khỏi product feed; ngày không có live MVP signal sẽ hiển thị danh sách rỗng.

UI có tab lịch sử 92 ngày từ backtest Core/Flow đã kiểm chứng. Các lệnh này mang
nhãn display-only, không tham gia recommendation hiện tại và không phải lệnh broker.

Đường replay/parity dành cho nghiên cứu:

```powershell
python -m trading_advisor `
  --legacy-root C:\Users\NC\Desktop\AI-Trading-Assistant `
  --as-of 2026-06-20
```

Tùy chọn `--legacy-root` chỉ đọc dữ liệu Parquet từ repo cũ và chạy bản strategy
đã port để đối chiếu. Nó không phải đường production hằng ngày.

## Cấu trúc

```text
trading_advisor/
  adapters/       # Cổng vào strategy engines và vnstock_data
  data/           # Universe và snapshot boundaries
  domain/         # Hợp đồng dữ liệu bất biến
  graph/          # LangGraph recommendation workflow
  portfolio/      # Deterministic position exit policy
  services/       # Aggregation và rule-based risk gate
  strategies/     # Core MVP9, Flow V2, Classic, Hostile engines
tests/            # Contract và graph tests
docs/             # Kiến trúc và quyết định sản phẩm
```

## Chạy UI demo local

```powershell
cd C:\Users\NC\Desktop\trading_advisor
~\.venv\Scripts\python.exe -m streamlit run trading_advisor\ui\app.py
```

Mở `http://localhost:8501`. UI mặc định đọc batch tại
`C:\Users\NC\Desktop\AI-Trading-Assistant\product_exports\LATEST`, xác minh manifest
và checksum rồi mới chạy LangGraph.

Lưu ý: phiên bản hiện tại dùng tín hiệu EOD và giá close trong snapshot. Nút làm
mới chỉ nhận batch EOD mới; chưa gọi API giá realtime và chưa tạo tín hiệu intraday.
