"""Shared pytest fixtures for pos-wan-admin-skill."""

import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List
import httpx
import jwt
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("JWT_SECRET", "test-isli-secret-key-at-least-32-bytes")
os.environ.setdefault("POS_ADMIN_USERNAME", "admin")
os.environ.setdefault("POS_ADMIN_PASSWORD", "test-admin-password")
os.environ.setdefault("POS_API_BASE_URL", "https://pos.wan.ma/api/v1")

import backend_client  # noqa: E402
from config import get_settings  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture
def auth_headers() -> Dict[str, str]:
    """Generate a valid X-Internal-Auth header for tests."""
    token = jwt.encode(
        {"sub": "isli-agent-1", "role": "admin"},
        get_settings().JWT_SECRET,
        algorithm=get_settings().JWT_ALGORITHM,
    )
    return {"X-Internal-Auth": token}


@pytest.fixture
def mock_pos(monkeypatch):
    """Install a MockTransport on backend_client and record outgoing requests."""
    recorded: List[Dict[str, Any]] = []
    routes: Dict[str, Callable[[httpx.Request], httpx.Response]] = {}

    def default_handler(request: httpx.Request) -> httpx.Response:
        key = f"{request.method} {request.url.path}"
        recorded.append(
            {
                "method": request.method,
                "path": request.url.path,
                "query": dict(request.url.params),
                "headers": dict(request.headers),
                "body": request.content.decode("utf-8") if request.content else None,
            }
        )
        if key in routes:
            return routes[key](request)
        if key == "POST /api/v1/auth/login":
            return httpx.Response(
                200,
                json={"accessToken": "mock-pos-token", "user": {"role": "SaaS Admin"}},
            )
        return httpx.Response(200, json={"ok": True})

    backend_client.reset_token_cache()
    mock_client = httpx.AsyncClient(
        base_url="https://pos.wan.ma/api/v1",
        transport=httpx.MockTransport(default_handler),
    )
    monkeypatch.setattr(backend_client, "_client", mock_client)

    class MockController:
        def __init__(self):
            self.calls = recorded

        def on(
            self,
            method: str,
            path: str,
            handler: Callable[[httpx.Request], httpx.Response],
        ) -> None:
            routes[f"{method.upper()} /api/v1{path}"] = handler

    yield MockController()
    backend_client.reset_token_cache()


@pytest.fixture
def client(mock_pos) -> TestClient:
    """FastAPI TestClient backed by mock_pos."""
    with TestClient(app) as tc:
        yield tc
