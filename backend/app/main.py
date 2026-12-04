"""ChartDetector-Kronos FastAPI entrypoint."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import analysis, analyze, health, markets
from app.core.config import get_settings
from app.core.logging import setup_logging

setup_logging()
settings = get_settings()

app = FastAPI(
    title="ChartDetector-Kronos",
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1")
app.include_router(markets.router, prefix="/api/v1")
app.include_router(analysis.router, prefix="/api/v1")
app.include_router(analyze.router, prefix="/api/v1")


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    # shortcut: no request-id propagation yet, upgrade when worker jobs land
    return JSONResponse(status_code=500, content={"detail": "internal error"})


@app.get("/")
def root() -> dict:
    return {
        "service": "ChartDetector-Kronos",
        "docs": "/api/docs",
        "disclaimer": "Not financial advice.",
        "kronos_experimental": settings.kronos_experimental,
    }
