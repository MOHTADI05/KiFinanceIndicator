#!/usr/bin/env python3
"""Phase 0 Kronos validation entrypoint.

Usage:
  python research/run_kronos_validation.py --quick
  python research/run_kronos_validation.py
  python research/run_kronos_validation.py --models mini,small
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.kronos_eval.walk_forward import EvalConfig, run_model_benchmark


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Walk-forward Kronos validation")
    p.add_argument("--quick", action="store_true", help="Fewer windows/paths for smoke test")
    p.add_argument(
        "--models",
        default="mini,small,base",
        help="Comma-separated model keys: mini,small,base",
    )
    p.add_argument("--symbols", default="BTCUSDT,ETHUSDT")
    p.add_argument("--timeframes", default="1h,4h")
    p.add_argument("--lookback", type=int, default=256)
    p.add_argument("--horizons", default="12,24")
    p.add_argument("--n-windows", type=int, default=24)
    p.add_argument("--n-paths", type=int, default=10)
    p.add_argument("--device", default="cpu")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    cfg = EvalConfig(
        symbols=[s.strip() for s in args.symbols.split(",") if s.strip()],
        timeframes=[s.strip() for s in args.timeframes.split(",") if s.strip()],
        models=[s.strip() for s in args.models.split(",") if s.strip()],
        lookback=args.lookback,
        horizons=[int(x) for x in args.horizons.split(",") if x.strip()],
        n_windows=args.n_windows,
        n_paths=args.n_paths,
        device=args.device,
    )
    payload = run_model_benchmark(cfg, quick=args.quick)
    rec = payload["verdict"]["recommendation"]
    print("\n=== VERDICT ===")
    print(f"label={rec['label']} model={rec['model']} lookback={rec['lookback']} horizon={rec['horizon']}")
    print(rec["reason"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
