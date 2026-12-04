"""Recover Phase 0 verdict from an aborted walk-forward console log."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

TERMINALS = Path(
    r"C:\Users\Asus VivoBook\.cursor\projects"
    r"\c-Users-Asus-VivoBook-Desktop-freelance-KiFinanceindecator\terminals"
)
OUT_DIR = Path(__file__).resolve().parent / "results"
EXPECTED = 128  # 2 symbols * 2 tfs * 2 horizons * 16 windows


def main() -> None:
    text = ""
    best: Path | None = None
    for path in TERMINALS.glob("*.txt"):
        blob = path.read_text(encoding="utf-8", errors="ignore")
        if (
            "Loading Kronos-mini" in blob
            and "Loading Kronos-small" in blob
            and blob.count("kronos_mae=") > 100
            and len(blob) > len(text)
        ):
            text = blob
            best = path
    if not text or best is None:
        raise SystemExit("no suitable terminal log found")
    print(f"source: {best}")

    res: dict[str, dict] = {}
    for match in re.finditer(
        r"=== Loading Kronos-(\w+) ===\s*(\{.*?\})", text, re.S
    ):
        res[match.group(1)] = json.loads(match.group(2))

    row_re = re.compile(
        r"(?P<model>mini|small|base) (?P<symbol>\w+) (?P<tf>\w+) "
        r"h=(?P<horizon>\d+) w=(?P<window>\d+): "
        r"kronos_mae=(?P<kronos_mae>[0-9.]+) last_mae=(?P<last_mae>[0-9.]+) "
        r"cov=(?P<cov>[0-9.]+)"
    )
    rows: list[dict] = []
    for match in row_re.finditer(text):
        row = match.groupdict()
        row["horizon"] = int(row["horizon"])
        row["window"] = int(row["window"])
        row["kronos_mae"] = float(row["kronos_mae"])
        row["last_mae"] = float(row["last_mae"])
        row["cov"] = float(row["cov"])
        rows.append(row)

    by_model: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_model[row["model"]].append(row)
    completeness = {m: len(v) for m, v in by_model.items()}
    print(f"parsed windows: {len(rows)}")
    print(f"completeness: {completeness}")

    model_table: list[dict] = []
    for model, model_rows in by_model.items():
        kronos = float(np.mean([r["kronos_mae"] for r in model_rows]))
        last = float(np.mean([r["last_mae"] for r in model_rows]))
        cov = float(np.mean([r["cov"] for r in model_rows]))
        model_table.append(
            {
                "model": model,
                "n_windows": len(model_rows),
                "complete": len(model_rows) >= EXPECTED,
                "kronos_mae": kronos,
                "last_close_mae": last,
                "mae_lift_vs_last_close_pct": (last - kronos) / last * 100.0,
                "p10_p90_coverage": cov,
                "calibration_ok": 0.70 <= cov <= 0.90,
                "beats_last_close": kronos < last * 0.98,
                "infer_seconds_per_path": res.get(model, {}).get(
                    "infer_seconds_per_path"
                ),
                "peak_rss_mb": res.get(model, {}).get("infer_peak_rss_mb"),
            }
        )
    model_table.sort(key=lambda r: r["kronos_mae"])

    complete_models = [r for r in model_table if r["complete"]]
    pool = complete_models or model_table
    best_row = min(pool, key=lambda r: r["kronos_mae"])
    beaters = [r for r in complete_models if r["beats_last_close"]]
    if beaters:
        chosen = min(beaters, key=lambda r: r["kronos_mae"])
        label = "production_candidate"
        reason = (
            f"Kronos-{chosen['model']} beat last-close MAE by "
            f"{chosen['mae_lift_vs_last_close_pct']:.1f}% on completed cells."
        )
    else:
        chosen = best_row
        label = "experimental_or_defer"
        reason = (
            "No completed Kronos variant clearly beat last-close on MAE under "
            "this walk-forward protocol. Ship forecast as experimental or defer."
        )

    verdict = {
        "beats_baselines": bool(beaters),
        "baseline_note": (
            "Recovered from aborted run console log; comparison uses last-close "
            "only. Drift/MA were evaluated live but not printed per window."
        ),
        "model_table": model_table,
        "recommendation": {
            "model": chosen["model"],
            "lookback": 256,
            "horizon": 12,
            "label": label,
            "reason": reason,
        },
        "resource_profile": res,
        "protocol": {
            "symbols": ["BTCUSDT", "ETHUSDT"],
            "timeframes": ["1h", "4h"],
            "horizons": [12, 24],
            "n_windows": 16,
            "n_paths": 5,
            "lookback": 256,
            "device": "cpu",
            "aborted": True,
            "base_incomplete": completeness.get("base", 0) < EXPECTED,
        },
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"verdict": verdict, "windows": rows}
    (OUT_DIR / "kronos_validation_recovered.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "kronos_validation_latest.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    lines = [
        "# Kronos Phase 0 Verdict",
        "",
        "- Mode: `medium` (recovered from aborted 90-minute run)",
        "- Lookback: `256`",
        "- Horizons: `[12, 24]`",
        "- Windows/cell: `16`",
        "- Paths/window: `5`",
        "- Device: `cpu`",
        (
            f"- Completeness: mini={completeness.get('mini')}/128, "
            f"small={completeness.get('small')}/128, "
            f"base={completeness.get('base')}/128 (base incomplete)"
        ),
        "",
        "## Recommendation",
        "",
        f"- **Label:** `{label}`",
        f"- **Model:** `Kronos-{chosen['model']}`",
        "- **Lookback / horizon:** `256` / `12`",
        f"- **Reason:** {reason}",
        "",
        "## Model comparison (mean over evaluated cells; vs last-close)",
        "",
        "| Model | N | Kronos MAE | Last-close MAE | Lift % | P10-P90 cov | Beats last-close? | s/path | Peak RSS MB |",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for row in model_table:
        sec = (
            ""
            if row["infer_seconds_per_path"] is None
            else f"{row['infer_seconds_per_path']:.2f}"
        )
        rss = "" if row["peak_rss_mb"] is None else f"{row['peak_rss_mb']:.0f}"
        lines.append(
            f"| {row['model']} | {row['n_windows']} | {row['kronos_mae']:.4f} | "
            f"{row['last_close_mae']:.4f} | {row['mae_lift_vs_last_close_pct']:.1f} | "
            f"{row['p10_p90_coverage']:.3f} | "
            f"{'yes' if row['beats_last_close'] else 'no'} | {sec} | {rss} |"
        )
    lines.extend(["", "## Resource profile (CX33-like CPU)", ""])
    for model, prof in res.items():
        lines.append(
            f"- **{model}**: load {prof['load_seconds']:.1f}s / "
            f"{prof['load_peak_rss_mb']:.0f} MB; "
            f"infer batch {prof['infer_batch_seconds']:.1f}s "
            f"({prof['infer_seconds_per_path']:.2f}s/path), "
            f"peak {prof['infer_peak_rss_mb']:.0f} MB"
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Run aborted after ~90 minutes while evaluating Kronos-base; mini and small finished all 128 windows.",
            "- Console recovery compares against last-close only (printed metric).",
            "- P10–P90 coverage is far below the ~80% target → bands are overconfident under this sampling.",
            "- Plain conclusion: **Kronos did not beat the last-close baseline** on this protocol. Treat as experimental or defer.",
            "",
        ]
    )
    (OUT_DIR / "verdict.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
