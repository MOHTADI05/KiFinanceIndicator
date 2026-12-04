"""Analysis enqueue endpoints."""

from __future__ import annotations

import logging
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import AuthUser, get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.jobs.market_analysis import execute_market_analysis_job
from app.models import Analysis
from app.services.analysis_pipeline import run_market_analysis
from app.services.horizon import horizon_for_timeframe

router = APIRouter(prefix="/analyze", tags=["analyze"])
log = logging.getLogger(__name__)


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
