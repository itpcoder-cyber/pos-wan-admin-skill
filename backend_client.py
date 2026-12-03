"""Async HTTP client for pos.wan.ma with admin login & token caching."""

import asyncio
from typing import Any, Dict, Optional
import httpx
from fastapi import HTTPException

from config import get_settings

_client: Optional[httpx.AsyncClient] = None
_cached_token: Optional[str] = None
_token_lock = asyncio.Lock()


def get_client() -> httpx.AsyncClient:
    """Return the shared AsyncClient, creating it lazily if needed."""
    global _client
    if _client is None or _client.is_closed:
        settings = get_settings()
        _client = httpx.AsyncClient(
            base_url=settings.POS_API_BASE_URL.rstrip("/"),
            timeout=settings.BACKEND_TIMEOUT,
        )
    return _client


async def close_client() -> None:
    """Close the shared AsyncClient and clear any cached token."""
    global _client, _cached_token
    _cached_token = None
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None


def reset_token_cache() -> None:
    """Clear the cached backend access token (used on 401 or in tests)."""
    global _cached_token
    _cached_token = None


async def _login_admin() -> str:
    """Authenticate against pos.wan.ma /auth/login and cache the accessToken."""
    global _cached_token
    settings = get_settings()
    if not settings.POS_ADMIN_USERNAME or not settings.POS_ADMIN_PASSWORD:
        raise HTTPException(
            status_code=500,
            detail="POS_ADMIN_USERNAME and POS_ADMIN_PASSWORD must be configured.",
        )

    client = get_client()
    try:
        resp = await client.post(
            "/auth/login",
            json={
                "username": settings.POS_ADMIN_USERNAME,
                "password": settings.POS_ADMIN_PASSWORD,
            },
        )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to reach pos.wan.ma auth endpoint: {exc}",
        ) from exc

    if not resp.is_success:
        detail = _extract_error_detail(resp)
        raise HTTPException(
            status_code=502 if resp.status_code >= 500 else resp.status_code,
            detail=f"pos.wan.ma admin login failed: {detail}",
        )

    data = resp.json()
    token = data.get("accessToken")
    if not token:
        raise HTTPException(
            status_code=502,
            detail="pos.wan.ma /auth/login response did not include accessToken.",
        )

    _cached_token = token
    return token


async def _get_token(force_refresh: bool = False) -> str:
    """Return a cached accessToken or log in if missing/refreshing."""
    global _cached_token
    if not force_refresh and _cached_token:
        return _cached_token

    async with _token_lock:
        if not force_refresh and _cached_token:
            return _cached_token
        return await _login_admin()


def _extract_error_detail(resp: httpx.Response) -> Any:
    """Extract a readable error message from a backend HTTP response."""
    try:
        body = resp.json()
        if isinstance(body, dict):
            return body.get("detail") or body.get("message") or body
        return body
    except ValueError:
        return resp.text or f"HTTP {resp.status_code}"


async def pos_request(
    method: str,
    path: str,
    *,
    json: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
) -> Any:
    """Send an authenticated request to pos.wan.ma, refreshing token once on 401."""
    client = get_client()
    clean_params = (
        {k: v for k, v in params.items() if v is not None} if params else None
    )

    token = await _get_token(force_refresh=False)
    for attempt in range(2):
        try:
            resp = await client.request(
                method,
                path,
                json=json,
                params=clean_params,
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"pos.wan.ma request error ({method} {path}): {exc}",
            ) from exc

        if resp.status_code == 401 and attempt == 0:
            reset_token_cache()
            token = await _get_token(force_refresh=True)
            continue

        if resp.status_code == 204:
            return {"ok": True}

        if not resp.is_success:
            raise HTTPException(
                status_code=resp.status_code,
                detail=_extract_error_detail(resp),
            )

        if not resp.content:
            return None
        return resp.json()
