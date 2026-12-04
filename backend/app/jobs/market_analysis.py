"""Job entry for market analysis (RQ or inline)."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime

from app.db.session import SessionLocal
from app.models import Analysis, AnalysisResult
from app.services.analysis_pipeline import run_market_analysis

log = logging.getLogger(__name__)


def execute_market_analysis_job(
    analysis_id: str,
    symbol: str,
    timeframe: str,
    asset_class: str = "crypto",
) -> dict:
    report = run_market_analysis(symbol, timeframe, asset_class)
    db = SessionLocal()
    try:
        aid = uuid.UUID(analysis_id)
        row = db.get(Analysis, aid)
        if row is None:
            return report
        if report.get("status") == "completed":
            row.status = "completed"
            row.error = None
            result = AnalysisResult(
                analysis_id=aid,
                report_json=report,
                forecast_json=report.get("model_forecast"),
                data_source=report["data_provenance"]["provider"],
                data_fetched_at=datetime.fromisoformat(
                    report["data_provenance"]["fetched_at"]
                ),
                candle_count=report["data_provenance"]["candle_count"],
                kronos_model=report["model_forecast"].get("model"),
                forecast_horizon=report["model_forecast"].get("horizon"),
                lookback=report["model_forecast"].get("lookback"),
            )
            db.add(result)
        else:
            row.status = "failed"
            row.error = str(report.get("error") or report.get("reason"))
        db.commit()
    except Exception:
        log.exception("failed to persist analysis %s", analysis_id)
        db.rollback()
    finally:
        db.close()
    return report
