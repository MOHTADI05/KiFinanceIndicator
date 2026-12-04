"""Evaluation metrics for close forecasts and calibration."""

from __future__ import annotations

from typing import Any

import numpy as np


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(y_true - y_pred)))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def directional_accuracy(y_true: np.ndarray, y_pred: np.ndarray, y_ref: float) -> float:
    """Share of steps where predicted sign of change matches realized sign.

    Uses the last historical close as reference for the first step, then
    evaluates the final-horizon move vs reference for a single summary score
    when arrays are horizon vectors — here we score end-of-horizon direction.
    """
    true_dir = np.sign(y_true[-1] - y_ref)
    pred_dir = np.sign(y_pred[-1] - y_ref)
    if true_dir == 0:
        return float("nan")
    return float(true_dir == pred_dir)


def pointwise_directional_accuracy(
    y_true: np.ndarray, y_pred: np.ndarray, y_ref: float
) -> float:
    """Per-step directional accuracy vs last historical close."""
    true_dirs = np.sign(y_true - y_ref)
    pred_dirs = np.sign(y_pred - y_ref)
    mask = true_dirs != 0
    if not np.any(mask):
        return float("nan")
    return float(np.mean(true_dirs[mask] == pred_dirs[mask]))


def band_coverage(y_true: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> float:
    """Fraction of realized points falling inside [lower, upper]."""
    inside = (y_true >= lower) & (y_true <= upper)
    return float(np.mean(inside))


def summarize_window_scores(rows: list[dict[str, Any]]) -> dict[str, float]:
    if not rows:
        return {}
    keys = [k for k in rows[0] if isinstance(rows[0][k], (int, float))]
    out: dict[str, float] = {}
    for key in keys:
        vals = [r[key] for r in rows if r.get(key) is not None and not _is_nan(r[key])]
        if vals:
            out[key] = float(np.mean(vals))
    out["n_windows"] = float(len(rows))
    return out


def _is_nan(v: Any) -> bool:
    try:
        return bool(np.isnan(v))
    except (TypeError, ValueError):
        return False
