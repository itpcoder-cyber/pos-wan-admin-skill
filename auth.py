"""ISLI internal-JWT authentication dependency."""

from typing import Any, Dict
import jwt
from fastapi import Header, HTTPException

from config import get_settings


def verify_isli_token(token: str) -> Dict[str, Any]:
    """Decode and validate the X-Internal-Auth JWT from ISLI Core."""
    settings = get_settings()
    if not settings.JWT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="JWT_SECRET is not configured; skill cannot verify ISLI tokens.",
        )

    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="ISLI token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Invalid ISLI token") from exc

    if "sub" not in payload:
        raise HTTPException(
            status_code=401, detail="ISLI token is missing the required 'sub' claim"
        )

    return payload


class IsliAuth:
    """Verified ISLI request context."""

    def __init__(self, token: str, payload: Dict[str, Any]):
        self.token = token
        self.payload = payload
        self.user_id = payload.get("sub")
        self.role = payload.get("role")


async def get_isli_auth(
    x_internal_auth: str = Header(..., alias="X-Internal-Auth"),
) -> IsliAuth:
    """FastAPI dependency that verifies X-Internal-Auth."""
    payload = verify_isli_token(x_internal_auth)
    return IsliAuth(token=x_internal_auth, payload=payload)
