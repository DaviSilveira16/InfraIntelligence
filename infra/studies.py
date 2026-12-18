"""Estudos e revisões, isolados por projeto."""

import base64
import json
import multiprocessing as mp
import platform
import time
from pathlib import Path

import psutil

from .core import VERSION, digest, event, integer, label, now
from .intake import Invalid, parse, unique_keys


def analyze(kind, params, raw, ext, ids_raw):
    if kind == "assistant":
        from .assistant import answer

        return answer(params)
    if kind == "rules":
        from .rules import evaluate

        return evaluate(params)
    if kind == "economics":
        from .economics import evaluate

        return evaluate(params)
    if kind == "checkin_optimization":
        from .models import CheckinProblem, solve_checkin

        return solve_checkin(
            params["rows"], CheckinProblem.from_params(params["configuration"])
        )
    if kind == "qualification":
        from .qualification import assess

        return assess(params)
    if kind == "revision":
        from .revisions import compare

        return compare(params["previous"], params["current"])
    if kind == "pilot":
        from .pilot import summarize

        return summarize(params)
    if kind == "columns":
        from .intake import suggest_columns

        return suggest_columns(raw, ext)
    if kind == "triage":
        from .triage import rank

        return rank(params["rows"], params["limit"])
    if kind == "terminal":
        from .domains.terminal import simulate

        return simulate(params)
    if kind == "terminal_validation":
        from .domains.terminal_validation import validate

        if ext != ".csv":
            raise Invalid("Envie as observações em CSV.")
        return validate(params, raw)
    if kind == "route":
        from .domains.routes import route

        return route(params)
    if kind == "calibration":
        from .extensions import calibrate

        return calibrate(params)
    if kind == "staff":
        from .domains.staffing import optimize

        return optimize(params)
    if kind == "document":
        from .evidence import document

        return document(raw, ext)
    if kind == "geo":
        from .evidence import geo

        return geo(raw)
    if kind == "ifc":
        from .evidence import building

        return building(raw, ids_raw, params)
    if kind == "apron":
        from .domains.apron import allocate

        return allocate(params)
    if kind == "apron_flow":
        from .domains.apron_flow import simulate

        return simulate(params)
    if kind == "hydraulics":
        from .domains.hydraulics import assess

        return assess(params)
    if kind == "rail_timetable":
        from .domains.rail_timetable import compare

        return compare(params)
    if kind in ("road", "rail", "water"):
        from .domains.networks import compare

        return compare(kind, params)
    if kind == "metrics":
        from .lab import metrics

        scores = metrics(params["observed"], params["predicted"])
        return {
            "rows": [
                {
                    "MAE (s)": scores["mae"],
                    "RMSE (s)": scores["rmse"],
                    "MAPE (%)": scores["mape"],
                    "Zeros excluídos do MAPE": scores["excluded"],
                }
            ],
            "message": "Erros pareados em segundos. O MAPE omite observações iguais a zero e é sensível a valores próximos de zero.",
        }
    if kind == "external":
        from .connectors import ExternalMetric, compare_csv, difference, normalize_demo

        if ext == ".csv":
            if params.get("profile"):
                return normalize_demo(
                    params["profile"], raw, params["dataset"], params["runs"]
                )
            return compare_csv(raw, params["dataset"], params["runs"])
        if ext != ".json":
            raise Invalid("Envie um JSON normalizado ou CSV infra-metrics/1.")

        metric = ExternalMetric(**json.loads(raw, object_pairs_hook=unique_keys))
        delta = difference(metric, params["dataset"], params["run"])
        return {
            "rows": [
                {
                    "Origem": label(metric.source),
                    "Versão": label(metric.version),
                    "Balcões": metric.desks,
                    "P95 externo (s)": metric.p95_seconds,
                    "Diferença (s)": delta,
                }
            ],
            "message": "Diferença entre P95 externo e cálculo local. Confirme a equivalência das hipóteses.",
        }
    raise Invalid("Tipo de estudo desconhecido.")


def child(pipe, args):
    try:
        result = analyze(*args)
        if len(json.dumps(result, allow_nan=False)) > 6000000:
            raise Invalid("Resultado muito grande. Reduza o modelo.")
        pipe.send((True, result))
    except Invalid as exc:
        pipe.send((False, str(exc)))
    except ModuleNotFoundError:
        pipe.send(
            (
                False,
                "Dependência opcional indisponível. Execute setup.cmd para instalar os módulos completos.",
            )
        )
    except Exception as exc:  # noqa: BLE001 - fronteira dos leitores de terceiros
        pipe.send(
            (
                False,
                f"Confira os dados enviados e o formato do arquivo ({type(exc).__name__}).",
            )
        )


def isolated(*args):
    receiver, sender = mp.Pipe(False)
    process = mp.Process(target=child, args=(sender, args), daemon=True)
    start = time.monotonic()
    process.start()
    sender.close()
    try:
        proc = psutil.Process(process.pid)
        while not receiver.poll(0.05):
            if time.monotonic() - start > 45 or proc.memory_info().rss > 800 * 1024**2:
                raise Invalid("O estudo excedeu 45 s ou 800 MiB. Reduza a entrada.")
        ok, result = receiver.recv()
        if not ok:
            raise Invalid(result)
        return result
    except (EOFError, psutil.Error) as exc:
        raise Invalid("O leitor externo foi interrompido. Confira o recorte.") from exc
    finally:
        if process.is_alive():
            process.terminate()
        process.join()
        process.close()
        receiver.close()


def add(store, pid, body):
    kind = label(body["kind"])
    if kind in ("triage", "columns", "revision"):
        raise Invalid("Tipo de estudo desconhecido.")
    title = label(body["title"])
    source = label(body["source"], 180)
    author = store.state(pid)["project"]["author"]
    params = body.get("params", {})
    if not isinstance(params, dict):
        raise Invalid("Parâmetros devem ser um objeto.")
    if kind == "external" and params.get("profile") and not body.get("file"):
        from .connectors import example_csv

        state = store.state(pid, integer(body.get("did"), 2**31))
        raw_example = example_csv(params["profile"], state["dataset"], state["runs"])
        body = {
            **body,
            "filename": "intercambio-sintetico.csv",
            "file": base64.b64encode(raw_example),
        }
    filename = label(body.get("filename", "parametros.json"), 160)
    compute_params = None
    if kind == "assistant":
        from .assistant import prepare

        if body.get("file") or body.get("ids"):
            raise Invalid("Importe os documentos no projeto antes da consulta.")
        params = prepare(store, pid, params)
    if kind == "rules":
        from .rules import prepare

        if body.get("file") or body.get("ids"):
            raise Invalid("Selecione uma origem registrada no projeto.")
        params, compute_params = prepare(store, pid, params)
    if kind == "economics":
        from .economics import prepare

        if body.get("file") or body.get("ids"):
            raise Invalid(
                "Selecione um estudo de otimização e informe o fluxo de caixa."
            )
        optimization = read(
            store, pid, integer(params.get("optimization_study"), 2**31)
        )
        if optimization["kind"] != "checkin_optimization":
            raise Invalid("Selecione um estudo de otimização de recursos de check-in.")
        params = prepare(params, optimization)
        params["optimization"]["result_sha256"] = digest(
            json.dumps(
                optimization["result"]["optimization"],
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf8")
        )
    if kind == "checkin_optimization":
        from dataclasses import asdict

        from .models import CHECKIN, CheckinProblem

        if body.get("file") or body.get("ids"):
            raise Invalid("Selecione uma base de passageiros já importada.")
        validation_study = params.get("validation_study")
        configuration = asdict(
            CheckinProblem.from_params(
                {k: v for k, v in params.items() if k != "validation_study"}
            )
        )
        with store.connect() as db:
            data = store.dataset(db, pid, integer(body.get("did"), 2**31))
            meta = json.loads(data["meta"])
            if (
                digest(data["raw"]) != meta["sha256"]
                or meta["schema"] != CHECKIN["input_schema"]
            ):
                raise Invalid("Use uma base de passageiros íntegra e compatível.")
            rows, _ = parse(meta["filename"], data["raw"], meta.get("mapping"))
            if json.loads(json.dumps(rows)) != json.loads(data["rows_json"]):
                raise Invalid("Os dados normalizados divergem do arquivo original.")
            params = {
                "model": CHECKIN["problem"],
                "dataset": {
                    "id": data["id"],
                    "sha256": meta["sha256"],
                    "normalized_sha256": digest(
                        json.dumps(
                            rows, ensure_ascii=False, separators=(",", ":")
                        ).encode("utf8")
                    ),
                    "schema": meta["schema"],
                    "count": len(rows),
                    "origin": meta["origin"],
                    "synthetic": meta["synthetic"],
                    "mapping": meta.get("mapping"),
                },
                "configuration": configuration,
            }
            if validation_study is not None:
                sid = integer(validation_study, 2**31)
                validation = db.execute(
                    "SELECT snapshot FROM studies WHERE id=? AND project=? AND kind='rules'",
                    (sid, pid),
                ).fetchone()
                if not validation:
                    raise Invalid("Validação ausente neste projeto.")
                snapshot = json.loads(validation["snapshot"])
                target = snapshot["params"]["target"]
                if (
                    target["kind"] != "dataset"
                    or target["id"] != data["id"]
                    or target["sha256"] != meta["sha256"]
                ):
                    raise Invalid(
                        "Vincule uma validação da mesma revisão de passageiros."
                    )
                params["validation"] = {
                    "id": sid,
                    "sha256": snapshot["sha256"],
                    "divergences": sum(
                        r["status"] == "fail"
                        for r in snapshot["result"]["validation"]["rules"]
                    ),
                    "human_review": sum(
                        r["status"] == "review"
                        for r in snapshot["result"]["validation"]["rules"]
                    ),
                }
            compute_params = {"rows": rows, "configuration": configuration}
    if kind == "qualification":
        from .qualification import references

        if body.get("file") or params.get("synthetic") is not True:
            raise Invalid(
                "Informe as tolerâncias e os estudos de referência do caso sintético."
            )
        with store.connect() as db:
            params = {
                "synthetic": True,
                "references": references(db, pid, params["criteria"]),
            }
    if kind in ("terminal", "terminal_validation"):
        with store.connect() as db:
            data = store.dataset(db, pid, integer(body.get("did"), 2**31))
            meta = json.loads(data["meta"])
            if digest(data["raw"]) != meta["sha256"]:
                raise Invalid("Use uma base de passageiros íntegra.")
            rows = json.loads(data["rows_json"])
            params = {
                **params,
                "dataset_sha256": meta["sha256"],
                "mapping": meta.get("mapping"),
                "target_s": meta["limit"] * 60,
            }
            if kind == "terminal_validation":
                params["passengers"] = rows
                if not body.get("file"):
                    raise Invalid("Envie as observações para calibração e validação.")
            else:
                if body.get("file"):
                    raise Invalid(
                        "O modelo de terminal usa a base selecionada e os parâmetros informados."
                    )
                params["arrivals"] = [[t, d] for _, t, d in rows]
    raw = (
        base64.b64decode(body["file"], validate=True)
        if body.get("file")
        else json.dumps(params, allow_nan=False).encode()
    )
    ids_raw = base64.b64decode(body.get("ids", ""), validate=True)
    if not 1 <= len(raw) + len(ids_raw) <= 2000000:
        raise Invalid("Limite combinado de 2 MB.")
    if kind == "external":
        state = store.state(pid, integer(body["did"], 2**31))
        if Path(filename).suffix.lower() == ".csv":
            params = {
                "dataset": state["dataset"],
                "runs": state["runs"],
                "profile": params.get("profile"),
            }
        else:
            run = next((r for r in state["runs"] if r["id"] == body["rid"]), None)
            if not run:
                raise Invalid("Selecione uma execução desta base.")
            params = {"dataset": state["dataset"], "run": run}
    if kind in ("benchmark", "indicator"):
        from .extensions import benchmark, indicator

        state = store.state(pid, integer(body["did"], 2**31))
        if kind == "benchmark":
            other = store.state(integer(params["project"], 2**31))
            result = benchmark(state, other)
        else:
            result = indicator(state, params)
    else:
        result = isolated(
            kind,
            compute_params if compute_params is not None else params,
            raw,
            Path(filename).suffix.lower(),
            ids_raw,
        )
    if kind == "geo" and body.get("overlay"):
        state = store.state(pid, integer(body["did"], 2**31))
        scenarios = {run["desks"]: run for run in state["runs"]}
        for feature, row in zip(json.loads(raw)["features"], result["rows"]):
            key = (feature.get("properties") or {}).get("desks")
            if key is not None and (type(key) is not int or key not in scenarios):
                raise Invalid(
                    "Propriedade desks sem cenário correspondente na base selecionada."
                )
            run = scenarios.get(key)
            row["Balcões"] = key
            row["P95 (s)"] = run["result"]["p95"] if run else None
        result["message"] += (
            f" P95 por propriedade desks • base #{state['dataset']['id']} • {state['dataset']['sha256']}"
        )
    if kind == "ifc" and body.get("ifcMapping") is not None:
        state = store.state(pid, integer(body.get("did"), 2**31))
        params = {**params, "overlay": ifc_overlay(result, state, body["ifcMapping"])}
    snapshot = {
        "discipline": label(body.get("discipline", "Geral")),
        "source": source,
        "filename": filename,
        "sha256": digest(raw),
        "params": params,
        "author": author,
        "model": kind
        + (
            "/4"
            if kind == "ifc"
            else "/3"
            if kind in ("geo", "road", "rail", "water", "staff")
            else "/2"
            if kind in ("external", "route")
            else "/1"
        ),
        "app": VERSION,
        "python": platform.python_version(),
        "system": platform.platform(),
        "ids_hash": digest(ids_raw) if ids_raw else None,
        "ids": body.get("ids", ""),
        "result": result,
    }
    with store.connect() as db:
        if body.get("evidence") is not None:
            if kind != "terminal":
                raise Invalid(
                    "O vínculo de duração está disponível no fluxo do terminal."
                )
            from .documents import bind_terminal

            db.execute("BEGIN IMMEDIATE")
            snapshot["parameter_evidence"] = bind_terminal(
                db, pid, body["evidence"], params, author
            )
        sid = db.execute(
            "INSERT INTO studies VALUES(NULL,?,?,?,?,?,?)",
            (pid, kind, title, now(), json.dumps(snapshot, allow_nan=False), raw),
        ).lastrowid
        event(db, pid, f"Estudo #{sid} • {title}")
    return sid


def ifc_overlay(result, state, assignments):
    if not isinstance(assignments, dict) or not 1 <= len(assignments) <= 100:
        raise Invalid("Informe de 1 a 100 vínculos entre GUID e quantidade de balcões.")
    meshes = {mesh["name"]: mesh for mesh in result["meshes"]}
    runs = {run["desks"]: run for run in state["runs"]}
    references = {}
    for guid, desks in assignments.items():
        if guid not in meshes or type(desks) is not int or desks not in runs:
            raise Invalid(
                "Use um GUID com malha no recorte e uma equipe calculada na base selecionada."
            )
        run = runs[desks]
        p95 = run["result"]["p95"]
        meets = run["result"]["feasible"]
        meshes[guid]["waitStatus"] = "within" if meets else "above"
        references[guid] = {
            "scenario": run["name"],
            "key": run["key"],
            "desks": desks,
            "p95_seconds": p95,
            "meets_threshold": meets,
        }
    for row in result["rows"]:
        link = references.get(row["GUID"])
        row["Balcões"] = link["desks"] if link else None
        row["P95 (s)"] = link["p95_seconds"] if link else None
        row["Dentro da meta"] = link["meets_threshold"] if link else None
    dataset = state["dataset"]
    overlay = {
        "dataset_sha256": dataset["sha256"],
        "limit_minutes": dataset["limit"],
        "links": references,
    }
    result["message"] += (
        f" P95 de check-in associado por GUID. Meta de {dataset['limit']} min."
    )
    return overlay


def read(store, pid, sid=None):
    with store.connect() as db:
        store.project(db, pid)
        if sid is None:
            return [
                dict(row)
                for row in db.execute(
                    """SELECT id,title,kind,created,
                       coalesce(json_extract(snapshot,'$.discipline'),'Geral') AS discipline,
                       json_extract(snapshot,'$.params.dataset.id') AS dataset_id,
                       json_extract(snapshot,'$.params.configuration.minimum') AS minimum,
                       json_extract(snapshot,'$.params.configuration.maximum') AS maximum,
                       json_extract(snapshot,'$.params.configuration.target_s') AS target_s,
                       json_extract(snapshot,'$.params.configuration.rate_cents') AS rate_cents,
                       json_extract(snapshot,'$.params.configuration.budget_cents') AS budget_cents
                       ,CASE WHEN json_extract(snapshot,'$.params.target.kind')='dataset' THEN json_extract(snapshot,'$.params.target.id') END AS target_dataset_id
                       FROM studies WHERE project=? ORDER BY id DESC""",
                    (pid,),
                )
            ]
        entry = db.execute(
            "SELECT * FROM studies WHERE project=? AND id=?", (pid, integer(sid, 2**31))
        ).fetchone()
        if not entry:
            raise Invalid("Estudo ausente neste projeto.")
        findings = [
            dict(r)
            for r in db.execute(
                "SELECT * FROM findings WHERE study=? ORDER BY id DESC", (sid,)
            )
        ]
        return dict(
            id=sid,
            kind=entry["kind"],
            title=entry["title"],
            created=entry["created"],
            findings=findings,
            **json.loads(entry["snapshot"]),
        )


def review(store, pid, body):
    entry = read(store, pid, body["sid"])
    item = integer(body["item"], len(entry["result"]["rows"]))
    author = label(body["author"])
    reason = label(body["reason"], 500)
    decision = body["decision"]
    if decision not in ("Aceitar evidência", "Solicitar correção", "Descartar"):
        raise Invalid("Decisão inválida.")
    with store.connect() as db:
        db.execute(
            "INSERT INTO findings VALUES(NULL,?,?,?,?,?,?)",
            (entry["id"], item, author, decision, reason, now()),
        )
        event(db, pid, f"Estudo #{entry['id']} • item {item} • {decision} • {author}")


def note(store, pid, body):
    author = label(body["author"])
    kind = body["kind"]
    if kind not in ("Comentário", "Decisão", "Revisão solicitada"):
        raise Invalid("Tipo de anotação inválido.")
    rid = integer(body["rid"], 2**31)
    with store.connect() as db:
        if not db.execute(
            "SELECT 1 FROM runs JOIN datasets ON datasets.id=runs.dataset WHERE project=? AND runs.id=?",
            (pid, rid),
        ).fetchone():
            raise Invalid("Execução ausente no projeto.")
        db.execute(
            "INSERT INTO notes VALUES(NULL,?,?,?,?,?)",
            (rid, kind, author, label(body["text"], 1000), now()),
        )
        event(db, pid, f"{kind} de {author} • execução #{rid}")
