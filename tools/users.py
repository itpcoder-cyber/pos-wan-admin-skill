"""User management tools for pos.wan.ma."""

from typing import List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from auth import IsliAuth, get_isli_auth
from backend_client import pos_request

router = APIRouter(tags=["Users"])


class ListUsersRequest(BaseModel):
    company_id: Optional[str] = None


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str
    name: Optional[str] = None
    company_id: Optional[str] = None
    default_stock_id: Optional[str] = None
    assigned_stocks: Optional[List[str]] = None


class UpdateUserRequest(BaseModel):
    user_id: str
    name: Optional[str] = None
    role: Optional[str] = None
    status: Optional[str] = None
    password: Optional[str] = None


class UserIdRequest(BaseModel):
    user_id: str


class AssignUserStocksRequest(BaseModel):
    user_id: str
    assigned_stocks: List[str]
    default_stock_id: Optional[str] = None


@router.post("/list-users")
async def list_users(
    body: ListUsersRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """List users, optionally filtered by company_id."""
    users = await pos_request("GET", "/users")
    if body.company_id:
        users = [u for u in users if u.get("companyId") == body.company_id]
    return {"users": users, "count": len(users)}


@router.post("/create-user")
async def create_user(
    body: CreateUserRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Create a new user account."""
    payload = {
        "username": body.username,
        "password": body.password,
        "name": body.name or body.username,
        "role": body.role,
        "companyId": body.company_id,
        "defaultStockId": body.default_stock_id,
    }
    if body.assigned_stocks is not None:
        payload["assignedStocks"] = body.assigned_stocks
    return await pos_request("POST", "/users", json=payload)


@router.post("/update-user")
async def update_user(
    body: UpdateUserRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Update an existing user's profile, role, status, or password."""
    from tools import map_defined_fields

    payload = map_defined_fields(
        body.model_dump(),
        {"name": "name", "role": "role", "status": "status", "password": "password"},
    )
    return await pos_request("PATCH", f"/users/{body.user_id}", json=payload)


@router.post("/disable-user")
async def disable_user(
    body: UserIdRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Disable a user account."""
    return await pos_request(
        "PATCH", f"/users/{body.user_id}", json={"status": "disabled"}
    )


@router.post("/assign-user-stocks")
async def assign_user_stocks(
    body: AssignUserStocksRequest, _: IsliAuth = Depends(get_isli_auth)
):
    """Assign stocks and default stock to a user."""
    payload: dict = {"assignedStocks": body.assigned_stocks}
    if body.default_stock_id is not None:
        payload["defaultStockId"] = body.default_stock_id
    return await pos_request("PUT", f"/users/{body.user_id}/stocks", json=payload)
