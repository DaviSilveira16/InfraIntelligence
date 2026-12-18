"""Medição do núcleo, sem navegador nem servidor HTTP."""

import argparse
import json
import platform
import statistics
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import psutil

from infra import VERSION
from infra.core import ROOT, SAMPLE, Store, digest, now


def run(output):
    proc = psutil.Process()

    def family():
        return [proc] + proc.children(recursive=True)

    def cpu():
        return sum(p.cpu_times().user + p.cpu_times().system for p in family())

    def rss():
        return sum(p.memory_info().rss for p in family())

    samples = []
    for _ in range(5):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.sqlite"
            t0 = time.perf_counter()
            c0 = cpu()
            with ProcessPoolExecutor(1) as pool:
                store = Store(path, pool)
                store.seed()
                state = store.state(1)
                elapsed = time.perf_counter() - t0
                used = cpu() - c0
                assert state["best"] == 2
                samples.append(
                    {
                        "elapsed_s": round(elapsed, 5),
                        "cpu_s": used,
                        "rss_bytes": rss(),
                        "db_bytes": path.stat().st_size,
                    }
                )
    report = {
        "at": now(),
        "app": VERSION,
        "os": platform.platform(),
        "processor": platform.processor(),
        "logical_cpu": psutil.cpu_count(),
        "ram_bytes": psutil.virtual_memory().total,
        "python": platform.python_version(),
        "data_bytes": SAMPLE.stat().st_size,
        "sha256": digest(SAMPLE.read_bytes()),
        "passengers": 659,
        "desks": [6, 7, 8],
        "dist_bytes": sum(
            p.stat().st_size for p in (ROOT / "dist").rglob("*") if p.is_file()
        ),
        "samples": samples,
        "median": {k: statistics.median(s[k] for s in samples) for k in samples[0]},
    }
    print(json.dumps(report["median"]))
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / ".local" / f"benchmark-{VERSION}.json",
    )
    output = parser.parse_args().output
    output.parent.mkdir(parents=True, exist_ok=True)
    run(output)
