"""Regras declarativas de dados e indicadores, avaliadas sem executar expressões."""

import json
from collections import Counter
from math import isfinite

from .core import digest, integer, label
from .intake import Invalid, parse

UNITS = {
    "s": ("tempo", 1),
    "min": ("tempo", 60),
    "h": ("tempo", 3600),
    "mm": ("comprimento", 0.001),
    "m": ("comprimento", 1),
    "km": ("comprimento", 1000),
    "m²": ("área", 1),
    "m³": ("volume", 1),
    "L/s": ("vazão", 0.001),
    "m³/s": ("vazão", 1),
    "m/s": ("velocidade", 1),
    "km/h": ("velocidade", 1 / 3.6),
    "R$": ("BRL", 1),
    "centavos BRL": ("BRL", 0.01),
    "%": ("razão", 0.01),
    "1": ("razão", 1),
}
OPERATIONS = {"required", "range", "unique", "dimension", "equals", "review"}
SEVERITIES = {"erro", "alerta", "inconsistência", "revisão humana"}


def canonical(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def finite(value):
    return type(value) in (int, float) and -1e18 <= value <= 1e18 and isfinite(value)


def prepare(store, pid, params):
    from .documents import accepted
    from .studies import read

    if set(params) - {"target", "rules", "previous_validation"}:
        raise Invalid("Parâmetro de validação desconhecido.")
    target = params.get("target")
    if not isinstance(target, dict) or set(target) != {"kind", "id"}:
        raise Invalid("Selecione uma base de passageiros ou estudo registrado.")
    identifier = integer(target["id"], 2**31)
    with store.connect() as db:
        store.project(db, pid)
        if target["kind"] == "dataset":
            data = store.dataset(db, pid, identifier)
            meta = json.loads(data["meta"])
            if digest(data["raw"]) != meta["sha256"]:
                raise Invalid("Arquivo da base divergente.")
            parsed, _ = parse(meta["filename"], data["raw"], meta.get("mapping"))
            if json.loads(json.dumps(parsed)) != json.loads(data["rows_json"]):
                raise Invalid("Dados normalizados divergentes.")
            rows = [
                dict(zip(("id", "chegada_s", "atendimento_s"), row)) for row in parsed
            ]
            units = {"chegada_s": "s", "atendimento_s": "s"}
            source = {**target, "model": meta["schema"], "sha256": meta["sha256"]}
        elif target["kind"] == "study":
            entry = db.execute(
                "SELECT * FROM studies WHERE id=? AND project=?", (identifier, pid)
            ).fetchone()
            if not entry:
                raise Invalid("Estudo ausente neste projeto.")
            snapshot = json.loads(entry["snapshot"])
            if digest(entry["original"]) != snapshot["sha256"]:
                raise Invalid("Arquivo do estudo divergente.")
            rows = snapshot["result"]["rows"]
            units = {}
            for field in {field for row in rows for field in row}:
                for unit in UNITS:
                    if field.endswith(f"({unit})"):
                        units[field] = unit
            source = {
                **target,
                "model": snapshot["model"],
                "sha256": snapshot["sha256"],
            }
        else:
            raise Invalid("Tipo de origem desconhecido.")
        source["rows_sha256"] = digest(canonical(rows).encode("utf8"))
        definitions = params.get("rules")
        if not isinstance(definitions, list) or not 1 <= len(definitions) <= 30:
            raise Invalid("Declare de 1 a 30 regras.")
        rules = []
        identifiers = set()
        for definition in definitions:
            if not isinstance(definition, dict) or set(definition) - {
                "id",
                "version",
                "field",
                "operation",
                "severity",
                "reference",
                "minimum",
                "maximum",
                "unit",
                "expected",
                "document",
            }:
                raise Invalid("Definição de regra incompatível.")
            rule = {
                **definition,
                "id": label(definition["id"], 48),
                "version": integer(definition["version"], 100000),
                "field": label(definition["field"], 160),
                "reference": label(definition["reference"], 200),
            }
            if (
                rule["id"] in identifiers
                or rule["operation"] not in OPERATIONS
                or rule["severity"] not in SEVERITIES
            ):
                raise Invalid("Use IDs distintos, operações e severidades disponíveis.")
            identifiers.add(rule["id"])
            operation = rule["operation"]
            if (
                operation in ("range", "dimension")
                and rule.get("unit") is not None
                and rule["unit"] not in UNITS
            ):
                raise Invalid("Unidade não cadastrada.")
            if operation == "dimension" and rule.get("unit") is None:
                raise Invalid("Informe a unidade esperada da regra dimensional.")
            if operation == "range" and (
                not finite(rule.get("minimum"))
                or not finite(rule.get("maximum"))
                or rule["minimum"] > rule["maximum"]
            ):
                raise Invalid("Informe uma faixa numérica finita e crescente.")
            if operation == "equals" and (
                "expected" not in rule
                or type(rule["expected"]) not in (str, int, float, bool, type(None))
                or (
                    type(rule["expected"]) in (int, float)
                    and not finite(rule["expected"])
                )
            ):
                raise Invalid("Informe o valor literal esperado.")
            if rule.get("document") is not None:
                ref = rule["document"]
                rule["document"] = accepted(
                    db, pid, integer(ref["sid"], 2**31), integer(ref["item"], 3000)
                )
            rules.append(rule)
    config = {"target": source, "rules": rules, "units": units}
    prior = None
    if params.get("previous_validation") is not None:
        earlier = read(store, pid, integer(params["previous_validation"], 2**31))
        if (
            earlier["kind"] != "rules"
            or earlier["params"]["target"]["model"] != source["model"]
            or earlier["params"]["target"]["kind"] != source["kind"]
        ):
            raise Invalid(
                "Selecione uma validação anterior do mesmo tipo de origem e modelo."
            )
        prior = earlier["result"]["validation"]
        config["previous_validation"] = {
            "id": earlier["id"],
            "sha256": earlier["sha256"],
        }
    return config, {**config, "rows": rows, "prior": prior}


def check(rule, value, unit, counts):
    operation = rule["operation"]
    missing = value is None or isinstance(value, str) and not value.strip()
    if operation == "review":
        return "review", "Exige avaliação humana."
    if operation == "required":
        return (
            ("fail", "Campo ausente ou vazio.")
            if missing
            else ("pass", "Campo preenchido.")
        )
    if operation == "equals":
        expected = rule["expected"]
        same = (finite(value) and finite(expected) and value == expected) or (
            type(value) is type(expected) and value == expected
        )
        return ("pass", "Valor esperado.") if same else ("fail", "Valor divergente.")
    if missing:
        return "fail", "Campo ausente ou vazio."
    if operation == "unique":
        return (
            ("fail", "Valor repetido.")
            if counts[canonical(value)] > 1
            else ("pass", "Valor único.")
        )
    expected_unit = rule.get("unit")
    if expected_unit:
        if not unit:
            return "review", "Unidade de origem ausente ou desconhecida."
        if UNITS[unit][0] != UNITS[expected_unit][0]:
            return "fail", f"Dimensão incompatível: {unit} e {expected_unit}."
    if operation == "dimension":
        return (
            ("pass", f"Unidade {unit} compatível com {expected_unit}.")
            if finite(value)
            else ("fail", "Valor dimensional não numérico.")
        )
    if not finite(value):
        return "fail", "Valor não numérico ou não finito."
    converted = (
        value * UNITS[unit][1] / UNITS[expected_unit][1] if expected_unit else value
    )
    return (
        ("pass", "Valor dentro da faixa.")
        if rule["minimum"] <= converted <= rule["maximum"]
        else ("fail", f"Fora da faixa: {converted:g} {expected_unit or unit or ''}.")
    )


def evaluate(params):
    rows, rules = params["rows"], params["rules"]
    earlier = {item["id"]: item for item in (params["prior"] or {}).get("rules", [])}
    findings, details, summary = [], [], []
    for rule in rules:
        field = rule["field"]
        unit = params["units"].get(field)
        counts = (
            Counter(canonical(row.get(field)) for row in rows)
            if rule["operation"] == "unique"
            else None
        )
        totals = Counter()
        examples = 0
        for index, row in enumerate(rows, 1):
            value = row.get(field)
            state, reason = check(rule, value, unit, counts)
            totals[state] += 1
            if state != "pass" and examples < 12:
                examples += 1
                details.append(
                    {
                        "Regra": rule["id"],
                        "Registro": index,
                        "Valor": canonical(value)[:240],
                        "Unidade": unit,
                        "Resultado": state,
                        "Motivo": reason,
                    }
                )
        status = (
            "fail"
            if totals["fail"]
            else "review"
            if totals["review"] or not rows
            else "pass"
        )
        # O identificador local de uma evidência pode mudar ao transferir; o hash e o trecho identificam a fonte.
        identity = {**rule}
        if proof := identity.get("document"):
            identity["document"] = {
                "sha256": proof["sha256"],
                "item": proof["item"],
                "excerpt": proof["excerpt"],
            }
        definition_hash = digest(canonical(identity).encode("utf8"))
        previous = earlier.get(rule["id"])
        correction = "Sem avaliação anterior"
        if previous:
            if previous["definition_sha256"] != definition_hash:
                correction = "Regra alterada"
            elif previous["status"] == "fail" and status == "pass":
                correction = "Divergência anterior resolvida"
            elif status == "fail":
                correction = (
                    "Divergência persiste"
                    if previous["status"] == "fail"
                    else "Nova divergência"
                )
            else:
                correction = "Reavaliada"
        findings.append(
            {
                "id": rule["id"],
                "definition_sha256": definition_hash,
                "status": status,
                "counts": dict(totals),
                "correction": correction,
            }
        )
        summary.append(
            {
                "Regra": rule["id"],
                "Versão": rule["version"],
                "Campo": field,
                "Operação": rule["operation"],
                "Severidade": rule["severity"],
                "Resultado": {
                    "pass": "Atende à regra",
                    "fail": "Divergência",
                    "review": "Revisão humana",
                }[status],
                "Registros divergentes": totals["fail"],
                "Registros em revisão": totals["review"],
                "Correção": correction,
                "Referência": rule["reference"],
            }
        )
    return {
        "validation": {"version": "rules/1", "rules": findings, "records": len(rows)},
        "message": f"{len(rules)} regras sobre {len(rows)} registros. Resultado computacional por regra com severidade e evidência. A decisão técnica permanece sujeita ao responsável profissional.",
        "rows": summary,
        "details": {
            "title": "Ocorrências por registro",
            "message": "Até 12 ocorrências por regra; a tabela principal conserva as contagens integrais.",
            "rows": details,
        },
    }
