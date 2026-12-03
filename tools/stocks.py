"""Stock / warehouse management tools for pos.wan.ma."""

from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from auth import IsliAuth, get_isli_auth
from backend_client import pos_request

router = APIRouter(tags=["Stocks"])


class ListStocksRequest(BaseModel):
    company_id: Optional[str] = None


class CreateStockRequest(BaseModel):
    name: str
    description: Optional[str] = None


class UpdateStockRequest(BaseModel):
    stock_id: str
    name: Optional[str] = None
    description: Optional[str] = None


class StockIdRequest(BaseModel):
    stock_id: str


@router.post("/list-stocks")
async def list_stocks(
    body: ListStocksRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """List stocks/warehouses, optionally filtered by company_id."""
    stocks = await pos_request(
        "GET", "/stocks", params={"company_id": body.company_id}
    )
    return {"stocks": stocks, "count": len(stocks)}


@router.post("/create-stock")
async def create_stock(
    body: CreateStockRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Create a new stock/warehouse."""
    return await pos_request(
        "POST",
        "/stocks",
        json={"name": body.name, "description": body.description},
    )


@router.post("/update-stock")
async def update_stock(
    body: UpdateStockRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Update an existing stock/warehouse."""
    from tools import map_defined_fields

    payload = map_defined_fields(
        body.model_dump(), {"name": "name", "description": "description"}
    )
    return await pos_request("PATCH", f"/stocks/{body.stock_id}", json=payload)


@router.post("/get-stock-on-hand")
async def get_stock_on_hand(
    body: StockIdRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Get on-hand quantities for a stock/warehouse."""
    items = await pos_request("GET", f"/stocks/{body.stock_id}/on-hand")
    return {"stock_id": body.stock_id, "items": items, "count": len(items)}
