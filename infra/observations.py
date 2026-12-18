"""Fluxo de observações explicitamente sintéticas com tempo registrado em UTC."""

from datetime import UTC, datetime

from .core import event, integer, now
from .intake import Invalid, timestamp

STALE_SECONDS = 180


def lookup(db, store, pid, did, rid):
    dataset = store.dataset(db, pid, integer(did, 2**31))
    run = db.execute(
        "SELECT id,name FROM runs WHERE dataset=? AND id=?",
        (dataset["id"], integer(rid, 2**31)),
    ).fetchone()
    if run is None:
        raise Invalid("Selecione um cenário calculado na base deste projeto.")
    return run


def publish(store, pid, body):
    if body.get("synthetic") is not True:
        raise Invalid(
            "O monitor atual recebe somente leituras declaradas como sintéticas."
        )
    captured = (
        timestamp(body["captured"])
        if body.get("captured")
        else datetime.fromisoformat(now())
    )
    captured = captured.astimezone(UTC)
    if captured > datetime.now(UTC):
        raise Invalid("A observação tem horário no futuro.")
    text = captured.isoformat(timespec="seconds")
    passengers = integer(body["passengers"], 10000)
    p95 = body["p95_seconds"]
    if type(p95) is not int or not 0 <= p95 <= 86400:
        raise Invalid("Informe P95 inteiro de 0 a 86.400 segundos.")
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        run = lookup(db, store, pid, body["did"], body["rid"])
        hit = db.execute(
            "SELECT passengers,p95_seconds FROM observations WHERE run=? AND captured=?",
            (run["id"], text),
        ).fetchone()
        if hit:
            if tuple(hit) != (passengers, p95):
                raise Invalid(
                    "Já existe outra observação neste horário. O histórico permanece preservado."
                )
            return False
        db.execute(
            "INSERT INTO observations(run,captured,passengers,p95_seconds,origin) VALUES(?,?,?,?,?)",
            (run["id"], text, passengers, p95, "synthetic/1"),
        )
        event(db, pid, f"Leitura sintética • cenário #{run['id']} • {text}")
    return True


def read(store, pid, did, rid, clock=None):
    with store.connect() as db:
        run = lookup(db, store, pid, did, rid)
        data = [
            dict(row)
            for row in db.execute(
                "SELECT captured,passengers,p95_seconds,origin FROM observations WHERE run=? ORDER BY captured DESC LIMIT 30",
                (run["id"],),
            )
        ]
    clock = clock or datetime.now(UTC)
    age = (
        max(
            0,
            int((clock - datetime.fromisoformat(data[0]["captured"])).total_seconds()),
        )
        if data
        else None
    )
    return {
        "scenario": run["name"],
        "rows": data,
        "age_seconds": age,
        "status": "Sem amostra"
        if age is None
        else "Desatualizado"
        if age >= STALE_SECONDS
        else "Atual",
        "stale_seconds": STALE_SECONDS,
        "synthetic": True,
    }
