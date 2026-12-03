"""Contract tests for ISLI v2.0 endpoints and JWT authentication."""

import time
import jwt
from fastapi.testclient import TestClient

from config import get_settings
from main import app


def test_health_endpoint():
    with TestClient(app) as tc:
        resp = tc.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "pos-wan-admin-skill"


def test_manifest_endpoint_and_route_parity():
    with TestClient(app) as tc:
        resp = tc.get("/.well-known/isli-manifest")
    assert resp.status_code == 200
    manifest = resp.json()

    assert manifest["isli_version"] == "2.0"
    assert manifest["id"] == "pos-wan-admin-skill"
    assert manifest["auth"]["type"] == "internal_jwt"

    openapi_paths = app.openapi().get("paths", {})
    registered_post_paths = {
        path for path, methods in openapi_paths.items() if "post" in methods
    }
    manifest_endpoints = {f"/{tool['endpoint']}" for tool in manifest["tools"]}

    assert manifest_endpoints.issubset(registered_post_paths)
    assert "delete_currency" not in {t["name"] for t in manifest["tools"]}
    assert "delete_stock" not in {t["name"] for t in manifest["tools"]}


def test_missing_or_invalid_internal_jwt_rejected(client: TestClient):
    resp_missing = client.post("/list-stores", json={})
    assert resp_missing.status_code == 422

    resp_bad = client.post(
        "/list-stores", json={}, headers={"X-Internal-Auth": "not-a-jwt"}
    )
    assert resp_bad.status_code == 401

    expired = jwt.encode(
        {"sub": "agent", "exp": int(time.time()) - 60},
        get_settings().JWT_SECRET,
        algorithm="HS256",
    )
    resp_exp = client.post(
        "/list-stores", json={}, headers={"X-Internal-Auth": expired}
    )
    assert resp_exp.status_code == 401
