"""Fila FCFS determinística. Tempos inteiros em segundos."""

import heapq

MODEL = "checkin-fcfs/1"
ALGORITHM = "min-heap/1"
WINDOW = 14400
STEP = 900
ASSUMPTIONS = [
    "Uma fila vazia às 06h, ordem de chegada e desempate pela ordem do arquivo.",
    "Balcões idênticos em serviço contínuo até pelo menos 10h e até esvaziar a fila.",
    "Demanda fixa, sem abandono, prioridade ou pausas. Atendimento individual conhecido.",
    "Tarifa ilustrativa por balcão-hora, inclusive após 10h. Sem custos fixos.",
    "Limite hipotético aplicado ao P95 global da espera antes do atendimento.",
]


def percentile(values):
    return sorted(values)[(95 * len(values) - 1) // 100]


def simulate(rows, desks, limit_s, rate_cents):
    free = [(0, i) for i in range(desks)]
    buckets = [[] for _ in range(WINDOW // STEP)]
    waits = []
    busy = 0
    for _, arrival, duration in rows:
        available, index = free[0]
        start = max(arrival, available)
        heapq.heapreplace(free, (start + duration, index))
        wait = start - arrival
        waits.append(wait)
        busy += duration
        buckets[arrival // STEP].append(wait)
    end = max(WINDOW, max(free)[0])
    p95 = percentile(waits)
    if min(waits) < 0 or busy > end * desks or len(waits) != sum(map(len, buckets)):
        raise ArithmeticError("Inconsistência na simulação.")
    return {
        "passengers": len(rows),
        "p95": p95,
        "mean": sum(waits) / len(waits),
        "maximum": max(waits),
        "end": end,
        "utilization": busy / (desks * end),
        "feasible": p95 <= limit_s,
        "violation": max(0, p95 - limit_s),
        "cost": (desks * end * rate_cents + 1800) // 3600,
        "series": [
            {
                "n": len(b),
                "mean": sum(b) / len(b) if b else None,
                "p95": percentile(b) if b else None,
                "maximum": max(b, default=None),
            }
            for b in buckets
        ],
        "checks": {"count": len(waits), "service_s": busy, "min_wait_s": min(waits)},
    }


def compare(runs):
    valid = [r for r in runs if r["result"]["feasible"]]
    best = min(
        valid,
        key=lambda r: (r["result"]["cost"], r["result"]["p95"], r["desks"]),
        default=None,
    )

    def dominates(a, b):
        x, y = a["result"], b["result"]
        return (
            x["cost"] <= y["cost"]
            and x["p95"] <= y["p95"]
            and (x["cost"] < y["cost"] or x["p95"] < y["p95"])
        )

    return {
        "best": best["id"] if best else None,
        "frontier": [r["id"] for r in valid if not any(dominates(s, r) for s in valid)],
    }
