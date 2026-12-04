"""Strict vision output schema. Image text is untrusted data, not instructions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class FieldConfidence(BaseModel):
    value: str | None = None
    confidence: float = Field(ge=0, le=1, default=0)


class TrendOut(BaseModel):
    direction: Literal["bullish", "bearish", "sideways"] | None = None
    evidence: str | None = None
    confidence: float = Field(ge=0, le=1, default=0)


class AxisLabel(BaseModel):
    text: str
    price: float | None = None
    pixel_y: float | None = None


class LevelCandidate(BaseModel):
    kind: Literal["support", "resistance"] | None = None
    pixel_y: float | None = None
    evidence: str | None = None


class PatternHit(BaseModel):
    name: str
    evidence: str | None = None


class VisionChartResult(BaseModel):
    symbol: str | None = None
    symbol_confidence: float = Field(ge=0, le=1, default=0)
    asset_class: Literal["crypto", "stock", "forex"] | None = None
    timeframe: str | None = None
    timeframe_confidence: float = Field(ge=0, le=1, default=0)
    chart_type: str | None = None
    candle_style: Literal["standard", "heikin_ashi", "unknown"] = "unknown"
    trend: TrendOut = Field(default_factory=TrendOut)
    visible_indicators: list[str] = Field(default_factory=list)
    price_axis_labels: list[AxisLabel] = Field(default_factory=list)
    level_candidates: list[LevelCandidate] = Field(default_factory=list)
    patterns: list[PatternHit] = Field(default_factory=list)
    approximate_current_price: float | None = None
    notes: str | None = None
    requires_confirmation: bool = True


class CalibratedLevel(BaseModel):
    kind: str
    price: float | None
    pixel_y: float | None
    status: Literal["ok", "unavailable"]
    reason: str | None = None
