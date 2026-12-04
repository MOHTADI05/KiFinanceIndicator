"""Directional outlook from forecast paths — not a trade signal."""

from __future__ import annotations

from typing import Any

import numpy as np


def classify_direction(
    last_close: float,
    median_closes: np.ndarray,
    atr: float | None,
    path_end_closes: np.ndarray | None = None,
) -> dict[str, Any]:
    if last_close <= 0 or len(median_closes) == 0:
        return {
            "outlook": "unavailable",
            "reason": "missing price or forecast",
            "disclaimer": "Not financial advice. No buy/sell signal.",
        }

    end = float(median_closes[-1])
    pct = (end - last_close) / last_close * 100.0
    # volatility-adjusted threshold: 0.5 * ATR / price, floor 0.15%
    if atr and atr > 0:
        thresh_pct = max(0.15, (0.5 * atr / last_close) * 100.0)
    else:
        thresh_pct = 0.25

    # path consistency / reversal dampening
    confidence = "medium"
    if len(median_closes) >= 3:
        early = float(median_closes[len(median_closes) // 3])
        mid = float(median_closes[2 * len(median_closes) // 3])
        signs = [
            np.sign(early - last_close),
            np.sign(mid - last_close),
            np.sign(end - last_close),
        ]
        if signs[0] != 0 and signs[-1] != 0 and signs[0] != signs[-1]:
            confidence = "low"
            thresh_pct *= 1.5

    if pct > thresh_pct:
        outlook = "bullish"
    elif pct < -thresh_pct:
        outlook = "bearish"
    else:
        outlook = "neutral"

    pos_share = neg_share = None
    if path_end_closes is not None and len(path_end_closes) > 0:
        pos_share = float(np.mean(path_end_closes > last_close))
        neg_share = float(np.mean(path_end_closes < last_close))

    factors = [
        f"median end-move {pct:.3f}% vs threshold ±{thresh_pct:.3f}%",
        f"last_close={last_close:.6g}, median_end={end:.6g}",
    ]
    if confidence == "low":
        factors.append("forecast path shows intra-horizon reversal → confidence reduced")

    return {
        "outlook": outlook,
        "confidence": confidence,
        "expected_pct_move": pct,
        "threshold_pct": thresh_pct,
        "positive_path_share": pos_share,
        "negative_path_share": neg_share,
        "factors": factors,
        "disclaimer": "Not financial advice. Outlook is observational, not a buy/sell signal.",
    }
