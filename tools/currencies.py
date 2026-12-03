"""Currency management tools for pos.wan.ma."""

from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from auth import IsliAuth, get_isli_auth
from backend_client import pos_request

router = APIRouter(tags=["Currencies"])


class CreateCurrencyRequest(BaseModel):
    code: str
    symbol: str
    name: str
    is_default: bool = False


class UpdateCurrencyRequest(BaseModel):
    currency_id: str
    code: Optional[str] = None
    symbol: Optional[str] = None
    name: Optional[str] = None
    is_default: Optional[bool] = None


@router.post("/list-currencies")
async def list_currencies(_: IsliAuth = Depends(get_isli_auth)):
    """List all currencies configured on pos.wan.ma."""
    currencies = await pos_request("GET", "/currencies")
    return {"currencies": currencies, "count": len(currencies)}


@router.post("/create-currency")
async def create_currency(
    body: CreateCurrencyRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Create a new currency."""
    return await pos_request(
        "POST",
        "/currencies",
        json={
            "code": body.code.upper(),
            "symbol": body.symbol,
            "name": body.name,
            "isDefault": body.is_default,
        },
    )


@router.post("/update-currency")
async def update_currency(
    body: UpdateCurrencyRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Update an existing currency."""
    payload = {}
    if body.code is not None:
        payload["code"] = body.code.upper()
    if body.symbol is not None:
        payload["symbol"] = body.symbol
    if body.name is not None:
        payload["name"] = body.name
    if body.is_default is not None:
        payload["isDefault"] = body.is_default
    return await pos_request("PATCH", f"/currencies/{body.currency_id}", json=payload)
