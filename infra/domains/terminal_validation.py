"""Calibração direta e avaliação em uma coorte posterior de passageiros."""

import csv
import io
import re
from collections import defaultdict
from statistics import median

from ..core import label
from ..intake import Invalid
from ..lab import metrics, number
from .terminal import simulate

FIELDS = ("id", "etapa", "amostra", "chegada_s", "caminhada_s", "servico_s", "espera_s")
GROUPS = ("calibracao", "validacao")


def observations(raw, passengers, stages):
    reader = csv.DictReader(
        io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True
    )
    if len(reader.fieldnames or []) != len(FIELDS) or set(reader.fieldnames) != set(
        FIELDS
    ):
        raise Invalid("Use o cabeçalho " + ",".join(FIELDS) + ".")
    index = {pid: (i, arrival) for i, (pid, arrival, _) in enumerate(passengers)}
    data = {group: defaultdict(dict) for group in GROUPS}
    for n, row in enumerate(reader, 1):
        if n > 30000:
            raise Invalid("Use até 30.000 observações.")
        group, stage = row["amostra"], row["etapa"]
        key = row["id"]
        if None in row or group not in data or stage not in stages or key not in index:
            raise Invalid(
                f"Observação {n} sem passageiro, etapa ou amostra correspondente."
            )
        fields = [row[name] for name in FIELDS[3:]]
        if not all(re.fullmatch(r"[0-9]{1,5}", val or "") for val in fields):
            raise Invalid(f"Informe tempos inteiros em segundos na observação {n}.")
        arrival, walk, service, wait = map(int, fields)
        i, reference = index[key]
        if arrival != reference or not (
            walk <= 3600 and 1 <= service <= 3600 and wait <= 86400
        ):
            raise Invalid(
                f"Chegada divergente ou tempos fora da faixa na observação {n}."
            )
        if stage in data[group][i]:
            raise Invalid(
                f"Observação duplicada para a mesma pessoa e etapa na linha de dados {n}."
            )
        data[group][i][stage] = (walk, service, wait)
    for group, cases in data.items():
        if len(cases) < 3 or any(set(case) != stages for case in cases.values()):
            raise Invalid(
                f"Informe pelo menos três passageiros com todas as etapas na amostra de {group}."
            )
    train, test = (data[key] for key in GROUPS)
    if max(passengers[i][1] for i in train) >= min(passengers[i][1] for i in test):
        raise Invalid(
            "Reserve para validação uma coorte com chegadas posteriores e sem passageiros em comum."
        )
    return train, test


def validate(params, raw):
    tolerance = number(params["mae_tolerance_s"], 0, 86400)
    stages = params["stages"]
    if not isinstance(stages, list) or not 1 <= len(stages) <= 6:
        raise Invalid("Informe de uma a seis etapas após o check-in.")
    names = {label(stage["name"], 40) for stage in stages}
    train, test = observations(raw, params["passengers"], names)
    nominal = {**params, "arrivals": [[t, d] for _, t, d in params["passengers"]]}
    calibrated = []
    for stage in stages:
        name = stage["name"]
        measurements = [case[name] for case in train.values()]
        walking = round(median(walk for walk, _, _ in measurements))
        service = round(median(service for _, service, _ in measurements))
        calibrated.append({**stage, "walking_s": walking, "service_s": service})
    records = []
    summaries = {}
    for variant, config in (
        ("Original", nominal),
        ("Calibrado", {**nominal, "stages": calibrated}),
    ):
        predicted = {i: {} for i in test}
        summary = simulate(config, predicted)
        summaries[variant] = {
            key: summary[key] for key in ("queue_p95", "elapsed_p95", "excess")
        }
        for stage in config["stages"]:
            name = stage["name"]
            actual = [case[name][2] for case in test.values()]
            modeled = [predicted[i][name] for i in test]
            scores = metrics(actual, modeled)
            records.append(
                {
                    "Modelo": variant,
                    "Etapa": name,
                    "Calibração (pass.)": len(train),
                    "Validação (pass.)": len(test),
                    "Caminhada adotada (s)": stage["walking_s"],
                    "Serviço adotado (s)": stage["service_s"],
                    "MAE (s)": round(scores["mae"], 3),
                    "RMSE (s)": round(scores["rmse"], 3),
                    "MAPE (%)": round(scores["mape"], 3)
                    if scores["mape"] is not None
                    else None,
                    "Zeros excluídos": scores["excluded"],
                    "Atingiu tolerância MAE": scores["mae"] <= tolerance,
                }
            )
    return {
        "rows": records,
        "stages_calibrated": calibrated,
        "queue_summary": summaries,
        "message": f"Medianas de serviço e caminhada de {len(train)} passageiros. Erros de espera calculados nos {len(test)} passageiros da coorte posterior. Tolerância de {tolerance:g} s de MAE por etapa. A fila usa a base completa. Confira a representatividade da amostra e as hipóteses com o responsável pelo estudo.",
    }
