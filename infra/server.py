import base64
import json
import mimetypes
import multiprocessing
import os
import re
import sqlite3
import sys
import webbrowser
from concurrent.futures import ProcessPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import documents, jobs, observations, studies
from .core import DEFAULT, ROOT, SAMPLE, Store, event, integer
from .intake import Invalid, unique_keys
from .report import dossier, render

DIST = ROOT / "dist"
HOME = (
    Path(os.environ["LOCALAPPDATA"]) / "InfraIntelligence"
    if getattr(sys, "frozen", False)
    else ROOT / ".local"
)
DB = Path(os.environ.get("INFRA_DB", HOME / "infra.sqlite"))
PORT = int(os.environ.get("INFRA_PORT", "8765"))


class Handler(BaseHTTPRequestHandler):
    def reply(self, data, mime="application/json", status=200, download=None):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'",
        )
        if download:
            self.send_header(
                "Content-Disposition", f'attachment; filename="{download}"'
            )
        try:
            self.end_headers()
            self.wfile.write(data)
        except ConnectionError:
            self.close_connection = True

    def do_GET(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (
            self.headers.get("Host") != host
            or self.headers.get("Sec-Fetch-Site") == "cross-site"
            or self.headers.get("Origin", "http://" + host) != "http://" + host
        ):
            return self.reply({"error": "Origem recusada."}, status=403)
        try:
            self.dispatch()
        except Invalid as exc:
            self.reply({"error": str(exc), "issues": exc.issues}, status=400)
        except ModuleNotFoundError:
            self.reply(
                {
                    "error": "Dependência opcional indisponível. Execute setup.cmd para instalar os módulos completos."
                },
                status=400,
            )
        except (
            ValueError,
            TypeError,
            KeyError,
            OverflowError,
            RecursionError,
            sqlite3.IntegrityError,
        ):
            self.reply(
                {"error": "Confira os parâmetros e atualize a página."}, status=400
            )
        except (OSError, sqlite3.Error, RuntimeError):
            self.reply({"error": "Falha local durante o processamento."}, status=500)

    do_POST = do_GET

    def dispatch(self):
        store = self.server.store
        uri = urlsplit(self.path)
        path = uri.path
        query = parse_qs(uri.query)
        if self.command == "POST":
            length = int(self.headers.get("Content-Length", 0))
            if (
                self.headers.get("Content-Type") != "application/json"
                or not 0 < length <= 2800000
            ):
                raise Invalid("Envie JSON e arquivos até 2 MB.")
            body = json.loads(self.rfile.read(length), object_pairs_hook=unique_keys)
            pid = body.get("pid") if type(body) is dict else None
            if path == "/api/observation":
                return self.reply({"created": observations.publish(store, pid, body)})
            if path == "/api/revision":
                params = {
                    key: studies.read(store, pid, integer(body[key], 2**31))
                    for key in ("previous", "current")
                }
                return self.reply(
                    studies.isolated("revision", params, None, None, None)
                )
            if path == "/api/columns":
                raw = base64.b64decode(body["file"], validate=True)
                return self.reply(
                    studies.isolated(
                        "columns", {}, raw, Path(body["name"]).suffix.lower(), None
                    )
                )
            if path == "/api/triage":
                return self.reply(documents.triage(store, pid, body))
            if path == "/api/record":
                documents.record(store, pid, body)
                return self.reply(store.state(pid, body["did"]))
            if path == "/api/job-plan":
                from .lab import design_report

                with store.connect() as db:
                    store.dataset(db, pid, integer(body["did"], 2**31))
                return self.reply(design_report(body))
            if path == "/api/job":
                return self.reply({"id": jobs.create(store, pid, body["did"], body)})
            elif path == "/api/action":
                jobs.change(store, pid, body["jid"], body["action"])
                return self.reply(jobs.read(store, pid))
            elif path == "/api/study":
                return self.reply({"id": studies.add(store, pid, body)})
            elif path == "/api/finding":
                studies.review(store, pid, body)
                return self.reply(studies.read(store, pid, body["sid"]))
            elif path == "/api/note":
                studies.note(store, pid, body)
                return self.reply(store.state(pid, body["did"]))
            elif path == "/api/project":
                pid = store.create(body["name"], body["client"], body["author"])
            elif path == "/api/load":
                if body.get("sample") is True:
                    store.load(pid, SAMPLE.name, SAMPLE.read_bytes(), **DEFAULT)
                else:
                    store.load(
                        pid,
                        body["filename"],
                        base64.b64decode(body["file"], validate=True),
                        body["origin"],
                        body["license"],
                        body["limit"],
                        body["rate"],
                        body.get("mapping"),
                    )
            elif path == "/api/verify":
                store.verify(pid, body["did"], body["rid"])
                return self.reply(store.state(pid, body["did"]))
            elif path == "/api/run":
                try:
                    store.run(pid, body["did"], body["desks"], body["names"])
                except (TimeoutError, ArithmeticError, RuntimeError) as exc:
                    with store.connect() as db:
                        event(db, pid, f"Falha no cálculo • {type(exc).__name__}")
                    raise Invalid(
                        "Cálculo interrompido. Confira os dados e tente novamente."
                    ) from exc
            else:
                raise Invalid("Operação desconhecida.")
            return self.reply(store.state(pid))
        if path == "/sample.csv":
            return self.reply(SAMPLE.read_bytes(), "text/csv", download="terminal.csv")
        if path == "/sample-validation.csv":
            filename = "observacoes-terminal.csv"
            return self.reply(
                (SAMPLE.parent / filename).read_bytes(), "text/csv", download=filename
            )
        if path.startswith("/api/"):
            pid = int(query.get("pid", [1])[0])
            if path == "/api/models":
                from .models import MODEL_CATALOG

                return self.reply(list(MODEL_CATALOG.values()))
            if path == "/api/observations":
                return self.reply(
                    observations.read(
                        store, pid, int(query["did"][0]), int(query["rid"][0])
                    )
                )
            if path == "/api/evidence":
                return self.reply(
                    documents.matrix(
                        store,
                        pid,
                        query.get("q", [""])[0],
                        query.get("discipline", [""])[0],
                        query.get("mode", ["all"])[0],
                        int(query.get("page", [1])[0]),
                    )
                )
            if path == "/api/original":
                sid = int(query["id"][0])
                raw, ext = documents.original(store, pid, sid)
                return self.reply(
                    raw, "application/octet-stream", download=f"documento-{sid}.{ext}"
                )
            if path == "/api/bcf":
                from .issues import bcf

                entry = studies.read(store, pid, int(query["id"][0]))
                return self.reply(
                    bcf(entry), "application/zip", download="apontamentos.bcfzip"
                )
            if path in ("/api/jobs", "/api/studies"):
                identifier = int(query["id"][0]) if "id" in query else None
                reader = jobs.read if path == "/api/jobs" else studies.read
                entry = reader(store, pid, identifier)
                if (
                    path == "/api/studies"
                    and identifier
                    and query.get("format") == ["html"]
                ):
                    from .study_report import render as study_html

                    with store.connect() as db:
                        project = store.project(db, pid)
                    return self.reply(
                        study_html(project, entry).encode("utf8"),
                        "text/html; charset=utf-8",
                        download=f"estudo-{pid}-{identifier}.html",
                    )
                return self.reply(
                    entry,
                    download="estudo.json" if "export" in query else None,
                )
            did = int(query["did"][0]) if "did" in query else None
            state = store.state(pid, did)
            if path == "/api/state":
                return self.reply(state)
            if path == "/api/data" and state["dataset"]:
                with store.connect() as db:
                    row = store.dataset(db, pid, state["dataset"]["id"])
                    return self.reply(
                        row["rows_json"].encode(), download="passageiros.json"
                    )
            if path not in ("/api/report", "/api/json"):
                return self.reply({"error": "Não encontrado."}, status=404)
            if not state["runs"]:
                raise Invalid("Calcule pelo menos um cenário.")
            if path == "/api/report":
                return self.reply(
                    render(state).encode(),
                    "text/html; charset=utf-8",
                    download=f"estudo-{pid}-{state['dataset']['id']}.html",
                )
            if path == "/api/json":
                return self.reply(dossier(state), download="execucoes.json")
        if path not in ("/", "/index.html") and not re.fullmatch(
            r"/assets/[A-Za-z0-9_-]+\.(?:js|css|woff2|png)", path
        ):
            return self.reply({"error": "Não encontrado."}, status=404)
        file = (DIST / (path.lstrip("/") or "index.html")).resolve()
        if file.is_relative_to(DIST) and file.is_file():
            mime = {".js": "text/javascript", ".css": "text/css"}.get(file.suffix)
            return self.reply(
                file.read_bytes(),
                mime or mimetypes.guess_type(file)[0] or "application/octet-stream",
            )
        self.reply({"error": "Não encontrado."}, status=404)


def main():
    if not (DIST / "index.html").exists():
        raise SystemExit("Execute npm run build antes de iniciar.")
    with (
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as server,
        ProcessPoolExecutor(1) as pool,
    ):
        server.store = Store(DB, pool)
        server.store.seed()
        worker = jobs.Worker(server.store)
        worker.start()
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"InfraIntelligence • {url}", flush=True)
        if not os.getenv("INFRA_NO_BROWSER"):
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            worker.close()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
