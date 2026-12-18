import hashlib
import json
import platform
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path

from . import VERSION
from .domains import airport
from .intake import Invalid, parse, timestamp
from .review import Status, advance, check

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "terminal.csv"
DEFAULT = {
    "origin": "Gerador sintético local • semente 427",
    "license": "Exemplo de uso livre",
    "limit": 10,
    "rate": 5000,
}


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def label(value, size=80):
    if (
        type(value) is not str
        or not 1 <= len(value.strip()) <= size
        or any(not c.isprintable() for c in value)
    ):
        raise Invalid(f"Use texto de 1 a {size} caracteres visíveis.")
    return value.strip()


def integer(value, ceiling):
    if type(value) is not int or not 1 <= value <= ceiling:
        raise Invalid(f"Informe um inteiro de 1 a {ceiling}.")
    return value


def event(db, pid, detail):
    db.execute("INSERT INTO events VALUES(NULL,?,?,?)", (pid, now(), detail))


def calculate(rows, desks, limit, rate):
    return airport.simulate(rows, desks, limit * 60, rate)


class Store:
    def __init__(self, path, pool=None):
        self.path, self.pool = path, pool
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            schema = db.execute("PRAGMA user_version").fetchone()[0]
            if schema not in range(5):
                raise RuntimeError("Versão de banco incompatível.")
            for version in range(schema + 1, 5):
                db.executescript(
                    (ROOT / f"infra/{version:03}.sql").read_text(encoding="utf8")
                )

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=15)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db

    def create(self, name, client, author):
        with self.connect() as db:
            pid = db.execute(
                "INSERT INTO projects VALUES(NULL,?,?,?,?)",
                (label(name), label(client), label(author), now()),
            ).lastrowid
            event(db, pid, "Projeto criado")
            return pid

    def seed(self):
        with self.connect() as db:
            if db.execute("SELECT 1 FROM projects").fetchone():
                return
        pid = self.create("Terminal Norte", "Aeroporto Horizonte", "Analista local")
        self.load(pid, SAMPLE.name, SAMPLE.read_bytes(), **DEFAULT)
        self.run(
            pid,
            self.state(pid)["dataset"]["id"],
            [6, 7, 8],
            ["Referência", "Intermediário", "Expandido"],
        )

    def load(self, pid, filename, raw, origin, license, limit, rate, mapping=None):
        filename = label(filename, 160)
        if "/" in filename or chr(92) in filename:
            raise Invalid("Informe somente o nome do arquivo.")
        rows, warnings = parse(filename, raw, mapping)
        meta = {
            "filename": filename,
            "sha256": digest(raw),
            "origin": label(origin, 180),
            "license": label(license, 120),
            "at": now(),
            "count": len(rows),
            "warnings": warnings,
            "synthetic": raw == SAMPLE.read_bytes(),
            "limit": integer(limit, 240),
            "rate": integer(rate, 10000000),
            "schema": "passengers/1",
            "mapping": mapping,
            "transformations": "Colunas por nome, ID textual, tempos em segundos desde 06h local. Minutos declarados são multiplicados por 60.",
            "units": {
                "chegada_s": "s",
                "atendimento_s": "s",
                "cost": "centavos BRL",
                "p95": "s",
                "mean": "s",
                "maximum": "s",
                "end": "s",
                "rate": "centavos/balcão-h",
                "limit": "min",
            },
        }
        if mapping and mapping.get("arrival") == "iso8601":
            anchor = timestamp(mapping["start"])
            meta["time_anchor"] = {
                "original": mapping["start"],
                "utc": anchor.astimezone(UTC).isoformat(),
            }
            meta["transformations"] = (
                "Chegadas com fuso explícito convertidas para segundos decorridos desde o início da janela. A unidade declarada vale para o atendimento."
            )
        with self.connect() as db:
            self.project(db, pid)
            did = db.execute(
                "INSERT INTO datasets VALUES(NULL,?,?,?,?)",
                (pid, json.dumps(meta), raw, json.dumps(rows)),
            ).lastrowid
            event(
                db, pid, f"Base #{did} importada • {filename} • {len(rows)} registros"
            )
        return did

    def project(self, db, pid):
        row = db.execute(
            "SELECT * FROM projects WHERE id=?", (integer(pid, 2**31),)
        ).fetchone()
        if not row:
            raise Invalid("Projeto não encontrado.")
        return dict(row)

    def dataset(self, db, pid, did=None):
        if did is None:
            return db.execute(
                "SELECT * FROM datasets WHERE project=? ORDER BY id DESC LIMIT 1",
                (pid,),
            ).fetchone()
        row = db.execute(
            "SELECT * FROM datasets WHERE project=? AND id=?", (pid, did)
        ).fetchone()
        if not row:
            raise Invalid("Base ausente neste projeto.")
        return row

    def run(self, pid, did, desks, names):
        integer(did, 2**31)
        if (
            not isinstance(desks, list)
            or not isinstance(names, list)
            or not 1 <= len(desks) == len(names) <= 32
        ):
            raise Invalid("Use de 1 a 32 alternativas.")
        desks = [integer(d, 64) for d in desks]
        names = [label(n, 40) for n in names]
        with self.connect() as db:
            project = self.project(db, pid)
            dataset = self.dataset(db, pid, did)
            meta = json.loads(dataset["meta"])
            rows = json.loads(dataset["rows_json"])
            existing = db.execute(
                "SELECT desks,name FROM runs WHERE dataset=?", (did,)
            ).fetchall()
            if len(set(desks + [x["desks"] for x in existing])) != len(desks) + len(
                existing
            ):
                raise Invalid(
                    "Já existe cenário com esse número de balcões. Escolha outro."
                )
            if len(
                {n.casefold() for n in names + [x["name"] for x in existing]}
            ) != len(desks) + len(existing):
                raise Invalid("Use nomes diferentes para os cenários.")
            pending = []
            for d, name in zip(desks, names):
                params = (
                    meta["sha256"],
                    meta.get("mapping"),
                    meta["schema"],
                    d,
                    meta["limit"],
                    meta["rate"],
                    airport.MODEL,
                    airport.ALGORITHM,
                    VERSION,
                )
                key = digest(json.dumps(params).encode())
                cached = db.execute(
                    """SELECT snapshot FROM runs JOIN datasets ON runs.dataset=datasets.id
                                      WHERE key=? AND project=? LIMIT 1""",
                    (key, pid),
                ).fetchone()
                args = (rows, d, meta["limit"], meta["rate"])
                if cached:
                    result = json.loads(cached[0])["result"]
                elif self.pool:
                    result = self.pool.submit(calculate, *args).result(timeout=15)
                else:
                    result = calculate(*args)
                snap = {
                    "model": airport.MODEL,
                    "algorithm": airport.ALGORITHM,
                    "app": VERSION,
                    "schema": 1,
                    "os": platform.platform(),
                    "python": platform.python_version(),
                    "seed": None,
                    "assumptions": airport.ASSUMPTIONS,
                    "cached": bool(cached),
                    "at": now(),
                    "status": advance(Status.DRAFT, Status.CALCULATED, result),
                    "author": project["author"],
                    "result": result,
                }
                pending.append((did, name, d, key, json.dumps(snap)))
            db.execute("BEGIN IMMEDIATE")
            if self.dataset(db, pid)["id"] != did:
                raise Invalid("Base alterada. Recarregue o estudo.")
            db.executemany("INSERT INTO runs VALUES(NULL,?,?,?,?,?)", pending)
            event(
                db,
                pid,
                f"Base #{did} • Cálculo concluído • balcões {', '.join(map(str, desks))}",
            )

    def verify(self, pid, did, rid):
        integer(did, 2**31)
        integer(rid, 2**31)
        with self.connect() as db:
            project = self.project(db, pid)
            data = self.dataset(db, pid, did)
            row = db.execute(
                "SELECT * FROM runs WHERE id=? AND dataset=?", (rid, did)
            ).fetchone()
            if not row:
                raise Invalid("Execução ausente nesta base.")
            snap = json.loads(row["snapshot"])
            meta = json.loads(data["meta"])
            if digest(data["raw"]) != meta["sha256"]:
                raise Invalid("Arquivo alterado.")
            rows, _ = parse(meta["filename"], data["raw"], meta.get("mapping"))
            args = (rows, row["desks"], meta["limit"], meta["rate"], snap["result"])
            proof = (
                self.pool.submit(check, *args).result(timeout=15)
                if self.pool
                else check(*args)
            )
            snap["status"] = advance(snap["status"], Status.TESTED, proof)
            snap["verification"] = dict(
                **proof, at=now(), requested_by=project["author"]
            )
            changed = db.execute(
                "UPDATE runs SET snapshot=? WHERE id=? AND snapshot=?",
                (json.dumps(snap), rid, row["snapshot"]),
            )
            if not changed.rowcount:
                raise Invalid("Execução alterada. Atualize o estudo.")
            event(db, pid, f"Execução #{rid} • {Status.TESTED}")

    def state(self, pid, did=None):
        with self.connect() as db:
            db.execute("BEGIN")
            projects = [
                dict(p) for p in db.execute("SELECT * FROM projects ORDER BY id DESC")
            ]
            project = self.project(db, pid)
            history = [
                dict(r)
                for r in db.execute(
                    "SELECT at,detail FROM events WHERE project=? ORDER BY id DESC",
                    (pid,),
                )
            ]
            versions = [
                dict(id=r["id"], **json.loads(r["meta"]))
                for r in db.execute(
                    "SELECT id,meta FROM datasets WHERE project=? ORDER BY id DESC",
                    (pid,),
                )
            ]
            dataset = self.dataset(db, pid, did)
            runs, meta = [], None
            if dataset:
                meta = dict(id=dataset["id"], **json.loads(dataset["meta"]))
                for r in db.execute(
                    "SELECT * FROM runs WHERE dataset=? ORDER BY desks",
                    (dataset["id"],),
                ):
                    runs.append(
                        dict(
                            id=r["id"],
                            name=r["name"],
                            desks=r["desks"],
                            key=r["key"],
                            **json.loads(r["snapshot"]),
                        )
                    )
            return dict(
                notes=[
                    dict(n)
                    for n in db.execute(
                        "SELECT notes.* FROM notes JOIN runs ON notes.run=runs.id WHERE runs.dataset=? ORDER BY notes.id",
                        (meta["id"],),
                    )
                ]
                if meta
                else [],
                projects=projects,
                project=project,
                dataset=meta,
                versions=versions,
                history=history,
                runs=runs,
                **airport.compare(runs),
            )
