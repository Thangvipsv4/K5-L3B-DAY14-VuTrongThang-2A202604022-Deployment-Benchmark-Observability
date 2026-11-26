# Deployment Information

## Public URL

https://agent-production-8c0d2aa7.up.railway.app

## Platform

Railway — deployed from `06-lab-complete/` using `railway.toml`.

The Railway CLI warned that `railway.toml` Config as Code is deprecated and existing files remain supported until 2026-12-01. This deployment succeeded; future redeploys after that date may require migration to Railway's newer IaC format.

## Services

- `agent`: active Railway deployment, listens on `PORT=8000`.
- `Redis`: online Railway Redis service.
- `REDIS_URL` on `agent` references `${{Redis.REDIS_URL}}`.

## Environment Variables

Configured on the Railway `agent` service:

- `PORT=8000`
- `ENVIRONMENT=production`
- `RATE_LIMIT_PER_MINUTE=10`
- `DAILY_BUDGET_USD=1.0`
- `REDIS_URL=${{Redis.REDIS_URL}}`
- `AGENT_API_KEY`: user-generated secret configured in Railway; its value is not stored in this file or source code.

## Test Commands

The four public checks were run on 2026-11-26. The authenticated request used `railway run` to inject the configured variable into the local curl process without printing or storing its value.

```bash
BASE="https://agent-production-8c0d2aa7.up.railway.app"

curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/health"
curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/ready"
curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" \
  -H 'Content-Type: application/json' -d '{"question":"Hello"}'
curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" \
  -H 'Content-Type: application/json' \
  -H "X-API-Key: $AGENT_API_KEY" \
  -d '{"question":"Hello"}'
```

## Results

Verified against the public URL:

| Request | HTTP status |
|---|---:|
| `GET /health` | 200 |
| `GET /ready` | 200 |
| `POST /ask` without `X-API-Key` | 401 |
| `POST /ask` with valid `X-API-Key` | 200 |

The service fails closed for `/ask` if `AGENT_API_KEY` is unset or invalid.

## Screenshots

- [Deployment dashboard](screenshots/dashboard.png)
- [Live `/health` response](screenshots/running.png)
- [Authenticated test result](screenshots/test.png)
