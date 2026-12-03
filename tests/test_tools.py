"""Unit tests for pos-wan-admin-skill tool endpoints and token caching."""

import json
import httpx
from fastapi.testclient import TestClient


def test_token_caching_and_401_refresh(client: TestClient, mock_pos, auth_headers):
    login_count = 0
    stores_calls = 0

    def handle_login(req: httpx.Request) -> httpx.Response:
        nonlocal login_count
        login_count += 1
        return httpx.Response(200, json={"accessToken": f"tok-{login_count}"})

    def handle_stores(req: httpx.Request) -> httpx.Response:
        nonlocal stores_calls
        stores_calls += 1
        if stores_calls == 2:
            return httpx.Response(401, json={"detail": "Token expired"})
        return httpx.Response(200, json=[{"companyId": "c1", "name": "Store 1"}])

    mock_pos.on("POST", "/auth/login", handle_login)
    mock_pos.on("GET", "/companies", handle_stores)

    r1 = client.post("/list-stores", json={}, headers=auth_headers)
    assert r1.status_code == 200
    assert r1.json()["count"] == 1
    assert login_count == 1

    # Second call hits 401 once, refreshes token, and retries transparently
    r2 = client.post("/list-stores", json={}, headers=auth_headers)
    assert r2.status_code == 200
    assert login_count == 2
    assert stores_calls == 3


def test_stores_crud_tools(client: TestClient, mock_pos, auth_headers):
    mock_pos.on(
        "GET",
        "/companies",
        lambda req: httpx.Response(
            200,
            json=[
                {"companyId": "c1", "name": "Alpha", "status": "active"},
                {"companyId": "c2", "name": "Beta", "status": "suspended"},
            ],
        ),
    )
    r = client.post("/list-stores", json={"status": "active"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["count"] == 1
    assert r.json()["stores"][0]["companyId"] == "c1"

    mock_pos.on(
        "POST",
        "/companies",
        lambda req: httpx.Response(201, json={"companyId": "c3", "name": "Gamma"}),
    )
    mock_pos.on(
        "POST",
        "/users",
        lambda req: httpx.Response(201, json={"userId": "u3", "role": "Owner"}),
    )
    r_create = client.post(
        "/create-store",
        json={
            "name": "Gamma",
            "currency": "MAD",
            "owner_username": "gamma_owner",
            "owner_password": "secret",
        },
        headers=auth_headers,
    )
    assert r_create.status_code == 200
    assert r_create.json()["store"]["companyId"] == "c3"
    assert r_create.json()["owner"]["role"] == "Owner"

    r_diag = client.post("/get-platform-diagnostics", json={}, headers=auth_headers)
    assert r_diag.status_code == 200
    assert any(
        c["path"] == "/api/v1/companies/diagnostics/platform" for c in mock_pos.calls
    )


def test_currencies_tools(client: TestClient, mock_pos, auth_headers):
    mock_pos.on(
        "GET",
        "/currencies",
        lambda req: httpx.Response(200, json=[{"code": "MAD", "symbol": "DH"}]),
    )
    r_list = client.post("/list-currencies", json={}, headers=auth_headers)
    assert r_list.status_code == 200
    assert r_list.json()["count"] == 1

    r_create = client.post(
        "/create-currency",
        json={"code": "eur", "symbol": "€", "name": "Euro", "is_default": False},
        headers=auth_headers,
    )
    assert r_create.status_code == 200
    post_call = [c for c in mock_pos.calls if c["path"] == "/api/v1/currencies" and c["method"] == "POST"][0]
    assert json.loads(post_call["body"])["code"] == "EUR"


def test_stocks_users_and_reports_tools(client: TestClient, mock_pos, auth_headers):
    mock_pos.on("GET", "/stocks", lambda req: httpx.Response(200, json=[]))
    assert client.post("/list-stocks", json={}, headers=auth_headers).status_code == 200

    mock_pos.on("GET", "/users", lambda req: httpx.Response(200, json=[]))
    assert client.post("/list-users", json={}, headers=auth_headers).status_code == 200

    r_disable = client.post(
        "/disable-user", json={"user_id": "u1"}, headers=auth_headers
    )
    assert r_disable.status_code == 200
    patch_call = [c for c in mock_pos.calls if c["path"] == "/api/v1/users/u1"][0]
    assert json.loads(patch_call["body"]) == {"status": "disabled"}

    mock_pos.on("GET", "/audit-logs", lambda req: httpx.Response(200, json=[]))
    r_logs = client.post(
        "/list-audit-logs", json={"limit": 50}, headers=auth_headers
    )
    assert r_logs.status_code == 200
    assert r_logs.json()["count"] == 0

    assert (
        client.post("/get-net-sales-report", json={}, headers=auth_headers).status_code
        == 200
    )
    assert (
        client.post("/get-payments-report", json={}, headers=auth_headers).status_code
        == 200
    )
    assert (
        client.post(
            "/get-top-products-report", json={"limit": 10}, headers=auth_headers
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/get-stock-on-hand-report", json={}, headers=auth_headers
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/get-negative-stock-report", json={}, headers=auth_headers
        ).status_code
        == 200
    )
