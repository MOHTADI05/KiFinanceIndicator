"""Load Kronos models and sample multiple forecast paths.

Official KronosPredictor averages sample_count internally. For percentile
bands we call predict(sample_count=1) repeatedly and stack paths.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

MODEL_SPECS: dict[str, dict[str, Any]] = {
    "mini": {
        "model_id": "NeoQuasar/Kronos-mini",
        "tokenizer_id": "NeoQuasar/Kronos-Tokenizer-2k",
        "max_context": 2048,
    },
    "small": {
        "model_id": "NeoQuasar/Kronos-small",
        "tokenizer_id": "NeoQuasar/Kronos-Tokenizer-base",
        "max_context": 512,
    },
    "base": {
        "model_id": "NeoQuasar/Kronos-base",
        "tokenizer_id": "NeoQuasar/Kronos-Tokenizer-base",
        "max_context": 512,
    },
}


def ensure_kronos_on_path(vendor_root: Path | None = None) -> Path:
    root = vendor_root or (
        Path(__file__).resolve().parents[1] / "vendor" / "kronos"
    )
    if not root.exists():
        raise FileNotFoundError(
            f"Kronos vendor checkout missing at {root}. "
            "Clone https://github.com/shiyu-coder/Kronos into research/vendor/kronos"
        )
    path = str(root)
    if path not in sys.path:
        sys.path.insert(0, path)
    return root


@dataclass
class KronosBundle:
    key: str
    predictor: Any
    model_id: str
    tokenizer_id: str
    max_context: int


def load_kronos(model_key: str, device: str = "cpu") -> KronosBundle:
    if model_key not in MODEL_SPECS:
        raise ValueError(f"unknown Kronos model key: {model_key}")
    ensure_kronos_on_path()
    from model import Kronos, KronosPredictor, KronosTokenizer  # type: ignore

    spec = MODEL_SPECS[model_key]
    tokenizer = KronosTokenizer.from_pretrained(spec["tokenizer_id"])
    model = Kronos.from_pretrained(spec["model_id"])
    predictor = KronosPredictor(
        model,
        tokenizer,
        device=device,
        max_context=spec["max_context"],
    )
    return KronosBundle(
        key=model_key,
        predictor=predictor,
        model_id=spec["model_id"],
        tokenizer_id=spec["tokenizer_id"],
        max_context=spec["max_context"],
    )


def sample_close_paths(
    bundle: KronosBundle,
    history: pd.DataFrame,
    future_timestamps: pd.Series,
    *,
    n_paths: int = 10,
    temperature: float = 0.6,
    top_p: float = 0.9,
) -> np.ndarray:
    """Return array shape (n_paths, horizon) of close forecasts."""
    lookback = min(len(history), bundle.max_context)
    hist = history.iloc[-lookback:].copy()
    x_df = hist[["open", "high", "low", "close", "volume"]].copy()
    # Kronos amount ≈ volume * typical price when unavailable.
    x_df["amount"] = x_df["volume"] * x_df[["open", "high", "low", "close"]].mean(axis=1)
    x_ts = pd.to_datetime(hist["timestamp"], utc=True)
    y_ts = pd.to_datetime(future_timestamps, utc=True)
    pred_len = len(y_ts)

    paths: list[np.ndarray] = []
    for _ in range(n_paths):
        pred = bundle.predictor.predict(
            df=x_df,
            x_timestamp=x_ts,
            y_timestamp=y_ts,
            pred_len=pred_len,
            T=temperature,
            top_p=top_p,
            sample_count=1,
            verbose=False,
        )
        paths.append(pred["close"].to_numpy(dtype=np.float64))
    return np.stack(paths, axis=0)


def path_percentiles(paths: np.ndarray) -> dict[str, np.ndarray]:
    return {
        "p10": np.percentile(paths, 10, axis=0),
        "p50": np.percentile(paths, 50, axis=0),
        "p90": np.percentile(paths, 90, axis=0),
        "mean": np.mean(paths, axis=0),
    }
