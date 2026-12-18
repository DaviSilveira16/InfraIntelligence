"""Consulta local por projeto e registros declaratórios de decisões externas."""

import json
import re
from decimal import Decimal

from .core import digest, event, integer, label, now
from .intake import Invalid
from .review import Status, advance


def matrix(
    store,
    pid,
    query="",
    discipline="",
    mode="all",
    page=1,
    limit=50,
    triage=False,
    any_terms=False,
):
    terms = re.findall(r"\w+", query[:240])[:15]
    conditions = ["s.project=?", "s.kind='document'"]
    params = [integer(pid, 2**31)]
    if query.strip() and not terms:
        raise Invalid("Informe uma palavra para a busca.")
    if terms:
        conditions.append("evidence_index MATCH ?")
        params.append(
            (" OR " if any_terms else " AND ").join('"' + term + '"*' for term in terms)
        )
    if discipline:
        conditions.append("coalesce(json_extract(s.snapshot,'$.discipline'),'Geral')=?")
        params.append(label(discipline))
    if mode == "pending":
        conditions.extend(
            [
                "candidate='Requisito candidato'",
                "(f.id IS NULL OR f.decision='Solicitar correção')",
            ]
        )
    elif mode == "accepted":
        conditions.append("f.decision='Aceitar evidência'")
    elif mode == "requirements":
        conditions.append("candidate='Requisito candidato'")
    elif mode != "all":
        raise Invalid("Filtro desconhecido.")
    order = "rank,s.id DESC,e.item" if terms else "s.id DESC,e.item"
    with store.connect() as db:
        store.project(db, pid)
        sql = (
            """SELECT s.id AS sid,s.title,json_extract(s.snapshot,'$.filename') AS filename,
            json_extract(s.snapshot,'$.sha256') AS sha256,
            coalesce(json_extract(s.snapshot,'$.discipline'),'Geral') AS discipline,
            e.item,e.page,e.line,e.excerpt,e.tokens,e.candidate,
            coalesce(f.decision,'Pendente') AS decision,f.reason,f.author
            FROM evidence_index e JOIN studies s ON s.id=e.study
            LEFT JOIN findings f ON f.id=(SELECT max(id) FROM findings WHERE study=s.id AND item=e.item)
            WHERE """
            + " AND ".join(conditions)
            + " ORDER BY "
            + order
            + " LIMIT ? OFFSET ?"
        )
        rows = []
        characters = 0
        for row in db.execute(
            sql, (*params, limit + 1, limit * (integer(page, 100000) - 1))
        ):
            characters += len(row["excerpt"])
            if triage and characters > 300000:
                raise Invalid("A disciplina supera o limite de 300 mil caracteres.")
            rows.append(dict(row))
        return {"rows": rows[:limit], "more": len(rows) > limit}


def triage(store, pid, body):
    from .studies import isolated

    if body.get("enabled") is not True:
        raise Invalid("Ative a triagem para esta consulta.")
    limit = integer(body["limit"], 1000)
    batch = matrix(
        store, pid, discipline=body.get("discipline", ""), limit=limit, triage=True
    )
    if batch["more"]:
        raise Invalid(
            "A quantidade de trechos supera a cota. Escolha outra disciplina ou ajuste o limite."
        )
    return isolated("triage", {"rows": batch["rows"], "limit": limit}, None, None, None)


def original(store, pid, sid):
    with store.connect() as db:
        row = db.execute(
            """SELECT original,json_extract(snapshot,'$.filename') AS filename,
                         json_extract(snapshot,'$.sha256') AS sha FROM studies
                         WHERE project=? AND id=? AND kind='document'""",
            (pid, sid),
        ).fetchone()
        if not row or digest(row["original"]) != row["sha"]:
            raise Invalid("Documento ausente ou divergente do registro.")
        suffix = "pdf" if row["filename"].lower().endswith(".pdf") else "txt"
        return row["original"], suffix


def accepted(db, pid, sid, item):
    """Leia a decisão vigente e confira o documento original na mesma transação."""
    proof = db.execute(
        """SELECT s.original,s.snapshot,f.id,f.author,f.decision FROM studies s JOIN findings f ON f.study=s.id
        WHERE s.project=? AND s.id=? AND s.kind='document' AND f.item=? ORDER BY f.id DESC LIMIT 1""",
        (pid, sid, item),
    ).fetchone()
    if not proof or proof["decision"] != "Aceitar evidência":
        raise Invalid("Vincule uma evidência documental aceita deste projeto.")
    doc = json.loads(proof["snapshot"])
    source = digest(proof["original"])
    if source != doc["sha256"]:
        raise Invalid("O documento original diverge do hash registrado.")
    return {
        "sid": sid,
        "item": item,
        "finding_id": proof["id"],
        "sha256": source,
        "filename": doc["filename"],
        "source": doc["source"],
        "excerpt": doc["result"]["rows"][item - 1],
        "checked_by": proof["author"],
    }


def bind_terminal(db, pid, body, params, author):
    stage = integer(body["stage"], len(params["stages"]))
    parameter = body["parameter"]
    if parameter not in ("walking_s", "service_s") or body.get("confirmed") is not True:
        raise Invalid("Confirme a aplicação da evidência ao parâmetro indicado.")
    proof = accepted(db, pid, integer(body["sid"], 2**31), integer(body["item"], 3000))
    stage_params = params["stages"][stage - 1]
    seconds = stage_params[parameter]
    terms = re.findall(
        r"(?<![\w.,+\-−])([0-9]+(?:[.,][0-9]+)?)\s*(min|s)(?!\w)",
        proof["excerpt"]["Trecho"],
    )
    values = {
        Decimal(value.replace(",", ".")) * (60 if unit == "min" else 1)
        for value, unit in terms
        if len(value) <= 12 and not re.fullmatch(r"[0-9]{1,3}\.[0-9]{3}", value)
    }
    if seconds not in values:
        raise Invalid(
            "O valor em segundos deve corresponder a uma duração explícita e inequívoca no trecho aceito."
        )
    return {
        **proof,
        "stage": stage,
        "stage_name": stage_params["name"],
        "parameter": parameter,
        "seconds": seconds,
        "confirmed_by": author,
        "confirmed_at": now(),
    }


def record(store, pid, body):
    did = integer(body["did"], 2**31)
    rid = integer(body["rid"], 2**31)
    sid = integer(body["sid"], 2**31)
    item = integer(body["item"], 3000)
    target = Status(body["target"])
    signer = label(body["signer"])
    reference = label(body["reference"], 200)
    if (
        target not in (Status.REVIEWED, Status.APPROVED)
        or body.get("confirmed") is not True
    ):
        raise Invalid("Confirme a existência da decisão externa e indique a etapa.")
    with store.connect() as db:
        db.execute("BEGIN IMMEDIATE")
        store.dataset(db, pid, did)
        run = db.execute(
            "SELECT * FROM runs WHERE id=? AND dataset=?", (rid, did)
        ).fetchone()
        if not run:
            raise Invalid("Selecione uma execução desta base.")
        proof = accepted(db, pid, sid, item)
        snap = json.loads(run["snapshot"])
        source = proof["sha256"]
        if not snap.get("verification", {}).get("matched"):
            raise Invalid("Confira a verificação por testes.")
        records = snap.setdefault("records", [])

        def normalized(name):
            return " ".join(name.split()).casefold()

        if normalized(signer) in {
            normalized(x) for x in [snap["author"], *(r["signer"] for r in records)]
        }:
            raise Invalid("Identifique um responsável distinto dos anteriores.")
        if any(r["sha256"] == source and r["item"] == item for r in records):
            raise Invalid("Use uma evidência própria para a decisão do cliente.")
        evidence = {
            "signer": signer,
            "reference": reference,
            "at": now(),
            "target": target.value,
            "sha256": source,
            "item": item,
            "filename": proof["filename"],
            "source": proof["source"],
            "excerpt": proof["excerpt"],
            "checked_by": proof["checked_by"],
            "run_key": run["key"],
            "declared": True,
        }
        snap["status"] = advance(snap["status"], target, evidence)
        records.append(evidence)
        db.execute("UPDATE runs SET snapshot=? WHERE id=?", (json.dumps(snap), rid))
        event(
            db,
            pid,
            f"Execução #{rid} • decisão externa declarada • {target} • {signer}",
        )
