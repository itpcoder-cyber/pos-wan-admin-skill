"""Audit log and reporting tools for pos.wan.ma."""

from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from auth import IsliAuth, get_isli_auth
from backend_client import pos_request

router = APIRouter(tags=["Reports"])


class ListAuditLogsRequest(BaseModel):
    event_type: Optional[str] = None
    limit: int = Field(default=100, ge=1, le=500)


class NetSalesReportRequest(BaseModel):
    stock_id: Optional[str] = None


class TopProductsReportRequest(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)


@router.post("/list-audit-logs")
async def list_audit_logs(
    body: ListAuditLogsRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """List platform audit logs."""
    logs = await pos_request(
        "GET",
        "/audit-logs",
        params={"event_type": body.event_type, "limit": body.limit},
    )
    return {"audit_logs": logs, "count": len(logs)}


@router.post("/get-net-sales-report")
async def get_net_sales_report(
    body: NetSalesReportRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Get net sales summary report."""
    return await pos_request(
        "GET", "/reports/net-sales", params={"stock_id": body.stock_id}
    )


@router.post("/get-payments-report")
async def get_payments_report(_: IsliAuth = Depends(get_isli_auth)):
    """Get payments breakdown report."""
    payments = await pos_request("GET", "/reports/payments")
    return {"payments": payments}


@router.post("/get-top-products-report")
async def get_top_products_report(
    body: TopProductsReportRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Get top-selling products report."""
    products = await pos_request(
        "GET", "/reports/top-products", params={"limit": body.limit}
    )
    return {"top_products": products, "count": len(products)}


@router.post("/get-stock-on-hand-report")
async def get_stock_on_hand_report(_: IsliAuth = Depends(get_isli_auth)):
    """Get stock-on-hand report across all stocks."""
    items = await pos_request("GET", "/reports/stock-on-hand")
    return {"items": items, "count": len(items)}


@router.post("/get-negative-stock-report")
async def get_negative_stock_report(_: IsliAuth = Depends(get_isli_auth)):
    """Get negative stock alerts report."""
    alerts = await pos_request("GET", "/reports/negative-stock")
    return {"alerts": alerts, "count": len(alerts)}
