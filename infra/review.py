"""Conferência de indicadores globais por implementação independente."""

from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from math import ceil

from .intake import Invalid


class Status(StrEnum):
    DRAFT = "Rascunho"
    CALCULATED = "Calculado"
    TESTED = "Verificado por testes"
    REVIEWED = "Revisado por engenheiro"
    APPROVED = "Aprovado no processo do cliente"


def advance(current, target, evidence):
    if (
        target == Status.CALCULATED
        and current == Status.DRAFT
        and evidence.get("checks")
    ):
        return target
    if (
        target == Status.TESTED
        and current == Status.CALCULATED
        and evidence.get("matched")
    ):
        return target
    if (
        (current, target)
        in (
            (Status.TESTED, Status.REVIEWED),
            (Status.REVIEWED, Status.APPROVED),
        )
        and evidence.get("declared")
        and all(
            evidence.get(key)
            for key in ("signer", "sha256", "reference", "excerpt", "run_key")
        )
    ):
        return target
    raise Invalid("Transição indisponível ou sem evidência suficiente.")


def check(rows, desks, limit, rate, result):
    counters = [0] * desks
    waits = []
    for _, arrival, duration in rows:
        first = min(counters)
        counters.remove(first)
        delay = max(first - arrival, 0)
        waits.append(delay)
        counters.append(arrival + delay + duration)
    waits.sort()
    end = max(4 * 3600, max(counters))
    cost = (Decimal(rate * end * desks) / 3600).quantize(
        Decimal(1), rounding=ROUND_HALF_UP
    )
    p95 = waits[ceil(95 * len(waits) / 100) - 1]
    expected = {
        "mean": sum(waits) / len(waits),
        "maximum": waits[-1],
        "p95": p95,
        "end": end,
        "cost": int(cost),
        "utilization": sum(d for _, _, d in rows) / (desks * end),
        "passengers": len(waits),
        "feasible": p95 <= 60 * limit,
        "violation": max(0, p95 - 60 * limit),
    }
    return {
        "reference": "linear-scan/1",
        "matched": all(result.get(k) == v for k, v in expected.items()),
        "expected": expected,
        "tolerance": 0,
    }
