# Day 14 Lab - Mission Answers

## CP0: Setup

- Repository: `K5-L3B-DAY14-VuTrongThang-2A202604022-Deployment-Benchmark-Observability`; verified as a public fork on GitHub.
- Environment: Python 3.13.17, Docker Compose v5.7.0. `docker run --rm hello-world` completed successfully.

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns trong `develop/app.py`

1. **API key hardcode:** `OPENAI_API_KEY` được gán trực tiếp trong code, dòng 17. Nếu repo bị công khai, secret bị lộ và cần được thu hồi/đổi ngay. [develop/app.py, dòng 17](./01-localhost-vs-production/develop/app.py#L17)
2. **Thông tin database hardcode:** `DATABASE_URL` chứa username/password và địa chỉ database cố định ở dòng 18. Cấu hình môi trường và thông tin xác thực không nên lưu trong source code. [develop/app.py, dòng 18](./01-localhost-vs-production/develop/app.py#L18)
3. **Cấu hình hardcode, debug luôn bật:** `DEBUG = True` và `MAX_TOKENS = 500` nằm trực tiếp trong file, không đọc từ environment variables. [develop/app.py, dòng 20](./01-localhost-vs-production/develop/app.py#L20)
4. **Dùng `print()` và log lộ secret:** endpoint ghi câu hỏi/response bằng `print()` và còn in API key ra log. Log có thể được lưu hoặc gửi tới hệ thống tập trung nên không được chứa secret. [develop/app.py, dòng 32](./01-localhost-vs-production/develop/app.py#L32) [develop/app.py, dòng 34](./01-localhost-vs-production/develop/app.py#L34)
5. **Không có health check:** không khai báo `GET /health`, vì vậy platform không có endpoint để kiểm tra process còn sống. [develop/app.py, dòng 42](./01-localhost-vs-production/develop/app.py#L42)
6. **Không xử lý graceful shutdown:** không có lifecycle/shutdown handler để phối hợp khi process nhận tín hiệu tắt.
7. **Chỉ bind `localhost`:** server không nhận kết nối từ bên ngoài container/máy, gây khó khăn khi deploy. [develop/app.py, dòng 51](./01-localhost-vs-production/develop/app.py#L51)
8. **Port cố định:** luôn dùng port 8000, không đọc `PORT` do nền tảng cloud cung cấp. [develop/app.py, dòng 52](./01-localhost-vs-production/develop/app.py#L52)
9. **Reload luôn bật:** `reload=True` là chế độ phục vụ phát triển, không phù hợp khi chạy production. [develop/app.py, dòng 53](./01-localhost-vs-production/develop/app.py#L53)

### Exercise 1.2: Chạy bản develop và kiểm tra API

Đã cài đúng dependencies trong virtualenv tạm ngoài repository và chạy `develop/app.py`. Môi trường Python ban đầu thiếu FastAPI; lần gọi đầu tiên gặp `UnicodeEncodeError` khi Windows console dùng CP1252 để in câu trả lời tiếng Việt. Không sửa code mẫu; chạy lại với output UTF-8 thì API hoạt động.

Lệnh kiểm tra đã dùng:

```bash
curl -i -X POST "http://localhost:8000/ask?question=Hello"
```

Kết quả chạy lại: **HTTP 200 OK**, JSON:

```json
{"answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."}
```

Kiểm tra health endpoint trên bản develop:

```bash
curl -i http://localhost:8000/health
```

Kết quả: **HTTP 404 Not Found** — bản develop không khai báo endpoint này, đúng với anti-pattern trong bài.

### Exercise 1.3: So sánh develop và production

Đã chạy bản production: `GET /health` trả **200** với trạng thái `ok`; `GET /ready` trả **200** với `{"ready":true}`; `POST /ask` với JSON hợp lệ trả **200**. Không yêu cầu thay đổi code mẫu.

| Tính năng | Develop | Production | Vì sao quan trọng |
|---|---|---|---|
| Cấu hình và secrets | Key, database URL, debug, token limit hardcode. [develop/app.py, dòng 17–22](./01-localhost-vs-production/develop/app.py#L17) | `config.py` lấy host, port, debug, environment, key và các giá trị khác từ environment variables. [production/config.py, dòng 17–34](./01-localhost-vs-production/production/config.py#L17) | Có thể cấu hình riêng cho dev/staging/prod; không commit credential vào repository. |
| Logging | `print()` và in cả API key. [develop/app.py, dòng 32–38](./01-localhost-vs-production/develop/app.py#L32) | Dùng logging có format JSON; log request/response không ghi secret. [production/app.py, dòng 27–32](./01-localhost-vs-production/production/app.py#L27) [production/app.py, dòng 110–122](./01-localhost-vs-production/production/app.py#L110) | Log có cấu trúc dễ tìm kiếm/giám sát; tránh rò rỉ thông tin xác thực. |
| Health/readiness | Không có `/health` hoặc `/ready`; kiểm tra `/health` thực tế trả 404. | `/health` cung cấp liveness; `/ready` kiểm tra ứng dụng đã sẵn sàng nhận traffic chưa. [production/app.py, dòng 135–161](./01-localhost-vs-production/production/app.py#L135) | Health check giúp platform phát hiện process lỗi; readiness giúp tránh gửi traffic khi ứng dụng chưa sẵn sàng. |
| Shutdown | Không có xử lý shutdown rõ ràng. | Có FastAPI lifespan để chạy startup/shutdown và handler ghi nhận SIGTERM; Uvicorn xử lý việc shutdown server. [production/app.py, dòng 39–67](./01-localhost-vs-production/production/app.py#L39) [production/app.py, dòng 180–189](./01-localhost-vs-production/production/app.py#L180) | Khi nhận SIGTERM, server nên ngừng nhận traffic mới và cho request đang xử lý có cơ hội hoàn tất thay vì bị ngắt đột ngột. |
| Bind/port/reload | Bind `localhost`, port cố định 8000, reload luôn bật. [develop/app.py, dòng 49–54](./01-localhost-vs-production/develop/app.py#L49) | Mặc định bind `0.0.0.0`, port lấy từ `PORT`, reload chỉ bật khi `DEBUG=true`. [production/config.py, dòng 17–19](./01-localhost-vs-production/production/config.py#L17) [production/app.py, dòng 192–199](./01-localhost-vs-production/production/app.py#L192) | Có thể nhận traffic qua container/load balancer và tương thích port do cloud platform cấp. |
| Request `/ask` | Nhận `question` qua query string. | Nhận JSON body và kiểm tra trường `question` trước khi xử lý. | API có hợp đồng đầu vào rõ ràng, có thể báo lỗi khi thiếu dữ liệu. |

**Giải thích bắt buộc**

- **Hardcode secret nguy hiểm:** secret nằm trong source có thể bị lộ khi push repo, chụp code/log hoặc chia sẻ bản build. Xóa khỏi file sau khi lộ không đủ; cần thu hồi/rotate key và chuyển secret sang environment/secret manager.
- **Health check:** `/health` là liveness — cho biết process còn sống; `/ready` là readiness — cho biết app đã sẵn sàng nhận request. Trong lần chạy này, develop trả 404 cho `/health`, còn production trả 200 cho cả hai endpoint.
- **Graceful shutdown:** khi platform gửi SIGTERM, server cần dừng an toàn thay vì kết thúc đột ngột, để request đang xử lý có thể hoàn tất. Bản production dùng FastAPI lifespan và để Uvicorn điều phối shutdown; bài CP1 chỉ kiểm tra/đối chiếu hành vi và code, không sửa phần này.

### Tự kiểm tra CP1

- [x] Đã nêu ít nhất 5 anti-pattern, có dẫn dòng code.
- [x] Đã chạy API develop; lần chạy thành công trả HTTP 200.
- [x] Đã kiểm tra `/health` của develop và ghi nhận HTTP 404.
- [x] Đã chạy API production; `/health`, `/ready`, `/ask` trả HTTP 200 với request hợp lệ.
- [x] Đã hoàn thành bảng so sánh và giải thích hardcode secret, health check, graceful shutdown.

## Part 2: Docker

### Exercise 2.1: Câu hỏi về Dockerfile develop

1. **Base image:** `python:3.11` — bản Python đầy đủ, không phải bản slim. [develop/Dockerfile, dòng 8](./02-docker/develop/Dockerfile#L8)
2. **Working directory:** `/app`, được thiết lập bằng `WORKDIR`. [develop/Dockerfile, dòng 11](./02-docker/develop/Dockerfile#L11)
3. **Vì sao copy `requirements.txt` trước source:** Docker cache mỗi instruction thành layer. Dependencies thường ít đổi hơn source; nếu chỉ code thay đổi thì layer cài package được tái sử dụng, không phải cài lại toàn bộ requirements. [develop/Dockerfile, dòng 13–17](./02-docker/develop/Dockerfile#L13)
4. **`CMD` và `ENTRYPOINT`:** `CMD` cung cấp lệnh/đối số mặc định và có thể bị thay thế khi chạy `docker run`. `ENTRYPOINT` định nghĩa executable chính của container; `CMD` thường làm đối số mặc định cho entrypoint và muốn thay entrypoint phải dùng `--entrypoint`. Dockerfile develop hiện dùng `CMD ["python", "app.py"]`. [develop/Dockerfile, dòng 29–30](./02-docker/develop/Dockerfile#L29)

### Exercise 2.2: Build và chạy image develop

Build từ **gốc repo** vì các đường dẫn `COPY` trong Dockerfile tính từ build context gốc:

```bash
docker build -f 02-docker/develop/Dockerfile -t k5-day14-agent-develop .
docker run -d --name k5-day14-agent-develop -p 8000:8000 k5-day14-agent-develop
```

Container chạy trạng thái `Up`, map `0.0.0.0:8000->8000/tcp`. Đã kiểm tra:

```bash
curl -i -X POST "http://localhost:8000/ask?question=Hello"
curl -i http://localhost:8000/health
```

Cả hai trả **HTTP 200**; `/ask` trả JSON có trường `answer`. Container develop được dừng/xóa sau khi kiểm tra.

### Exercise 2.3: Build multi-stage production và đo image

Stage 1 (`builder`) dùng `python:3.11-slim`, cài build tools và requirements. Stage 2 (`runtime`) bắt đầu từ image slim sạch, chỉ copy dependencies đã cài và source cần chạy; stage builder không được đưa vào image cuối. Bản runtime cũng chạy bằng user không phải root và có `HEALTHCHECK`. [production/Dockerfile, dòng 16–29](./02-docker/production/Dockerfile#L16) [production/Dockerfile, dòng 36–72](./02-docker/production/Dockerfile#L36)

Build:

```bash
docker build -f 02-docker/production/Dockerfile -t k5-day14-agent-production .
docker images k5-day14-agent-develop
docker images k5-day14-agent-production
```

Số đo thực tế trên Docker Desktop Linux/amd64:

| Image | `docker images` — Disk usage | Content size |
|---|---:|---:|
| `k5-day14-agent-develop:latest` | 1.67 GB | 426 MB |
| `k5-day14-agent-production:latest` | 240 MB | 57.4 MB |

Để tính tỷ lệ giảm theo cùng trường kích thước image, dùng giá trị `Size` từ `docker image inspect`:

- Develop: 1,667,792,381 bytes
- Production: 239,815,606 bytes
- Giảm: `(1,667,792,381 - 239,815,606) / 1,667,792,381 × 100` = **85.62%**

Docker Hub ban đầu trả HTTP 429 khi tải `python:3.11`. Để tiếp tục mà không sửa Dockerfile, đã tải các base image Python official từ mirror công khai `mirror.gcr.io` và gắn tag local theo đúng tên base image mà Dockerfile yêu cầu; cả hai image sau đó build thành công.

### Exercise 2.4: Docker Compose stack

Đã tạo tạm `.env.local` rỗng theo lưu ý K5, rồi chạy Compose với tên project riêng:

```bash
docker compose -p k5-day14-docker \
  -f 02-docker/production/docker-compose.yml up -d --build
docker compose -p k5-day14-docker \
  -f 02-docker/production/docker-compose.yml ps
```

Cả 4 service đã khởi động: `agent` **healthy**, `redis` **healthy**, `qdrant` **healthy**, `nginx` **Up**. Đã gửi request JSON qua Nginx:

```http
POST http://localhost/ask
Content-Type: application/json

{"question":"Hello"}
```

Kết quả: **HTTP 200**. `GET http://localhost/health` qua Nginx cũng trả **HTTP 200**.

Sơ đồ service của stack đã chạy:

```text
Client
  │ HTTP :80
  ▼
Nginx (reverse proxy; chuyển request tới agent:8000)
  │
  ├── Agent (FastAPI, port 8000 trong internal network)
  │     ├── Redis (port 6379; volume redis_data)
  │     └── Qdrant (port 6333; volume qdrant_data)
  ├── Redis
  └── Qdrant

Các service giao tiếp qua Docker bridge network `internal`. Compose có publish host port 443, nhưng cấu hình Nginx hiện tại chỉ lắng nghe port 80; HTTPS/TLS chưa được cấu hình.
```

Nginx proxy tới upstream `agent:8000`; agent phụ thuộc Redis và Qdrant healthy. Compose publish host ports 80/443, nhưng Nginx hiện chỉ lắng nghe HTTP port 80; Redis và Qdrant chỉ nằm trong network nội bộ. [docker-compose.yml, dòng 22–51](./02-docker/production/docker-compose.yml#L22) [docker-compose.yml, dòng 56–84](./02-docker/production/docker-compose.yml#L56) [docker-compose.yml, dòng 89–114](./02-docker/production/docker-compose.yml#L89) [nginx.conf, dòng 14–21](./02-docker/production/nginx/nginx.conf#L14)

**Lưu ý khi đọc kết quả:** Compose mặc định khởi chạy **1 agent**; comment “2 replicas” ở đầu file không có cấu hình scale tương ứng. Bài CP2 không yêu cầu thay đổi file để scale. Docker Compose có cảnh báo `version` trong YAML đã obsolete, nhưng bỏ qua thuộc tính này và stack vẫn chạy bình thường.

Stack đã được dừng; volumes và file `.env.local` tạm đã được dọn sau khi kiểm tra.

### Tự kiểm tra CP2

- [x] Trả lời đủ 4 câu hỏi Dockerfile.
- [x] Build và chạy container develop; API và health endpoint đều trả HTTP 200.
- [x] Build hai image, đo bằng `docker images` và tính phần trăm giảm từ byte size thực tế.
- [x] Chạy đủ 4 service Compose, kiểm tra trạng thái và gọi API qua Nginx thành công.
- [x] Ghi sơ đồ service và vai trò các kết nối chính.

## Part 3: Cloud Deployment

### Exercise 3.1: Deploy Railway

Đã deploy code từ `06-lab-complete/` lên Railway (không dùng app mẫu `03-cloud-deployment/`). Railway project `k5-day14-final-agent` có service `agent` và Redis service `Redis`; deployment hiển thị **Active**.

- **Public URL:** https://agent-production-8c0d2aa7.up.railway.app
- **Biến đã cấu hình:** `PORT=8000`, `ENVIRONMENT=production`, `RATE_LIMIT_PER_MINUTE=10`, `DAILY_BUDGET_USD=1.0`; `REDIS_URL` dùng Railway reference `${{Redis.REDIS_URL}}`.
- `AGENT_API_KEY` do người dùng tạo và cấu hình trực tiếp trên Railway; giá trị không được lưu trong source, tài liệu hay chat.
- **Bốn kiểm tra CP6 thực tế:** `GET /health` → **200**; `GET /ready` → **200**; `POST /ask` không có key → **401**; `POST /ask` với key cấu hình hợp lệ → **200**. Lệnh có key chạy qua `railway run` để lấy biến vào process kiểm thử mà không in key.
- Ảnh deployment ban đầu (trước khi cấu hình key, `/ask` 401): [screenshots/railway-dashboard.png](./screenshots/railway-dashboard.png); ảnh deployment hiện tại và request authenticated trả 200: [screenshots/railway-tests.png](./screenshots/railway-tests.png).
- Railway CLI cảnh báo `railway.toml` Config as Code hiện dùng sẽ còn được hỗ trợ tới **2026-12-01**; deploy lần này thành công, nhưng lần redeploy sau mốc đó có thể cần chuyển sang IaC mới của Railway.

### Exercise 3.2: So sánh Railway và Render

`railway.toml` cấu hình Railway bằng TOML: chọn Dockerfile builder, khai báo `Dockerfile`, health check `/health`, timeout và restart policy. `render.yaml` là Blueprint YAML của Render: khai báo web service Docker, Docker context, health check và danh sách environment variables; `AGENT_API_KEY`/`REDIS_URL` được đánh dấu `sync: false` để nhập ngoài source. File Render hiện tại không tạo Redis service, nên nếu chọn Render phải provision Redis riêng và đặt `REDIS_URL`; Railway deployment lần này dùng `${{Redis.REDIS_URL}}` để tham chiếu Redis cùng project.

### Exercise 3.3: Tóm tắt pipeline Cloud Run

Cloud Build chạy tests trước; khi tests qua, build Docker image với tag commit và `latest`, rồi push image lên registry. Bước cuối deploy image theo commit lên Cloud Run ở `asia-southeast1`, cấu hình public ingress, giới hạn min/max instances và tài nguyên. `service.yaml` mô tả service/IaC, concurrency, secrets từ Secret Manager và liveness/startup probes. Exercise này được phân tích từ YAML; không deploy GCP.

## Part 4: API Security

### Exercise 4.1: API key authentication

Bản develop lấy key từ `AGENT_API_KEY` (nếu không đặt sẽ dùng demo fallback) và kiểm tra qua dependency `verify_api_key` trên `POST /ask`. Thiếu key trả **401**, key đúng cho qua, key sai trả **403** theo đúng implementation hiện có. [develop/app.py, dòng 35–54](./04-api-gateway/develop/app.py#L35) [develop/app.py, dòng 67–70](./04-api-gateway/develop/app.py#L67)

Đã chạy app với `AGENT_API_KEY` theo lưu ý K5 số 6 và kiểm tra bằng `curl -i`. API key không được ghi lại trong câu trả lời:

```text
$ curl -i -X POST http://localhost:8000/ask
HTTP/1.1 401 Unauthorized
content-type: application/json

{"detail":"Missing API key. Include header: X-API-Key: <your-key>"}
```

```text
PS> $env:AGENT_API_KEY = '<API_KEY>'
PS> '{"question":"Hello"}' | curl.exe -i -X POST http://localhost:8000/ask `
      -H "X-API-Key: $env:AGENT_API_KEY" -H "Content-Type: application/json" `
      --data-binary '@-'
HTTP/1.1 200 OK
content-type: application/json

{"question":"Hello","answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."}
```

Đã thử thêm key sai: **HTTP 403 Forbidden**, body `{"detail":"Invalid API key."}`. Muốn rotate key, tạo key mới, cập nhật biến môi trường trên nơi chạy app rồi restart/redeploy; thu hồi key cũ. Không dùng key in ra console bởi bản develop hiện có dòng `print` key lúc khởi động — chỉ dùng key demo cho bài lab. [develop/app.py, dòng 91–93](./04-api-gateway/develop/app.py#L91)

### Exercise 4.2: JWT authentication

Theo lưu ý K5, lấy JWT từ **`POST /auth/token`** với `student` / `demo123`; không dùng đường dẫn `/token` hay thông tin đăng nhập cũ trong `CODE_LAB.md`. Token được tạo bằng HS256, chứa subject/role/expiry (60 phút); request tới `/ask` gửi `Authorization: Bearer <token>` và server xác minh chữ ký/expiry. [production/app.py, dòng 105–112](./04-api-gateway/production/app.py#L105) [auth.py, dòng 22–43](./04-api-gateway/production/auth.py#L22) [auth.py, dòng 46–74](./04-api-gateway/production/auth.py#L46)

Đã đăng nhập, nhận token và giữ token trong biến shell để gọi API; **không in hoặc lưu giá trị JWT**. Login trả HTTP 200. Kiểm tra API:

```text
POST /ask không có Bearer token → HTTP/1.1 401 Unauthorized
POST /ask với JWT hợp lệ       → HTTP/1.1 200 OK
POST /ask với JWT sai          → HTTP/1.1 403 Forbidden
```

Token sai trả 403 theo code; token thiếu hoặc hết hạn trả 401. Token chỉ dùng trong phiên kiểm thử và không được đưa vào bài nộp.

### Exercise 4.3: Rate limiting

Rate limiter dùng **sliding window** 60 giây, lưu timestamp theo user trong `deque`; loại request đã quá hạn trước khi đếm. User có giới hạn **10 request/phút**, admin **100 request/phút**; app chọn limit theo role. Khi vượt limit trả **429** và có header `Retry-After`. [rate_limiter.py, dòng 17–65](./04-api-gateway/production/rate_limiter.py#L17) [rate_limiter.py, dòng 86–87](./04-api-gateway/production/rate_limiter.py#L86) [production/app.py, dòng 137–145](./04-api-gateway/production/app.py#L137)

Đã dùng token của `student` chạy vòng lặp 20 request. Một request `/ask` hợp lệ trước đó đã dùng 1 slot; trong vòng lặp, request 1–9 trả 200 và request 10–20 trả 429:

```text
Request 1: HTTP 200
Request 2: HTTP 200
Request 3: HTTP 200
Request 4: HTTP 200
Request 5: HTTP 200
Request 6: HTTP 200
Request 7: HTTP 200
Request 8: HTTP 200
Request 9: HTTP 200
Request 10: HTTP 429
Request 11: HTTP 429
Request 12: HTTP 429
Request 13: HTTP 429
Request 14: HTTP 429
Request 15: HTTP 429
Request 16: HTTP 429
Request 17: HTTP 429
Request 18: HTTP 429
Request 19: HTTP 429
Request 20: HTTP 429
```

Output `curl -i` thực tế khi quota đã vượt (không chứa token):

```text
HTTP/1.1 429 Too Many Requests
x-ratelimit-limit: 10
x-ratelimit-remaining: 0
retry-after: 37
content-type: application/json

{"detail":{"error":"Rate limit exceeded","limit":10,"window_seconds":60,"retry_after_seconds":37}}
```

Admin không được “bypass” hoàn toàn: role admin được cấp bucket riêng cao hơn, 100 request/phút; tài khoản demo `teacher` có role này. Trong implementation hiện tại rate-limit state ở RAM, không chia sẻ giữa nhiều worker/process và không tồn tại sau restart.

### Exercise 4.4: Cost guard

Đã đọc và kiểm tra `CostGuard` hiện có; không cần viết lại code mẫu. Guard ước tính tiền từ input/output token theo bảng giá, cộng usage theo user, cảnh báo ở 80% budget. Mặc định budget là **$1/user/ngày** và **$10/ngày toàn cục**; budget user vượt ngưỡng trả **402**, global budget bị vượt trả **503**. App gọi `check_budget` trước LLM và ghi usage sau khi có response. [cost_guard.py, dòng 20–51](./04-api-gateway/production/cost_guard.py#L20) [cost_guard.py, dòng 53–90](./04-api-gateway/production/cost_guard.py#L53) [cost_guard.py, dòng 93–105](./04-api-gateway/production/cost_guard.py#L93) [production/app.py, dòng 141–153](./04-api-gateway/production/app.py#L141)

Đã chạy kiểm tra trực tiếp trên class hiện có: ghi usage mô phỏng 10,000,000 input tokens (tính ra $1.50 với giá trong code), rồi gọi `check_budget`; kết quả thật là **HTTPException 402**. Đây là test logic của module, không phải request HTTP tới API.

**Rate limit** giới hạn số lần gọi trong một khoảng thời gian — chặn spam/tải quá nhanh. **Cost guard** giới hạn tổng chi phí/token — chặn hóa đơn vượt ngân sách, kể cả khi số request không nhiều nhưng mỗi request tốn kém.

**Giới hạn của code mẫu:** rate limiter và cost guard hiện lưu state trong RAM, không phải Redis. `_global_cost` cũng không được reset theo ngày trong implementation hiện tại. CP3 K5 yêu cầu giải thích/test các module có sẵn; không chỉnh sửa code mẫu trong checkpoint này, nên không khẳng định state bền vững qua restart hoặc hoạt động chính xác trên nhiều instance.

### Tự kiểm tra CP3

- [x] API key thiếu trả 401, key hợp lệ trả 200; đã ghi nhận key sai trả 403 như implementation quy định.
- [x] Lấy JWT từ `/auth/token` bằng tài khoản demo K5; dùng token gọi `/ask`, không lưu token vào bài.
- [x] Chạy vòng lặp 20 request và thu được HTTP 429 thực tế; đã ghi output `curl -i`.
- [x] Đọc và kiểm tra cost guard; giải thích khác nhau giữa quota theo tốc độ và ngân sách theo chi phí.

## Part 5: Scaling & Reliability

### Exercise 5.1: Health checks

Đã chạy app develop trong container kiểm thử. `GET /health` trả **HTTP 200** với `status: "ok"`; `GET /ready` trả **HTTP 200** với `ready: true`. `/health` là **liveness**: process còn hoạt động hay không, để platform quyết định restart. `/ready` là **readiness**: app đã sẵn sàng nhận traffic chưa; code trả **503** khi chưa ready hoặc đang shutdown. [develop/app.py, dòng 42–62](./05-scaling-reliability/develop/app.py#L42) [develop/app.py, dòng 104–105](./05-scaling-reliability/develop/app.py#L104) [develop/app.py, dòng 147–160](./05-scaling-reliability/develop/app.py#L147)

Production cũng kiểm tra trạng thái Redis: khi thử với Redis không khả dụng, `/health` trả **200** với `status: "degraded"` và `redis_connected: false`, còn `/ready` trả **503 Service Unavailable**. Như vậy process còn sống nhưng chưa sẵn sàng phục vụ session. [production/app.py, dòng 170–195](./05-scaling-reliability/production/app.py#L170)

### Exercise 5.2: Graceful shutdown

Lifespan đặt `_is_ready = False` khi tắt và chờ tối đa 30 giây cho request đang chạy; middleware theo dõi số request đang xử lý. Đã gửi request `/ask` (mock chạy khoảng 3 giây), rồi dừng container bằng SIGTERM với grace period 30 giây. Request vẫn trả **HTTP 200**; log ghi `Shutting down`, `Graceful shutdown initiated`, `Shutdown complete`, `Application shutdown complete` và `Finished server process`. [develop/app.py, dòng 42–68](./05-scaling-reliability/develop/app.py#L42) [develop/app.py, dòng 72–82](./05-scaling-reliability/develop/app.py#L72) [develop/app.py, dòng 186–187](./05-scaling-reliability/develop/app.py#L186)

### Exercise 5.3: Stateless design

Đã bỏ fallback lưu session trong `_memory_store`: app production hiện chỉ lưu/đọc/xóa session bằng Redis, đặt TTL mặc định 1 giờ; nếu Redis lỗi, app không âm thầm lưu state cục bộ. [production/app.py, dòng 35–36](./05-scaling-reliability/production/app.py#L35) [production/app.py, dòng 50–71](./05-scaling-reliability/production/app.py#L50) [production/app.py, dòng 159–162](./05-scaling-reliability/production/app.py#L159)

State trong RAM chỉ tồn tại ở đúng process/instance. Khi load balancer gửi lượt tiếp theo sang instance khác, instance đó không có history; khi process restart thì state RAM mất. Redis là nơi lưu session dùng chung để mọi instance đọc được. Đã kiểm tra với Redis không khả dụng: `/health` báo degraded và `/ready` trả 503, không chuyển sang in-memory fallback.

### Exercise 5.4: Load balancing

Đã chạy stack đúng trong `05-scaling-reliability/production/`:

```text
docker compose -p k5-day14-scaling up -d --build --scale agent=3
```

`docker compose ps` xác nhận **3 agent healthy**, Redis **healthy**, Nginx **Up**. Qua Nginx ở port 8080, cả `/health` và `/ready` trả **HTTP 200**; `X-Served-By` cho thấy request được chuyển tới các agent khác nhau. Compose cần `.env.local` rỗng theo lưu ý trong README; file tạm đã được xóa sau khi dừng stack.

### Exercise 5.5: Test stateless

Lần chạy đầu của `python test_stateless.py` bị lỗi Windows console CP1252 khi in câu trả lời tiếng Việt; chạy lại với UTF-8:

```powershell
$env:PYTHONIOENCODING = 'utf-8'
python test_stateless.py
```

Kết quả thực tế: **5 request** cùng một session được xử lý bởi **cả 3 instance**; history đọc lại có **10 message** (5 câu hỏi và 5 câu trả lời), và script xác nhận session được giữ qua Redis.

**Lưu ý phạm vi kiểm thử:** `test_stateless.py` hiện gửi 5 request rồi đọc history, không tự kill instance. Đã kiểm tra failover riêng: dừng một agent trong stack 3 replicas rồi gửi thêm 6 request qua Nginx; cả 6 trả **HTTP 200** và được xử lý bởi 2 agent còn lại.

Đã chạy lệnh dọn stack:

```text
docker compose -p k5-day14-scaling down
```

Compose đã xóa các container và network của project; xác nhận không còn container `k5-day14-scaling` và file `.env.local` tạm cũng đã được dọn.

### Tự kiểm tra CP4

- [x] `/health` và `/ready` đã được kiểm tra; đã giải thích liveness khác readiness.
- [x] Đã gửi SIGTERM khi request đang chạy; response hoàn tất HTTP 200 và shutdown kết thúc bình thường.
- [x] Session production chỉ còn lưu ở Redis, không còn fallback in-memory.
- [x] Đã chạy stack với 3 agent, Redis và Nginx; test xác nhận request đi qua nhiều instance, history giữ đủ 10 message và traffic tiếp tục khi dừng một agent.
- [x] Đã chạy `docker compose -p k5-day14-scaling down` và xác nhận stack/file tạm được dọn.

## Part 6: Final Project

Đã hoàn thiện Final Project trong `06-lab-complete/` theo checklist production:

- `/health` là liveness endpoint và trả **200** khi process còn chạy, kể cả khi Redis không kết nối được. `/ready` kiểm tra Redis; khi Redis sẵn sàng trả **200**, khi Redis mất kết nối trả **503**.
- `POST /ask` yêu cầu `X-API-Key` hợp lệ (thiếu/sai trả **401**). Rate limit dùng Redis, trả **429** khi vượt giới hạn và giữ state sau khi agent restart. Cost guard ghi chi phí vào Redis và từ chối request với **402** khi vượt budget.
- Cấu hình API key, Redis URL, rate limit, budget, port và environment lấy từ environment variables; `.env.example` liệt kê các biến cần thiết. App ghi structured JSON logs và dùng lifespan để graceful shutdown.
- Dockerfile dùng multi-stage build với Python slim, user non-root, `HEALTHCHECK` và lắng nghe theo `PORT`; Compose khai báo agent kết nối Redis. Deploy config có health check `/health` và không hardcode secret.

Lần chạy đầy đủ cuối cùng trên Windows đạt **11/12 tiêu chí, 42/42 checks**. Một kiểm tra graceful shutdown gửi POSIX SIGTERM khi request đang chạy không thể thực hiện trên Windows; các kiểm tra khác đều đạt, gồm Docker image **238 MB**, container `/health` **200**, và `docker stop` exit code 0 trong **0.8 giây**. `--static-only` cũng chạy được **28/28 static checks**, nhưng không thay thế full checker. Vì kiểm tra SIGTERM chưa được xác minh trong lần chạy cuối này, không ghi nhận đây là PASS 12/12.

Các endpoint production đã kiểm tra riêng: `/health` **200**, `/ready` **200**, `/ask` không có key **401**. Request authenticated trả **200** được ghi nhận trong ảnh Railway và lần kiểm tra CP6.

## AI log

- Ngày 2026-11-26: Copilot hỗ trợ đối chiếu SUBMISSION/CHECKPOINTS với deliverables, kiểm tra tính nhất quán JSON/CSV, xác minh public endpoints và rà soát bảo mật.
- Không tạo hoặc sửa số liệu benchmark. Các ảnh Railway/observability là ảnh chụp giao diện dịch vụ; `screenshots/running.png` được chụp trực tiếp từ endpoint `/health` public.
- Hạn chế còn lại được ghi rõ: full checker chạy trên Windows chưa thực hiện được kiểm tra POSIX SIGTERM đang có request; vì vậy không tuyên bố PASS 12/12.

**Checklist Deliverable** — kết quả từ lần chạy full checker cuối:

```text
  📋 Checklist Deliverable
     ✅ Dockerfile (multi-stage, < 500 MB)
     ✅ docker-compose.yml (agent + redis)
     ✅ .dockerignore
     ✅ Health check endpoint (GET /health)
     ✅ Readiness endpoint (GET /ready)
     ✅ API Key authentication
     ✅ Rate limiting
     ✅ Cost guard
     ✅ Config từ environment variables
     ✅ Structured logging
     ⚠️  Graceful shutdown
     ✅ Public URL ready (Railway / Render config)
----------------------------------------------------------------
  Result: 11/12 tiêu chí đạt · 42/42 checks passed
  ⚠️  Chưa kiểm tra được: Graceful shutdown (SIGTERM lúc request đang chạy)
  ❌ CHƯA ĐẠT — lần chạy cuối chưa xác minh đủ 12 tiêu chí.
================================================================
```
