"""Graphify usa uma cópia temporária apenas dos fontes do aplicativo."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    shutil.copyfile(root / "desktop.py", Path(tmp) / "desktop.py")
    for folder in ("infra", "src", "scripts", "tests"):
        for file in (root / folder).rglob("*"):
            if file.suffix in (".py", ".ts", ".tsx", ".mjs", ".sql"):
                target = Path(tmp) / file.relative_to(root)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
    subprocess.run(
        [sys.executable, "-m", "graphify", "update", "."],
        cwd=tmp,
        env={**os.environ, "PYTHONUTF8": "1"},
        check=True,
    )
    out = root / "graphify-out"
    out.mkdir(exist_ok=True)
    for name in ("graph.json", "graph.html", "GRAPH_REPORT.md"):
        file = Path(tmp) / "graphify-out" / name
        if file.exists():
            shutil.copyfile(file, out / name)
    if not (Path(tmp) / "graphify-out/graph.json").exists():
        raise RuntimeError("A extração não gerou graph.json.")
