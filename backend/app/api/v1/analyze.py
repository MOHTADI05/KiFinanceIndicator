"""Analysis enqueue endpoints."""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import AuthUser, get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.jobs.market_analysis import execute_market_analysis_job
from app.models import Analysis
from app.services.analysis_pipeline import run_market_analysis
from app.services.axis_calibration import calibrate_levels, needs_confirmation
from app.services.horizon import horizon_for_timeframe
from app.services.image_ops import prepare_upload
from app.services.vision import analyze_chart_image

router = APIRouter(prefix="/analyze", tags=["analyze"])
log = logging.getLogger(__name__)

# shortcut: in-memory vision drafts when Postgres is down; upgrade to DB/Redis
_VISION_DRAFTS: dict[str, dict[str, Any]] = {}
_UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads"


class MarketAnalyzeRequest(BaseModel):
    symbol: str = Field(min_length=3, max_length=32)
    timeframe: str = "1h"
    asset_class: Literal["crypto", "stock", "forex"] = "crypto"
    sync: bool = Field(
        default=True,
        description="Run inline (default). Set false to enqueue RQ when Redis is up.",
    )


@router.post("/market")
def analyze_market(
    body: MarketAnalyzeRequest,
    user: AuthUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        horizon_for_timeframe(body.timeframe)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if body.asset_class != "crypto":
        raise HTTPException(
            status_code=501,
            detail=f"{body.asset_class} providers not implemented yet",
        )

    settings = get_settings()
    analysis_id = uuid.uuid4()
    persisted = False
    try:
        row = Analysis(
            id=analysis_id,
            user_id=user.id,
            type="market",
            symbol=body.symbol.upper(),
            asset_class=body.asset_class,
            timeframe=body.timeframe,
            status="queued",
        )
        db.add(row)
        db.commit()
        persisted = True
    except Exception:
        log.warning("DB unavailable — returning inline analysis without persistence")
        db.rollback()

    # shortcut: sync by default until Redis worker is always deployed
    if body.sync or not persisted:
        if persisted:
            try:
                report = execute_market_analysis_job(
                    str(analysis_id), body.symbol, body.timeframe, body.asset_class
                )
            except Exception as exc:
                raise HTTPException(status_code=500, detail=f"analysis failed: {exc}") from exc
        else:
            try:
                report = run_market_analysis(body.symbol, body.timeframe, body.asset_class)
            except Exception as exc:
                raise HTTPException(status_code=500, detail=f"analysis failed: {exc}") from exc
        return {
            "id": str(analysis_id) if persisted else None,
            "status": report.get("status", "completed"),
            "persisted": persisted,
            "kronos_experimental": settings.kronos_experimental,
            "report": report,
        }

    # async enqueue path
    try:
        from redis import Redis
        from rq import Queue

        q = Queue(connection=Redis.from_url(settings.redis_url))
        q.enqueue(
            execute_market_analysis_job,
            str(analysis_id),
            body.symbol,
            body.timeframe,
            body.asset_class,
            job_timeout=600,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"queue unavailable: {exc}") from exc

    return {
        "id": str(analysis_id),
        "status": "queued",
        "persisted": True,
        "poll": f"/api/v1/analysis/{analysis_id}",
        "kronos_experimental": settings.kronos_experimental,
    }


class ConfirmImageRequest(BaseModel):
    analysis_id: str
    symbol: str = Field(min_length=3, max_length=32)
    timeframe: str = "1h"
    asset_class: Literal["crypto", "stock", "forex"] = "crypto"
    sync: bool = True


@router.post("/image")
async def analyze_image(
    file: UploadFile = File(...),
    user: AuthUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    raw = await file.read()
    try:
        prepared = prepare_upload(raw, settings.upload_max_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    analysis_id = uuid.uuid4()
    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = _UPLOAD_DIR / f"{analysis_id}.png"
    path.write_bytes(prepared.content)

    try:
        vision = analyze_chart_image(prepared.content, prepared.mime)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    levels = [lv.model_dump() for lv in calibrate_levels(vision)]
    confirm = needs_confirmation(vision)
    draft = {
        "user_id": str(user.id),
        "vision": vision.model_dump(),
        "calibrated_levels": levels,
        "image_path": str(path),
        "image_mime": prepared.mime,
        "image_size": {"width": prepared.width, "height": prepared.height},
    }
    _VISION_DRAFTS[str(analysis_id)] = draft

    persisted = False
    try:
        row = Analysis(
            id=analysis_id,
            user_id=user.id,
            type="image",
            symbol=vision.symbol,
            asset_class=vision.asset_class,
            timeframe=vision.timeframe,
            status="awaiting_confirmation" if confirm else "vision_done",
        )
        db.add(row)
        db.commit()
        persisted = True
    except Exception:
        log.warning("DB unavailable — vision draft kept in memory only")
        db.rollback()

    return {
        "id": str(analysis_id),
        "status": "awaiting_confirmation" if confirm else "vision_done",
        "persisted": persisted,
        "requires_confirmation": confirm,
        "vision": vision.model_dump(),
        "calibrated_levels": levels,
        "next": (
            "POST /api/v1/analyze/image/confirm with symbol+timeframe"
            if confirm
            else "ready to confirm and continue"
        ),
        "disclaimer": (
            "Not financial advice. Screenshot prices are unverified. "
            "Image text was treated as untrusted data. Images are sent to OpenAI as processor."
        ),
    }


@router.post("/image/confirm")
def confirm_image_analysis(
    body: ConfirmImageRequest,
    user: AuthUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    draft = _VISION_DRAFTS.get(body.analysis_id)
    if draft is None:
        raise HTTPException(
            status_code=404,
            detail="vision draft not found (restart clears memory)",
        )
    if draft["user_id"] != str(user.id) and not get_settings().dev_auth_bypass:
        raise HTTPException(status_code=403, detail="forbidden")

    try:
        horizon_for_timeframe(body.timeframe)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if body.asset_class != "crypto":
        raise HTTPException(
            status_code=501,
            detail="only crypto market continuation is implemented",
        )

    try:
        report = run_market_analysis(body.symbol, body.timeframe, body.asset_class)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"analysis failed: {exc}") from exc

    report["vision"] = {
        "detected": draft["vision"],
        "calibrated_levels": draft["calibrated_levels"],
        "confirmed_symbol": body.symbol.upper(),
        "confirmed_timeframe": body.timeframe,
        "label": "Observed on chart (vision) + confirmed by user",
    }
    # never trust approximate screenshot price as live
    if report.get("model_forecast"):
        report["model_forecast"]["note"] = (
            "Kronos ran on provider OHLCV after confirmation — never on the image pixels."
        )

    try:
        aid = uuid.UUID(body.analysis_id)
        row = db.get(Analysis, aid)
        if row and row.user_id == user.id:
            row.symbol = body.symbol.upper()
            row.timeframe = body.timeframe
            row.asset_class = body.asset_class
            row.status = report.get("status", "completed")
            db.commit()
    except Exception:
        db.rollback()

    return {
        "id": body.analysis_id,
        "status": report.get("status", "completed"),
        "kronos_experimental": get_settings().kronos_experimental,
        "report": report,
    }
