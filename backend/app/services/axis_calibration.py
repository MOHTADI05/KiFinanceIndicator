"""Map pixel Y → price from axis labels. Never trust model price for levels."""

from __future__ import annotations

from app.schemas.vision import AxisLabel, CalibratedLevel, VisionChartResult


def _fit_axis(labels: list[AxisLabel]) -> tuple[float, float] | None:
    pts = [
        (lab.pixel_y, lab.price)
        for lab in labels
        if lab.pixel_y is not None and lab.price is not None
    ]
    if len(pts) < 2:
        return None
    # linear: price = a * y + b using first/last sorted by y
    pts = sorted(pts, key=lambda p: p[0])
    y0, p0 = pts[0]
    y1, p1 = pts[-1]
    if abs(y1 - y0) < 1e-6:
        return None
    a = (p1 - p0) / (y1 - y0)
    b = p0 - a * y0
    return a, b


def calibrate_levels(vision: VisionChartResult) -> list[CalibratedLevel]:
    fit = _fit_axis(vision.price_axis_labels)
    out: list[CalibratedLevel] = []
    if fit is None:
        if not vision.level_candidates:
            return [
                CalibratedLevel(
                    kind="levels",
                    price=None,
                    pixel_y=None,
                    status="unavailable",
                    reason="axis labels unreadable",
                )
            ]
        for cand in vision.level_candidates:
            out.append(
                CalibratedLevel(
                    kind=cand.kind or "unknown",
                    price=None,
                    pixel_y=cand.pixel_y,
                    status="unavailable",
                    reason="axis labels unreadable",
                )
            )
        return out

    a, b = fit
    for cand in vision.level_candidates:
        if cand.pixel_y is None:
            out.append(
                CalibratedLevel(
                    kind=cand.kind or "unknown",
                    price=None,
                    pixel_y=None,
                    status="unavailable",
                    reason="missing pixel_y",
                )
            )
            continue
        price = a * cand.pixel_y + b
        out.append(
            CalibratedLevel(
                kind=cand.kind or "unknown",
                price=float(price),
                pixel_y=cand.pixel_y,
                status="ok",
                reason=None,
            )
        )
    return out


def needs_confirmation(vision: VisionChartResult, min_conf: float = 0.7) -> bool:
    if not vision.symbol or vision.symbol_confidence < min_conf:
        return True
    if not vision.timeframe or vision.timeframe_confidence < min_conf:
        return True
    return bool(vision.requires_confirmation)
