"""Regenerate the fictitious four-hour arrival profile, including ties."""

import csv
from pathlib import Path
from random import Random

counts = [32, 42, 55, 62, 51, 35, 26, 30, 44, 59, 65, 52, 36, 29, 23, 18]
rng = Random(427)
path = Path(__file__).resolve().parents[1] / "examples" / "terminal.csv"
with path.open("w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["id", "chegada_s", "atendimento_s"])
    i = 0
    for k, n in enumerate(counts):
        for t in sorted(rng.randrange(900) for _ in range(n)):
            i += 1
            writer.writerow([f"P{i:04}", k * 900 + t, rng.randint(70, 170)])
