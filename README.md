# POS.wan.ma Admin Skill (`pos-wan-admin-skill`)

ISLI v2.0 Universal Skill Runtime (USR) microservice that grants an ISLI agent **SaaS Admin** privileges on **pos.wan.ma** (`https://pos.wan.ma/api/v1`).

## Capabilities

- **Stores / Companies (SaaS Admin)**: list, get, stats, create (with optional Owner provisioning), update, suspend, restore, and platform diagnostics.
- **Currencies (SaaS Admin)**: list, create, and update currencies.
- **Stocks / Warehouses**: list, create, update, and inspect stock on-hand.
- **Users**: list, create, update, disable, and assign stocks.
- **Audit & Reports**: audit logs, net sales, payments breakdown, top products, stock-on-hand, and negative stock alerts.

Destructive delete endpoints (`delete_currency`, `delete_stock`) are intentionally excluded.

## ISLI Container Contract

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | `GET` | Health check returning `{"status": "ok", "service": "pos-wan-admin-skill"}` |
| `/.well-known/isli-manifest` | `GET` | Serves `isli-skill.yaml` as JSON |
| `/{tool_endpoint}` | `POST` | One route per tool defined in `isli-skill.yaml` |

## Authentication

1. ISLI Core sends `X-Internal-Auth: <jwt>` on every tool invocation, verified with `JWT_SECRET`.
2. The skill authenticates against `pos.wan.ma` using `POS_ADMIN_USERNAME` and `POS_ADMIN_PASSWORD` via `POST /api/v1/auth/login`, caches the `accessToken` in memory, and automatically re-authenticates if a `401` is returned.

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `JWT_SECRET` | Yes | — | Secret used to verify ISLI `X-Internal-Auth` JWTs |
| `POS_ADMIN_USERNAME` | Yes | — | SaaS Admin username for `pos.wan.ma` |
| `POS_ADMIN_PASSWORD` | Yes | — | SaaS Admin password (marked `secret: true` in `isli-skill.yaml`) |
| `POS_API_BASE_URL` | No | `https://pos.wan.ma/api/v1` | Base URL of the `pos.wan.ma` v1 API |
| `JWT_ALGORITHM` | No | `HS256` | JWT verification algorithm |
| `BACKEND_TIMEOUT` | No | `30` | Backend HTTP timeout in seconds |

## Local Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

JWT_SECRET=dev-secret \
POS_ADMIN_USERNAME=admin \
POS_ADMIN_PASSWORD=your-password \
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Run tests:

```bash
pytest -v
```

## Docker Build

```bash
docker build -t pos-wan-admin-skill .
docker run -p 8000:8000 \
  -e JWT_SECRET=dev-secret \
  -e POS_ADMIN_USERNAME=admin \
  -e POS_ADMIN_PASSWORD=your-password \
  pos-wan-admin-skill
```

## ISLI Registry Entry (`index.json`)

```json
{
  "id": "pos-wan-admin-skill",
  "name": "POS.wan.ma Admin Skill",
  "description": "SaaS Admin skill for pos.wan.ma: manage stores (companies), currencies, stocks/warehouses, users, platform diagnostics, audit logs, and reports.",
  "author": "pos.wan.ma",
  "git_url": "https://github.com/itpcoder-cyber/pos-wan-admin-skill",
  "tags": ["workspace", "pos", "admin", "erp", "saas"],
  "version": "1.0.0"
}
```
