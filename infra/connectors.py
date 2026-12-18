"""Leitores de intercâmbio local, sem comunicação com fornecedores."""

import csv
import io
import re
from dataclasses import dataclass
from math import isfinite

from .core import label
from .domains.airport import WINDOW
from .intake import Invalid

FIELDS = {
    "schema",
    "source",
    "version",
    "dataset_sha256",
    "desks",
    "metric",
    "unit",
    "value",
    "window_s",
    "population",
}
METRICS = {
    "wait_p95_nearest_rank": "p95",
    "wait_mean": "mean",
    "wait_max": "maximum",
}


PRODUCTS = {
    "aviplan": "AviPLAN",
    "arcport": "ArcPORT Terminal Module",
    "airtop": "AirTOP",
    "anylogic": "AnyLogic",
    "arena": "Arena",
    "flexsim": "FlexSim",
    "plant-simulation": "Plant Simulation",
    "cast": "CAST",
}


@dataclass(frozen=True)
class ExternalMetric:
    source: str
    version: str
    dataset_sha256: str
    desks: int
    p95_seconds: float


def difference(metric: ExternalMetric, dataset, run):
    if (
        not metric.source
        or not metric.version
        or metric.dataset_sha256 != dataset["sha256"]
        or type(metric.desks) is not int
        or metric.desks != run["desks"]
        or type(metric.p95_seconds) not in (float, int)
        or not isfinite(metric.p95_seconds)
        or not 0 <= metric.p95_seconds <= 1e9
    ):
        raise Invalid("Resultado externo incompatível com o cenário.")
    return metric.p95_seconds - run["result"]["p95"]


def compare_csv(raw, dataset, runs):
    reader = csv.DictReader(
        io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True
    )
    columns = reader.fieldnames or []
    if len(columns) != len(FIELDS) or set(columns) != FIELDS:
        raise Invalid("Confira o cabeçalho do contrato infra-metrics/1.")
    local = {r["desks"]: r for r in runs}
    seen = set()
    rows = []
    for n, row in enumerate(reader, 1):
        if n > 192:
            raise Invalid("Use até 192 métricas por arquivo.")
        if None in row or any(not value for value in row.values()):
            raise Invalid(f"Preencha todos os campos da métrica {n}.")
        if (
            row["schema"] != "infra-metrics/1"
            or row["dataset_sha256"] != dataset["sha256"]
            or row["population"] != "arrivals"
            or row["window_s"] != str(WINDOW)
        ):
            raise Invalid(f"Base, população ou janela incompatível na métrica {n}.")
        if not re.fullmatch(r"[1-9][0-9]?", row["desks"]):
            raise Invalid(f"Informe a quantidade inteira de balcões na métrica {n}.")
        desks = int(row["desks"])
        metric = row["metric"]
        key = (desks, metric)
        if metric not in METRICS or desks not in local or key in seen:
            raise Invalid(f"Métrica {n} desconhecida, duplicada ou sem cenário local.")
        seen.add(key)
        unit = row["unit"]
        if unit not in ("s", "min"):
            raise Invalid(f"Informe s ou min na métrica {n}.")
        value = float(row["value"]) * (60 if unit == "min" else 1)
        if not isfinite(value) or not 0 <= value <= 1e9:
            raise Invalid(f"Informe uma duração finita e não negativa na métrica {n}.")
        result = local[desks]["result"][METRICS[metric]]
        rows.append(
            {
                "Origem": label(row["source"]),
                "Versão": label(row["version"]),
                "Balcões": desks,
                "Métrica": metric,
                "Valor informado": float(row["value"]),
                "Unidade de origem": unit,
                "Externo (s)": value,
                "Local (s)": result,
                "Diferença (s)": round(value - result, 6),
            }
        )
    if not rows:
        raise Invalid("Inclua pelo menos uma métrica externa.")
    return {
        "rows": rows,
        "schema": "infra-metrics/1",
        "message": f"{len(rows)} métrica(s) comparada(s). Mesma base declarada, janela de quatro horas desde 06h e população por chegada. Confirme hipóteses, parâmetros e definição da espera com o responsável pela exportação.",
    }


def label_demo(profile):
    if profile not in PRODUCTS:
        raise Invalid("Selecione um perfil do catálogo.")
    return f"{PRODUCTS[profile]} · ensaio sintético local"


def example_csv(profile, dataset, runs):
    origin = label_demo(profile)
    if not runs:
        raise Invalid("Calcule ao menos um cenário na base selecionada.")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=sorted(FIELDS))
    writer.writeheader()
    for run in runs[:3]:
        writer.writerow(
            {
                "schema": "infra-metrics/1",
                "source": origin,
                "version": "synthetic/1",
                "dataset_sha256": dataset["sha256"],
                "desks": run["desks"],
                "metric": "wait_p95_nearest_rank",
                "unit": "s",
                "value": run["result"]["p95"] + 13,
                "window_s": WINDOW,
                "population": "arrivals",
            }
        )
    return output.getvalue().encode("utf8")


def normalize_demo(profile, raw, dataset, runs):
    answer = compare_csv(raw, dataset, runs)
    origin = label_demo(profile)
    if any(
        r["Origem"] != origin or r["Versão"] != "synthetic/1" for r in answer["rows"]
    ):
        raise Invalid(
            "O perfil exige CSV identificado como sintético para o produto selecionado."
        )
    answer["connector_profile"] = profile
    answer["message"] = (
        f"Ensaio sintético de intercâmbio para {PRODUCTS[profile]}. A comparação usa o contrato comum e a base indicada. A compatibilidade com exportações nativas depende do fornecedor."
    )
    return answer
