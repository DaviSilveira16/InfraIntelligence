"""Conferência reproduzível de resultados sintéticos contra referências declaradas."""

import json
from math import isfinite

from .core import digest, integer, label
from .intake import Invalid
from .lab import number


def references(db, pid, criteria):
    if not isinstance(criteria, list) or not 1 <= len(criteria) <= 100:
        raise Invalid("Informe de 1 a 100 critérios de conferência.")
    results = []
    for criterion in criteria:
        sid = integer(criterion["study"], 2**31)
        row = integer(criterion["row"], 3000)
        field = label(criterion["field"], 120)
        entry = db.execute(
            "SELECT title,snapshot,original FROM studies WHERE project=? AND id=?",
            (pid, sid),
        ).fetchone()
        if entry is None:
            raise Invalid("Referência a um estudo ausente neste projeto.")
        snapshot = json.loads(entry["snapshot"])
        if digest(entry["original"]) != snapshot["sha256"]:
            raise Invalid("O arquivo original do estudo diverge do seu registro.")
        rows = snapshot["result"]["rows"]
        if row > len(rows) or field not in rows[row - 1]:
            raise Invalid("Linha ou indicador ausente no estudo de referência.")
        actual = rows[row - 1][field]
        results.append(
            {
                "study": sid,
                "title": entry["title"],
                "sha256": snapshot["sha256"],
                "model": snapshot["model"],
                "row": row,
                "field": field,
                "actual": actual,
                "expected": criterion["expected"],
                "tolerance": number(criterion.get("tolerance", 0), 0, 1e12),
                "reference": label(criterion["reference"], 200),
            }
        )
    return results


def assess(params):
    if params.get("synthetic") is not True:
        raise Invalid(
            "A conferência desta edição exige um caso de referência sintético."
        )
    rows = []
    for item in params["references"]:
        actual, expected, tolerance = (
            item[k] for k in ("actual", "expected", "tolerance")
        )
        if type(actual) in (int, float) and type(expected) in (int, float):
            if not isfinite(actual) or not isfinite(expected):
                raise Invalid("Use referências numéricas finitas.")
            difference = abs(actual - expected)
            passed = difference <= tolerance
        else:
            if tolerance or type(expected) not in (str, bool, type(None)):
                raise Invalid(
                    "Use tolerância zero e um valor textual, booleano ou nulo para comparar categorias."
                )
            difference = None
            passed = type(actual) == type(expected) and actual == expected
        rows.append(
            {
                "Estudo": item["title"],
                "Item": item["row"],
                "Indicador": item["field"],
                "Valor registrado": actual,
                "Referência": expected,
                "Tolerância": tolerance,
                "Diferença absoluta": difference,
                "Resultado": "Conferido" if passed else "Divergente",
                "Origem da referência": item["reference"],
            }
        )
    passed = sum(row["Resultado"] == "Conferido" for row in rows)
    return {
        "rows": rows,
        "message": f"Conferência sintética de software • {passed} de {len(rows)} critérios conferidos. "
        "Referências e tolerâncias foram informadas pelo usuário. A decisão técnica e a conformidade normativa exigem revisão própria.",
    }
