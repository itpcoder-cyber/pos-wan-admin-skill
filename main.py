"""FastAPI entry point for pos-wan-admin-skill.

Implements the ISLI v2.0 container contract:
  GET  /health
  GET  /.well-known/isli-manifest
  POST /{tool_endpoint}  for every tool defined in isli-skill.yaml
"""

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict
import yaml
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend_client import close_client
from config import get_settings
from tools import register_routers

settings = get_settings()
MANIFEST_PATH = Path(__file__).parent / "isli-skill.yaml"
MANIFEST: Dict[str, Any] = {}


def load_manifest() -> Dict[str, Any]:
    """Load and parse the ISLI skill manifest from YAML."""
    if not MANIFEST_PATH.exists():
        return {}
    with MANIFEST_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


MANIFEST = load_manifest()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Refresh manifest on startup and close HTTP client on shutdown."""
    global MANIFEST
    MANIFEST = load_manifest()
    yield
    await close_client()


app = FastAPI(
    title=settings.APP_NAME,
    description="ISLI v2.0 SaaS Admin skill for pos.wan.ma.",
    version=MANIFEST.get("version", "1.0.0"),
    docs_url="/docs" if settings.JWT_SECRET else None,
    redoc_url="/redoc" if settings.JWT_SECRET else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    """ISLI required health check."""
    return {"status": "ok", "service": settings.APP_NAME}


@app.get("/.well-known/isli-manifest")
async def isli_manifest():
    """Serve the ISLI skill manifest as JSON."""
    if not MANIFEST:
        return JSONResponse(
            status_code=500,
            content={"detail": "isli-skill.yaml manifest is missing or empty"},
        )
    return JSONResponse(content=MANIFEST)


main_router = APIRouter()
register_routers(main_router)
app.include_router(main_router)


@app.get("/")
async def root():
    """Basic service metadata."""
    return {
        "service": settings.APP_NAME,
        "version": MANIFEST.get("version", "1.0.0"),
        "tools": len(MANIFEST.get("tools", [])),
    }
