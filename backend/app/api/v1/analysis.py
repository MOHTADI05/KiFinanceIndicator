"""Analysis CRUD stubs — jobs wired in later phases."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import AuthUser, get_current_user
from app.db.session import get_db
from app.models import Analysis

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("/history")
def history(
    user: AuthUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    rows = (
        db.query(Analysis)
        .filter(Analysis.user_id == user.id)
        .order_by(Analysis.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "items": [
            {
                "id": str(a.id),
                "type": a.type,
                "symbol": a.symbol,
                "timeframe": a.timeframe,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in rows
        ]
    }


@router.get("/{analysis_id}")
def get_analysis(
    analysis_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    a = db.get(Analysis, analysis_id)
    if a is None or a.user_id != user.id:
        raise HTTPException(status_code=404, detail="not found")
    result = a.result
    return {
        "id": str(a.id),
        "type": a.type,
        "symbol": a.symbol,
        "timeframe": a.timeframe,
        "status": a.status,
        "error": a.error,
        "created_at": a.created_at.isoformat() if a.created_at else None,
        "result": None
        if result is None
        else {
            "report_json": result.report_json,
            "forecast_json": result.forecast_json,
            "data_source": result.data_source,
            "data_fetched_at": result.data_fetched_at.isoformat()
            if result.data_fetched_at
            else None,
            "candle_count": result.candle_count,
        },
        "disclaimer": "Not financial advice. No buy/sell signals.",
    }
