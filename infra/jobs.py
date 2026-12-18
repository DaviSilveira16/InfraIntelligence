"""Fila local. O processo de cálculo nunca escreve no banco."""

import json
import multiprocessing as mp
import platform
import threading
import time

import psutil

from . import VERSION
from .core import digest, event, integer, now
from .domains.airport import ALGORITHM, MODEL
from .intake import Invalid
from .lab import evaluate, number, plan, samples, summarize


def compatible(config):
    return (
        config["model"] == MODEL
        and config["algorithm"] == ALGORITHM
        and config.get("experiment")
        in ("resampling/1", "resampling/2", "resampling/3", "resampling/4")
    )


def configuration(store, db, pid, did, body):
    cfg, count = plan(body)
    data = store.dataset(db, pid, integer(did, 2**31))
    meta = json.loads(data["meta"])
    cfg.update(
        app=VERSION,
        model=MODEL,
        algorithm=ALGORITHM,
        experiment="resampling/4",
        python=platform.python_version(),
        system=platform.platform(),
        author=store.project(db, pid)["author"],
        sha256=meta["sha256"],
        limit=meta["limit"],
        rate=meta["rate"],
    )
    if body.get("optimization_study") is not None:
        sid = integer(body["optimization_study"], 2**31)
        entry = db.execute(
            "SELECT * FROM studies WHERE project=? AND id=? AND kind='checkin_optimization'",
            (pid, sid),
        ).fetchone()
        if not entry:
            raise Invalid("Estudo de otimização ausente neste projeto.")
        snap = json.loads(entry["snapshot"])
        source, problem = snap["params"]["dataset"], snap["params"]["configuration"]
        if source["id"] != did or source["sha256"] != meta["sha256"]:
            raise Invalid(
                "Selecione a mesma revisão de passageiros do estudo de otimização."
            )
        if not problem["minimum"] <= cfg["low"] <= cfg["high"] <= problem["maximum"]:
            raise Invalid(
                "A faixa de experimentos deve estar dentro da faixa otimizada."
            )
        cfg.update(
            optimization={
                "id": sid,
                "sha256": snap["sha256"],
                "result_sha256": digest(
                    json.dumps(
                        snap["result"]["optimization"],
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode("utf8")
                ),
            },
            target_s=problem["target_s"],
            rate=problem["rate_cents"],
            budget_cents=problem["budget_cents"],
            normalized_sha256=source["normalized_sha256"],
        )
    return cfg, count


def preview(store, pid, did, body):
    from .lab import design_report

    with store.connect() as db:
        configuration(store, db, pid, did, body)
    return design_report(body)


def create(store, pid, did, body, adaptive_parent=None):
    with store.connect() as db:
        cfg, count = configuration(store, db, pid, did, body)
        if adaptive_parent is not None:
            cfg["adaptive_parent"] = adaptive_parent
        job = db.execute(
            "INSERT INTO jobs(dataset,config,status,total,created) VALUES(?,?,'Na fila',?,?)",
            (did, json.dumps(cfg), count, now()),
        ).lastrowid
        event(db, pid, f"Lote #{job} criado com {count} avaliações")
    return job


def refine(store, pid, jid):
    """Segunda etapa amostral na vizinhança da equipe com menor risco empírico."""
    previous = read(store, pid, jid)
    config = previous["config"]
    if (
        previous["status"] != "Concluído"
        or config["method"] == "grade"
        or not (config["spread"] or config.get("financial"))
    ):
        raise Invalid("Conclua um lote com fatores variáveis para refinar a busca.")
    center = min(
        previous["summary"],
        key=lambda team: (team["risk"], team["present"], team["desks"]),
    )["desks"]
    body = {
        **config,
        "low": max(config["low"], center - 1),
        "high": min(config["high"], center + 1),
        "method": "lhs",
        "replicas": min(
            256, max(8, config.get("base_replicas", config["replicas"]) * 2)
        ),
        "seed": config["seed"] % (2**31) + 1,
        "optimization_study": config.get("optimization", {}).get("id"),
    }
    return create(
        store,
        pid,
        previous["dataset"],
        body,
        adaptive_parent={
            "id": jid,
            "center": center,
            "criterion": "Menor risco empírico, custo presente e balcões; vizinhança de um balcão com nova amostra LHS",
        },
    )


def change(store, pid, jid, action):
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        job = owned(db, pid, jid)
        if action == "cancel" and job["status"] in ("Na fila", "Executando"):
            status = "Cancelado"
        elif action == "resume" and job["status"] in (
            "Cancelado",
            "Interrompido",
            "Falhou",
        ):
            if not compatible(json.loads(job["config"])):
                raise Invalid("Versão diferente. Crie outro lote.")
            status = "Na fila"
        else:
            raise Invalid("Essa ação não está disponível para o lote.")
        db.execute(
            "UPDATE jobs SET generation=generation+1,status=?,error=NULL WHERE id=?",
            (status, jid),
        )
        event(db, pid, f"Lote #{jid} • {status}")


def owned(db, pid, jid):
    row = db.execute(
        "SELECT jobs.* FROM jobs JOIN datasets ON datasets.id=jobs.dataset WHERE jobs.id=? AND project=?",
        (integer(jid, 2**31), pid),
    ).fetchone()
    if not row:
        raise Invalid("Lote ausente no projeto.")
    return row


def read(store, pid, jid=None):
    with store.connect() as db:
        db.execute("BEGIN")
        store.project(db, pid)
        if jid is None:
            return [
                dict(row)
                for row in db.execute(
                    """SELECT jobs.id,dataset,status,done,total,created,error
                FROM jobs JOIN datasets ON jobs.dataset=datasets.id WHERE project=? ORDER BY jobs.id DESC""",
                    (pid,),
                )
            ]
        job = dict(owned(db, pid, jid))
        job["config"] = json.loads(job["config"])
        job["trials"] = [
            json.loads(r[0])
            for r in db.execute(
                "SELECT payload FROM trials WHERE job=? ORDER BY seq", (jid,)
            )
        ]
        job["summary"] = summarize(job["trials"], job["config"])
        robust = [r for r in job["summary"] if r["all_feasible"]]
        job["robust"] = (
            min(robust, key=lambda r: r["present"])["desks"]
            if robust and job["status"] == "Concluído"
            else None
        )
        return job


def compute(pipe, rows, meta, cfg, start, total):
    design = samples(cfg)
    for i in range(start, total):
        pipe.send(evaluate(rows, meta, cfg, i, design))
        if not pipe.recv():
            break


def verify_trial(payload, config, index):
    group, replica = divmod(index, config["replicas"])
    if (
        payload["desks"] != config["low"] + group
        or payload["replica"] != replica + 1
        or type(payload["p95"]) is not int
        or payload["p95"] < 0
        or type(payload["feasible"]) is not bool
        or payload["feasible"]
        != (
            payload["p95"] <= config.get("target_s", config["limit"] * 60)
            and (
                config.get("budget_cents") is None
                or payload["cost"] <= config["budget_cents"]
            )
        )
    ):
        raise Invalid("Indicadores inconsistentes na avaliação.")
    integer(payload["passengers"], 15000)
    number(payload["present"], 0, 1e20)
    number(payload["net"], -1e20, 1e20)


def time_available(config, elapsed, rss):
    remaining = config["seconds"] - elapsed
    if remaining <= 0:
        raise TimeoutError("Tempo de execução esgotado.")
    if rss > config["memory"] * 1024**2:
        raise MemoryError("Limite de memória atingido.")
    return remaining


class Worker:
    def __init__(self, store):
        self.store = store
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.loop, daemon=True)

    def start(self):
        with self.store.connect() as db:
            db.execute(
                "UPDATE jobs SET status='Interrompido',generation=generation+1 WHERE status='Executando'"
            )
        self.thread.start()

    def close(self):
        self.stop.set()
        self.thread.join(5)

    def loop(self):
        while not self.stop.is_set():
            with self.store.connect() as db:
                db.execute("BEGIN IMMEDIATE")
                job = db.execute(
                    "SELECT * FROM jobs WHERE status='Na fila' ORDER BY id LIMIT 1"
                ).fetchone()
                if job:
                    db.execute(
                        "UPDATE jobs SET status='Executando' WHERE id=?", (job["id"],)
                    )
                    data = db.execute(
                        "SELECT * FROM datasets WHERE id=?", (job["dataset"],)
                    ).fetchone()
            if not job:
                self.stop.wait(0.2)
                continue
            status, error = "Concluído", None
            try:
                if not self.execute(job, data):
                    status = "Interrompido"
            except Exception as exc:  # noqa: BLE001 - falhas de um lote não encerram a fila
                status, error = "Falhou", str(exc)[:300] or type(exc).__name__
            with self.store.connect() as db:
                if error:
                    progress = db.execute(
                        "SELECT done,total FROM jobs WHERE id=?", (job["id"],)
                    ).fetchone()
                    error = f"Avaliação {progress['done'] + 1} de {progress['total']} · {error}"
                updated = db.execute(
                    "UPDATE jobs SET status=?,error=? WHERE id=? AND generation=? AND status='Executando'",
                    (status, error, job["id"], job["generation"]),
                )
                if updated.rowcount:
                    event(
                        db,
                        data["project"],
                        f"Lote #{job['id']} • {status} • {error or ''}",
                    )

    def execute(self, job, data):
        cfg = json.loads(job["config"])
        if not compatible(cfg):
            raise Invalid("A versão mudou. Crie outro lote.")
        rows = json.loads(data["rows_json"])
        if cfg.get("normalized_sha256") and (
            digest(data["raw"]) != cfg["sha256"]
            or digest(
                json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode(
                    "utf8"
                )
            )
            != cfg["normalized_sha256"]
        ):
            raise Invalid("A base vinculada diverge da revisão otimizada.")
        parent, child = mp.Pipe()
        process = mp.Process(
            target=compute,
            args=(
                child,
                rows,
                json.loads(data["meta"]),
                cfg,
                job["done"],
                job["total"],
            ),
            daemon=True,
        )
        start = time.monotonic()
        process.start()
        child.close()
        try:
            stats = psutil.Process(process.pid)

            def remaining():
                return time_available(
                    cfg, time.monotonic() - start, stats.memory_info().rss
                )

            for i in range(job["done"], job["total"]):
                while True:
                    if self.stop.is_set():
                        return False
                    if parent.poll(min(0.05, remaining())):
                        break
                payload = parent.recv()
                remaining()
                verify_trial(payload, cfg, i)
                with self.store.connect() as db:
                    result = db.execute(
                        """UPDATE jobs SET done=done+1,status=CASE WHEN done+1=total THEN 'Concluído' ELSE status END
                      WHERE id=? AND generation=? AND done=? AND status='Executando'""",
                        (job["id"], job["generation"], i),
                    )
                    if not result.rowcount:
                        return False
                    db.execute(
                        "INSERT INTO trials VALUES(?,?,?)",
                        (job["id"], i, json.dumps(payload)),
                    )
                    if i + 1 == job["total"]:
                        event(db, data["project"], f"Lote #{job['id']} • Concluído")
                        return True
                used = stats.cpu_times()
                delay = (used.user + used.system) * 100 / cfg["cpu"] - (
                    time.monotonic() - start
                )
                while delay > 0:
                    pause = min(0.1, delay, remaining())
                    if self.stop.wait(pause):
                        return False
                    with self.store.connect() as db:
                        if not db.execute(
                            "SELECT 1 FROM jobs WHERE id=? AND generation=?",
                            (job["id"], job["generation"]),
                        ).fetchone():
                            return False
                    delay -= pause
                parent.send(True)
        finally:
            if process.is_alive():
                process.terminate()
            process.join()
            parent.close()
            process.close()
