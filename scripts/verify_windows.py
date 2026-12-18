"""Ensaio de abertura do executável e chamadas reais com banco descartável."""

import base64
import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import psutil

root = Path(__file__).resolve().parents[1]
package = root / "release" / "InfraIntelligence"
port = 28766


def api(route, body=None):
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/" + route,
        data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=50) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(exc.read().decode()) from exc


def main():
    with tempfile.TemporaryDirectory() as folder:
        env = {
            **os.environ,
            "INFRA_DB": str(Path(folder) / "infra.sqlite"),
            "INFRA_NO_BROWSER": "1",
            "INFRA_PORT": str(port),
        }
        start = time.monotonic()
        process = subprocess.Popen(
            [str(package / "InfraIntelligence.exe")],
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        parent = psutil.Process(process.pid)
        try:
            while time.monotonic() - start < 30:
                if process.poll() is not None:
                    raise RuntimeError("Executável encerrado durante a abertura")
                try:
                    state = api("state")
                    break
                except urllib.error.URLError:
                    time.sleep(0.1)
            else:
                raise TimeoutError("Abertura excedeu 30 segundos")
            assert state["runs"][1]["result"]["p95"] == 407
            print("API disponível em segundos", round(time.monotonic() - start, 3))
            print(
                "RSS ao abrir",
                sum(
                    p.memory_info().rss
                    for p in [parent, *parent.children(recursive=True)]
                ),
            )
            print(
                "Bytes em disco",
                sum(p.stat().st_size for p in package.rglob("*") if p.is_file()),
            )
            params = {
                "flights": [{"id": "V1", "start": 0, "end": 10, "span": 15}],
                "stands": [{"id": "A", "width": 30, "cost": 75}],
                "buffer": 5,
            }
            api(
                "study",
                {
                    "pid": 1,
                    "kind": "apron",
                    "title": "Teste",
                    "source": "Teste",
                    "params": params,
                },
            )
            assert api("studies?pid=1&id=1")["result"]["rows"][0]["Posição"] == "A"

            def encoded(name):
                return base64.b64encode(
                    (root / "examples" / name).read_bytes()
                ).decode()

            api(
                "study",
                {
                    "pid": 1,
                    "kind": "ifc",
                    "title": "Modelo",
                    "source": "Teste",
                    "filename": "teste.ifc",
                    "file": encoded("parede.ifc"),
                    "ids": encoded("parede.ids"),
                },
            )
            study = api("studies?pid=1&id=2")["result"]
            assert study["meshes"] and study["checks"][0]["Falhas"] == 0
            api(
                "study",
                {
                    "pid": 1,
                    "kind": "staff",
                    "source": "Exemplo",
                    "title": "Equipe",
                    "params": {
                        "arrivals": [15, 40, 22, 10],
                        "rates": [80, 70, 75, 90],
                        "maximum": 5,
                        "capacity": 10,
                        "queueLimit": 30,
                        "penalty": 2,
                        "seed": 427,
                        "budget": 60,
                        "method": "nsga2",
                    },
                },
            )
            assert api("studies?pid=1&id=3")["result"]["rows"]
            api(
                "job",
                {
                    "pid": 1,
                    "did": 1,
                    "method": "lhs",
                    "low": 6,
                    "high": 8,
                    "seed": 10,
                    "replicas": 4,
                    "spread": 20,
                    "interest": 8,
                    "years": 5,
                    "shifts": 365,
                    "capex": 1000,
                    "maintenance": 200,
                    "benefit": 500000,
                    "source": "Exemplo",
                    "seconds": 60,
                    "cpu": 100,
                    "memory": 256,
                },
            )
            for _ in range(150):
                job = api("jobs?pid=1&id=1")
                if job["status"] == "Concluído":
                    break
                time.sleep(0.1)
            assert job["done"] == 12, job["error"]
            print("OK • posição, IFC e 12 avaliações")
        finally:
            children = parent.children(recursive=True) if parent.is_running() else []
            process.terminate()
            process.wait()
            for p in children:
                if p.is_running():
                    p.terminate()
            psutil.wait_procs(children, timeout=4)


if __name__ == "__main__":
    main()
