# Benchmark & Observability Report — Day 14

**Họ tên:** Vu Trong Thang · **MSSV:** 2A202604022
**Ngày chạy:** 2026-11-26
**Môi trường:** Windows, Python 3.13.17; phần develop dùng mock LLM local, phần production chạy bằng Docker Compose.

> Số liệu hiệu năng và eval trong các mục 2–3 được lấy từ JSON trong
> `06-lab-complete/benchmark-observability/develop/reports/`. Các mục production
> (Grafana, Jaeger, Prometheus, Locust) được chạy trong CP8; kết quả thực tế ghi ở mục 4–5.

---

## 1. SLO của agent

| SLI | SLO | Lý do chọn ngưỡng này |
|---|---|---|
| p95 latency `/ask` | ≤ 500 ms | Ngưỡng mặc định của `load_test.py`; bảo vệ trải nghiệm của phần lớn request thay vì chỉ dựa vào average. |
| Error rate `/ask` | ≤ 2% | Ngưỡng mặc định của `load_test.py`, cao hơn lỗi upstream mock khoảng 1% để có một error budget nhỏ. |
| Accuracy trên golden dataset | ≥ 80% cho eval thường; **100% cho quality gate cuối CP7** | Eval thường dùng mặc định của script; yêu cầu cuối CP7 kiểm tra nghiêm ngặt bằng `--min-accuracy 1.0`. |

---

## 2. Benchmark hiệu năng (develop, `load_test.py`)

### 2.1 Concurrency vs latency (agent v2)

Mỗi mức gửi 300 request; các giá trị dưới đây khớp với JSON report tương ứng.

| Concurrency | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | SLO |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 3.94 | 203.1 | 234.5 | 1710.4 | 1.67% | PASS |
| 10 | 42.49 | 201.0 | 233.8 | 1704.0 | 1.33% | PASS |
| 50 | 103.06 | 208.9 | 284.3 | 1715.1 | 2.00% | PASS |
| 100 | 47.80 | 508.4 | 4267.1 | 4660.6 | 1.00% | FAIL (p95) |

**JSON:** [c1](06-lab-complete/benchmark-observability/develop/reports/load_v2_c1.json),
[c10](06-lab-complete/benchmark-observability/develop/reports/load_v2_c10.json),
[c50](06-lab-complete/benchmark-observability/develop/reports/load_v2_c50.json),
[c100](06-lab-complete/benchmark-observability/develop/reports/load_v2_c100.json).

**Nhận xét:** RPS không tăng tuyến tính theo concurrency. RPS tăng từ 3.94 ở concurrency 1 lên 103.06 ở 50, nhưng giảm còn 47.80 ở 100; ở mức 100, p95 đạt 4267.1 ms và vượt SLO. Kết quả cho thấy thêm concurrency có thể làm tăng hàng đợi/contention thay vì tăng throughput, nhất là khi chỉ chạy một agent local.

### 2.2 Tail latency

Các lần chạy đều gửi 300 request với concurrency 20.

| `MOCK_SLOW_RATE` | avg (ms) | p95 (ms) | p99 (ms) |
|---:|---:|---:|---:|
| 0 | 200.7 | 232.1 | 237.1 |
| 0.03 (mặc định) | 227.7 | 236.5 | 1696.3 |
| 0.1 | 326.0 | 1694.9 | 1723.8 |

**JSON:** [slow 0](06-lab-complete/benchmark-observability/develop/reports/load_v2_slow_0.json),
[slow 0.03](06-lab-complete/benchmark-observability/develop/reports/load_v2_slow_0.03.json),
[slow 0.1](06-lab-complete/benchmark-observability/develop/reports/load_v2_slow_0.1.json).

**Nhận xét:** p99 nhạy nhất khi slow rate tăng từ 0 lên 0.03: average chỉ tăng 27.0 ms và p95 tăng 4.4 ms, còn p99 tăng lên 1696.3 ms. Ở slow rate 0.1, khoảng 10% request chậm khiến cả p95 cũng lên 1694.9 ms, dù average là 326.0 ms. SLO không nên chỉ dựa trên average vì nó che khuất nhóm request có tail latency rất cao; p95/p99 thể hiện rõ hơn trải nghiệm của người dùng bị ảnh hưởng.

---

## 3. Benchmark chất lượng (develop, `eval/run_eval.py`)

| Chỉ số | Agent v1 | Agent v2 | Agent v2 (sau khi sửa KB) |
|---|---:|---:|---:|
| Accuracy | 4.3% (1/23) | 91.3% (21/23) | 100.0% (23/23) |
| Avg tokens / câu | 57.4 | 109.1 | 112.6 |
| Tổng cost (USD) | 0.000408 | 0.000762 | 0.000781 |
| Cost / câu đúng (USD) | 0.00040815 | 0.00003627 | 0.00003397 |
| Quality gate | FAIL (ngưỡng 80%) | PASS (ngưỡng 80%, không regression) | **PASS** (ngưỡng 100%, không regression) |

**JSON:** [eval v1](06-lab-complete/benchmark-observability/develop/reports/eval_v1.json),
[eval v2](06-lab-complete/benchmark-observability/develop/reports/eval_v2.json),
[eval v2 sau sửa KB](06-lab-complete/benchmark-observability/develop/reports/eval_v2_fixed.json).

**Những câu v2 trả lời sai ban đầu và cách đã sửa:**

| ID | Keyword bị thiếu | Đã sửa gì trong `KNOWLEDGE_BASE` |
|---|---|---|
| `security-02` | `token`, `hết hạn`, `chữ ký` | Thêm kiến thức kích hoạt theo JWT/API key, nêu token JWT có chữ ký và thời hạn hết hạn, đối chiếu với API key tĩnh. |
| `scaling-03` | `cpu`, `memory`, `custom metrics` | Thêm kiến thức kích hoạt theo HPA/Kubernetes/scale, liệt kê CPU, memory và custom metrics. |

**Trade-off chất lượng / chi phí / latency:** v2 ban đầu tăng accuracy từ 4.3% lên 91.3%, đồng thời dùng 109.1 token/câu so với 57.4 ở v1 và tốn tổng cộng khoảng 1.87 lần chi phí trên cùng dataset. Tuy nhiên, cost trên mỗi câu đúng giảm từ $0.00040815 xuống $0.00003627 vì v2 trả lời đúng nhiều câu hơn. Sau khi bổ sung KB, v2 đạt 23/23; chi phí trên mỗi câu đúng là $0.00003397. Eval chỉ có 23 câu nên p95 latency của eval là mẫu nhỏ, không dùng thay load test để kết luận hiệu năng.

**Dùng exit code để chặn merge CI:** `run_eval.py` trả exit code `0` khi accuracy đạt `--min-accuracy` và không có regression so với `--baseline`; trả `1` nếu một trong hai điều kiện không đạt. CI có thể chạy eval trong một step và cấu hình branch protection yêu cầu job đó phải pass trước khi merge. Ví dụ command cho quality gate cuối:

```bash
python eval/run_eval.py --url http://localhost:8002 --min-accuracy 1.0 \
  --baseline reports/eval_v2.json --out reports/eval_v2_fixed.json
```

---

## 4. Observability stack (production)

Observability stack chạy bằng Docker Compose với ba agent instances trong các thí nghiệm CP8.

### 4.1 Screenshot

- [x] [Dashboard Grafana khi đang có tải](screenshots/grafana-dashboard.png).
- [x] [Trace chậm trong Jaeger](screenshots/jaeger-slow-trace.png) — trace `a9a653ff8d5ee8c814bd316a22570f38`.
- [x] [Trace lỗi trong Jaeger](screenshots/jaeger-error-trace.png) — trace `6906dc5d4920beea7fa3177e1b6e95e5`.
- [x] [Prometheus alert đang firing](screenshots/prometheus-alert-firing.png) — `AgentHighErrorRate` và `LLMCostBurnRateHigh`.

### 4.2 Thí nghiệm "phá hệ thống"

| # | Thay đổi | Alert nào firing | Thời gian từ lúc đổi → firing | Panel nào phản ánh rõ nhất |
|---|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.2`, tải Locust 100 users | `AgentHighErrorRate` (giá trị khoảng 18.9%; ngưỡng >5%). `LLMCostBurnRateHigh` cũng đang firing. | 85.5 giây; phát hiện lúc `2026-11-26T10:41:25Z` (đổi cấu hình lúc `10:39:59Z`). | Error rate và danh sách Alerts của Prometheus. |
| B | `MOCK_SLOW_RATE=0.3`, tải Locust 100 users | `AgentHighLatencyP95` (p95 khoảng 1.91 giây; ngưỡng >1 giây). `LLMCostBurnRateHigh` cũng firing. | 145.6 giây; phát hiện lúc `2026-11-26T10:46:09Z` (đổi cấu hình lúc `10:43:43Z`). | p95 latency và danh sách Alerts của Prometheus. |
| C | `LLM_MODEL=mock-llm-large` | Chưa chạy — đã đủ hai thí nghiệm bắt buộc. | — | — |
| D | Pause một instance | Chưa chạy — đã đủ hai thí nghiệm bắt buộc. | — | — |
| E | `AGENT_VERSION=v1` | Chưa chạy — đã đủ hai thí nghiệm bắt buộc. | — | — |

Đổi `AGENT_VERSION=v1` có thể làm chất lượng câu trả lời giảm mà không kích hoạt alert hạ tầng, vì metrics này không đo accuracy. Phát hiện regression bằng golden-dataset eval và quality gate trong CI trước khi merge/deploy. Alert rules đã được kiểm tra bằng `promtool test rules`; kết quả: `SUCCESS`.

### 4.3 Debug bằng trace

Đối chiếu JSON log với Jaeger bằng `trace_id`:

- **Trace chậm** `a9a653ff8d5ee8c814bd316a22570f38`: toàn trace khoảng 1.7 giây; span `chat mock-llm-small` khoảng 1.7 giây, trong khi `agent.retrieve_context` khoảng 21 ms. Phần lớn độ trễ nằm ở lời gọi LLM.

  ```json
  {"ts": "2026-11-26T10:44:04.454115+00:00", "level": "INFO", "service": "observable-agent", "instance": "f51169005e87", "event": "llm_call", "trace_id": "a9a653ff8d5ee8c814bd316a22570f38", "span_id": "9f2d6ea55dfde61e", "request_id": "94abfbd1e655", "model": "mock-llm-small", "agent_version": "v2", "input_tokens": 81, "output_tokens": 46, "cost_usd": 4E-05, "llm_ms": 1679.1}
  ```

- **Trace lỗi** `6906dc5d4920beea7fa3177e1b6e95e5`: `POST /ask` trả HTTP 503; trace khoảng 105 ms và log ghi nhận lỗi upstream LLM.

  ```json
  {"ts": "2026-11-26T10:44:13.009625+00:00", "level": "INFO", "service": "observable-agent", "instance": "79e9d9c83cf4", "event": "llm_error", "trace_id": "6906dc5d4920beea7fa3177e1b6e95e5", "span_id": "e3f7581b1c209ad2", "request_id": "d36b77dbf8de", "error": "Upstream LLM error: 503 Service Unavailable (mock)"}
  ```

---

## 5. Benchmark scaling (production, Locust headless)

Locust chạy 100 users, spawn rate 10 users/giây trong 2 phút; cấu hình mặc định có mock upstream error khoảng 1%.

| Số instance | Requests | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 7,814 | 65.64 | 200 | 410 | 1,700 | 72 (0.92%) |
| 3 | 7,749 | 65.13 | 190 | 320 | 1,700 | 63 (0.81%) |

**CSV:** [scale 1](benchmark-results/scale_1_stats.csv), [scale 3](benchmark-results/scale_3_stats.csv).

**Giải thích kết quả:** Từ 1 lên 3 instances, RPS gần như không đổi (65.64 xuống 65.13, khoảng −0.8%), p95 cải thiện 90 ms (410 xuống 320 ms), nhưng p99 giữ ở 1,700 ms. Điều này cho thấy scale ngang cải thiện p95 trong phép đo này nhưng không loại bỏ tail latency; trace chậm cho thấy span LLM chiếm gần toàn bộ 1.7 giây, còn retrieval chỉ khoảng 21 ms. Locust kết thúc với exit code 1 vì các mock 5xx (72 và 63 failures); các CSV vẫn ghi đủ số liệu thực tế, không xem các lượt chạy là zero-failure PASS.

---

## 6. Kết luận

- 4 điều học được về benchmark:
  1. RPS không nhất thiết tăng theo concurrency; mức concurrency 100 trong lần đo này làm p95 vượt SLO.
  2. Một nhóm request chậm nhỏ có thể làm p99 tăng mạnh dù average và p95 gần như không đổi; dùng percentile để đặt SLO giúp nhìn thấy tail latency.
  3. Eval cố định giúp so sánh chất lượng và regression; cần cân nhắc cost/câu đúng thay vì chỉ cost/request.
  4. Trong lần Locust này, 3 instances giảm p95 nhưng không tăng throughput; cần theo dõi span LLM và p99 để tìm nút thắt thay vì giả định thêm instances luôn tăng RPS.
- Nếu đưa agent này lên production thật, nên bổ sung metric/alert cho thời gian chờ hàng đợi, tỷ lệ timeout theo dependency, tỷ lệ chất lượng eval theo category và tốc độ tiêu thụ ngân sách.
