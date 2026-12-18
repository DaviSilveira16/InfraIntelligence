"""Rede acíclica de filas com conservação dos passageiros entre etapas."""

import heapq
from math import ceil

from ..core import integer, label
from ..intake import Invalid


def simulate(params, measured_waits=None):
    stages = params["stages"]
    if not isinstance(stages, list) or not 1 <= len(stages) <= 6:
        raise Invalid("Informe de uma a seis etapas após o check-in.")
    rows = params["arrivals"]
    if not rows:
        raise Invalid("Selecione uma base com passageiros.")
    flow = [(arrival, i) for i, (arrival, _) in enumerate(rows)]
    total = [0] * len(rows)
    results = []
    names = set()
    for k, stage in enumerate(
        [{"name": "Check-in", "counters": params["desks"]}, *stages]
    ):
        name = label(stage["name"], 40)
        if name.casefold() in names:
            raise Invalid("Use nomes distintos para as etapas.")
        names.add(name.casefold())
        n = integer(stage["counters"], 128)
        duration = integer(stage["service_s"], 3600) if k else None
        walk = stage["walking_s"] if k else 0
        if type(walk) is not int or not 0 <= walk <= 3600:
            raise Invalid("Use uma caminhada de 0 a 3.600 segundos.")
        servers = [0] * n
        waits = []
        out = []
        work = 0
        for t, i in sorted(flow):
            service = duration or rows[i][1]
            start = max(t + walk, servers[0])
            delay = start - t - walk
            total[i] += delay
            waits.append(delay)
            if measured_waits is not None and k and i in measured_waits:
                measured_waits[i][name] = delay
            work += service
            finish = start + service
            heapq.heapreplace(servers, finish)
            out.append((finish, i))
        flow = out
        results.append(
            {
                "Etapa": name,
                "Postos": n,
                "Passageiros": len(flow),
                "Caminhada (s)": walk,
                "Capacidade nominal (pass./h)": round(3600 * n * len(rows) / work, 2),
                "Espera média (s)": round(sum(waits) / len(waits), 2),
                "P95 da espera (s)": p95(waits),
                "Espera máxima (s)": max(waits),
                "Última saída (s)": max(servers),
            }
        )
    elapsed = [end - rows[i][0] for end, i in flow]
    worst = max(results, key=lambda item: item["P95 da espera (s)"])
    queue = p95(total)
    conflict = max(0, queue - params["target_s"])
    message = (
        f"P95 da espera acumulada por passageiro de {queue} s. Meta de {params['target_s']} s, excesso de {conflict} s. "
        f"P95 da permanência de {p95(elapsed)} s. "
    )
    if worst["P95 da espera (s)"]:
        message += f"Maior P95 de fila em {worst['Etapa']}. "
    return {
        "rows": results,
        "queue_p95": queue,
        "elapsed_p95": p95(elapsed),
        "excess": conflict,
        "message": message
        + "Fila única por etapa, sem desistência ou bloqueio. Todos seguem a mesma sequência. A caminhada e o atendimento após check-in são constantes. Base SHA-256 "
        + params["dataset_sha256"],
    }


def p95(values):
    return sorted(values)[ceil(len(values) * 0.95) - 1]
