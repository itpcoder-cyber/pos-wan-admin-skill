"""Store (company) SaaS Admin tools for pos.wan.ma."""

from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from auth import IsliAuth, get_isli_auth
from backend_client import pos_request

router = APIRouter(tags=["Stores"])

_STORE_FIELD_MAP = {
    "name": "name",
    "address": "address",
    "phone": "phone",
    "email": "email",
    "description": "description",
    "currency": "currency",
    "vat_rate": "vatRate",
    "prices_include_vat": "pricesIncludeVat",
    "tax_enabled": "taxEnabled",
    "tax_can_be_disabled_by_purchase": "taxCanBeDisabledByPurchase",
    "returns_enabled": "returnsEnabled",
    "receipt_footer": "receiptFooter",
    "receipt_number_format": "receiptNumberFormat",
    "invoice_number_format": "invoiceNumberFormat",
}


class ListStoresRequest(BaseModel):
    status: Optional[str] = None


class GetStoreRequest(BaseModel):
    company_id: str
    include_stats: bool = False


class StoreIdRequest(BaseModel):
    company_id: str


class CreateStoreRequest(BaseModel):
    name: str
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    description: Optional[str] = None
    currency: Optional[str] = None
    vat_rate: Optional[float] = None
    prices_include_vat: Optional[bool] = None
    tax_enabled: Optional[bool] = None
    returns_enabled: Optional[bool] = None
    owner_username: Optional[str] = None
    owner_password: Optional[str] = None
    owner_name: Optional[str] = None


class UpdateStoreRequest(BaseModel):
    company_id: str
    name: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    description: Optional[str] = None
    currency: Optional[str] = None
    vat_rate: Optional[float] = None
    prices_include_vat: Optional[bool] = None
    tax_enabled: Optional[bool] = None
    tax_can_be_disabled_by_purchase: Optional[bool] = None
    returns_enabled: Optional[bool] = None
    receipt_footer: Optional[str] = None
    receipt_number_format: Optional[str] = None
    invoice_number_format: Optional[str] = None


class SuspendStoreRequest(BaseModel):
    company_id: str
    reason: Optional[str] = None


@router.post("/list-stores")
async def list_stores(
    body: ListStoresRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """List all stores (companies) on pos.wan.ma."""
    stores = await pos_request("GET", "/companies")
    if body.status:
        target = body.status.lower()
        stores = [s for s in stores if str(s.get("status", "")).lower() == target]
    return {"stores": stores, "count": len(stores)}


@router.post("/get-store")
async def get_store(
    body: GetStoreRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Get a single store by UUID, optionally including stats."""
    store = await pos_request("GET", f"/companies/{body.company_id}")
    if body.include_stats:
        stats = await pos_request("GET", f"/companies/{body.company_id}/stats")
        store = {**store, "stats": stats}
    return store


@router.post("/get-store-stats")
async def get_store_stats(
    body: StoreIdRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Get user, stock, sales, and returns counts for a store."""
    return await pos_request("GET", f"/companies/{body.company_id}/stats")


@router.post("/create-store")
async def create_store(
    body: CreateStoreRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Create a new store (company) and optionally provision its Owner user."""
    from tools import map_defined_fields

    payload = map_defined_fields(body.model_dump(), _STORE_FIELD_MAP)
    store = await pos_request("POST", "/companies", json=payload)

    owner = None
    if body.owner_username and body.owner_password:
        owner = await pos_request(
            "POST",
            "/users",
            json={
                "username": body.owner_username,
                "password": body.owner_password,
                "name": body.owner_name or body.owner_username,
                "role": "Owner",
                "companyId": store.get("companyId"),
            },
        )
    return {"store": store, "owner": owner} if owner else store


@router.post("/update-store")
async def update_store(
    body: UpdateStoreRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Update an existing store's settings."""
    from tools import map_defined_fields

    payload = map_defined_fields(body.model_dump(), _STORE_FIELD_MAP)
    return await pos_request("PATCH", f"/companies/{body.company_id}", json=payload)


@router.post("/suspend-store")
async def suspend_store(
    body: SuspendStoreRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Suspend an active store."""
    payload = {"reason": body.reason} if body.reason else None
    return await pos_request(
        "POST", f"/companies/{body.company_id}/suspend", json=payload
    )


@router.post("/restore-store")
async def restore_store(
    body: StoreIdRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Restore a suspended store."""
    return await pos_request("POST", f"/companies/{body.company_id}/restore")


@router.post("/get-platform-diagnostics")
async def get_platform_diagnostics(_: IsliAuth = Depends(get_isli_auth)):
    """Get platform-wide SaaS Admin diagnostics."""
    return await pos_request("GET", "/companies/diagnostics/platform")
