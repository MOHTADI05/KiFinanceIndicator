"""CPU timing and peak RSS measurement helpers."""

from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator

import psutil


@dataclass
class ResourceSample:
    elapsed_seconds: float
    peak_rss_mb: float
    start_rss_mb: float


@contextmanager
def measure_resources(poll_interval: float = 0.05) -> Iterator[ResourceSample]:
    """Measure wall time and peak RSS for the current process."""
    process = psutil.Process(os.getpid())
    start_rss = process.memory_info().rss / (1024 * 1024)
    peak = {"rss_mb": start_rss}
    stop = threading.Event()

    def _poll() -> None:
        while not stop.wait(poll_interval):
            try:
                rss = process.memory_info().rss / (1024 * 1024)
                if rss > peak["rss_mb"]:
                    peak["rss_mb"] = rss
            except (psutil.Error, OSError):
                break

    thread = threading.Thread(target=_poll, daemon=True)
    thread.start()
    t0 = time.perf_counter()
    sample = ResourceSample(elapsed_seconds=0.0, peak_rss_mb=start_rss, start_rss_mb=start_rss)
    try:
        yield sample
    finally:
        elapsed = time.perf_counter() - t0
        stop.set()
        thread.join(timeout=1.0)
        try:
            final_rss = process.memory_info().rss / (1024 * 1024)
            peak["rss_mb"] = max(peak["rss_mb"], final_rss)
        except (psutil.Error, OSError):
            pass
        sample.elapsed_seconds = elapsed
        sample.peak_rss_mb = peak["rss_mb"]
