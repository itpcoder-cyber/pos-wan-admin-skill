"""Tool router registration and shared payload helpers."""

from typing import Any, Dict, Mapping
from fastapi import APIRouter

from tools.currencies import router as currencies_router
from tools.reports import router as reports_router
from tools.stocks import router as stocks_router
from tools.stores import router as stores_router
from tools.users import router as users_router


def map_defined_fields(
    source: Mapping[str, Any], field_map: Mapping[str, str]
) -> Dict[str, Any]:
    """Map non-None snake_case fields from a Pydantic dump to camelCase API keys."""
    return {
        api_key: source[src_key]
        for src_key, api_key in field_map.items()
        if source.get(src_key) is not None
    }


def register_routers(parent: APIRouter) -> None:
    """Attach all domain tool routers to the main ISLI router."""
    parent.include_router(stores_router)
    parent.include_router(currencies_router)
    parent.include_router(stocks_router)
    parent.include_router(users_router)
    parent.include_router(reports_router)
