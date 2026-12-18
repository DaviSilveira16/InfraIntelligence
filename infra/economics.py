"""Avaliação econômica anual de alternativas, com fluxo explícito e risco reproduzível."""

from itertools import pairwise
from math import ceil, fsum, isfinite
from random import Random

from .intake import Invalid

FIELDS = ("capex", "opex", "benefit", "residual", "shifts")
FACTORS = ("investment", "operation", "benefit")


def number(value, minimum, maximum, name):
    if (
        type(value) not in (int, float)
        or not minimum <= value <= maximum
        or not isfinite(value)
    ):
        raise Invalid(f"{name}: informe um número entre {minimum} e {maximum}.")
    return float(value)


def integer(value, minimum, maximum, name):
    if type(value) is not int or not minimum <= value <= maximum:
        raise Invalid(f"{name}: informe um inteiro entre {minimum} e {maximum}.")
    return value


def prepare(params, optimization):
    """Confere as entradas econômicas e vincula custos calculados pelo estudo de origem."""
    allowed = {
        "optimization_study",
        "discount_pct",
        "classification",
        "baseline_desks",
        "alternatives",
        "risk",
        "sensitivity_pct",
    }
    if set(params) - allowed:
        raise Invalid("Parâmetro econômico desconhecido.")
    classification = params.get("classification")
    if classification not in ("ficticio", "estimativa", "premissa", "real"):
        raise Invalid(
            "Classifique os dados econômicos como fictício, estimativa, premissa ou real."
        )
    rate = number(params.get("discount_pct"), -90, 1000, "Taxa anual (%)")
    sensitivity = number(params.get("sensitivity_pct"), 0, 100, "Sensibilidade (%)")
    alternatives = params.get("alternatives")
    if not isinstance(alternatives, list) or not 1 <= len(alternatives) <= 12:
        raise Invalid("Informe de 1 a 12 alternativas econômicas.")
    source = {
        a["desks"]: a["result"]
        for a in optimization["result"]["optimization"]["alternatives"]
    }
    result = []
    seen = set()
    horizon = None
    for alternative in alternatives:
        if not isinstance(alternative, dict) or set(alternative) != {
            "desks",
            "periods",
        }:
            raise Invalid("Cada alternativa deve possuir desks e periods.")
        desks = integer(alternative["desks"], 1, 64, "Balcões")
        if desks in seen or desks not in source:
            raise Invalid(
                "Escolha alternativas distintas do estudo de otimização vinculado."
            )
        seen.add(desks)
        periods = alternative["periods"]
        if not isinstance(periods, list) or not 2 <= len(periods) <= 51:
            raise Invalid("Informe o ano zero e de 1 a 50 anos de operação.")
        if horizon is not None and len(periods) != horizon:
            raise Invalid("Compare investimentos sob o mesmo horizonte anual.")
        horizon = len(periods)
        normalized = []
        for period in periods:
            if not isinstance(period, dict) or set(period) != set(FIELDS):
                raise Invalid("Cada ano exige capex, opex, benefit, residual e shifts.")
            normalized.append(
                {
                    **{key: number(period[key], 0, 10**12, key) for key in FIELDS[:-1]},
                    "shifts": integer(period["shifts"], 0, 10000, "Turnos anuais"),
                }
            )
        result.append(
            {
                "desks": desks,
                "technical_feasible": source[desks]["feasible"],
                "shift_cost_cents": source[desks]["cost"],
                "periods": normalized,
            }
        )
    baseline = integer(params.get("baseline_desks"), 1, 64, "Alternativa de referência")
    if baseline not in seen:
        raise Invalid(
            "A referência econômica deve ser uma das alternativas escolhidas."
        )
    risk = params.get("risk")
    if not isinstance(risk, dict) or set(risk) != {"samples", "seed", *FACTORS}:
        raise Invalid("Informe amostras, semente e três distribuições de risco.")
    normalized_risk = {
        "samples": integer(risk["samples"], 1, 2000, "Amostras Monte Carlo"),
        "seed": integer(risk["seed"], 0, 2**32 - 1, "Semente"),
    }
    for factor in FACTORS:
        interval = risk[factor]
        if not isinstance(interval, list) or len(interval) != 3:
            raise Invalid(f"{factor}: use [mínimo, moda, máximo].")
        interval = [number(v, 0, 10, factor) for v in interval]
        if interval != sorted(interval):
            raise Invalid(f"{factor}: mínimo ≤ moda ≤ máximo.")
        normalized_risk[factor] = interval
    return {
        "optimization": {
            "id": optimization["id"],
            "sha256": optimization["sha256"],
            "dataset_sha256": optimization["params"]["dataset"]["sha256"],
            "model": optimization["result"]["model_contract"]["problem"],
        },
        "currency": "BRL",
        "periodicity": "annual/year-end",
        "discount_pct": rate,
        "classification": classification,
        "baseline_desks": baseline,
        "alternatives": result,
        "risk": normalized_risk,
        "sensitivity_pct": sensitivity,
    }


def irr(flows):
    """TIR única quando há exatamente uma mudança de sinal; busca por taxa anual."""
    signs = [value > 0 for value in flows if value != 0]
    changes = sum(a != b for a, b in pairwise(signs))
    if changes == 0:
        return None, "indeterminada" if not signs else "sem mudança de sinal"
    if changes > 1:
        return None, "unicidade não demonstrada (fluxo não convencional)"

    def discounted(rate):
        base = 1 + rate
        # Escala positiva para evitar overflow perto de -100%.
        if base < 1:
            return fsum(v * base ** (len(flows) - 1 - k) for k, v in enumerate(flows))
        return fsum(v / base**k for k, v in enumerate(flows))

    low, high = -0.999999, 100000.0
    left, right = discounted(low), discounted(high)
    if left == 0:
        return low * 100, "única na faixa pesquisada"
    if right == 0:
        return high * 100, "única na faixa pesquisada"
    if (left > 0) == (right > 0):
        return None, "fora da faixa numérica pesquisada"
    for _ in range(100):
        middle = (low + high) / 2
        value = discounted(middle)
        if value == 0:
            return middle * 100, "única na faixa pesquisada"
        if (value > 0) == (left > 0):
            low, left = middle, value
        else:
            high = middle
    return (low + high) * 50, "única na faixa pesquisada"


def payback(flows):
    """Primeira recuperação do desembolso líquido inicial, com interpolação anual."""
    if flows[0] >= 0:
        return None, "sem desembolso líquido inicial"
    total = flows[0]
    for year, flow in enumerate(flows[1:], 1):
        prior = total
        total += flow
        if total >= 0:
            recovery = year - 1 - prior / flow
            later = total
            for amount in flows[year + 1 :]:
                later += amount
                if later < 0:
                    return recovery, "recuperação inicial seguida de novo déficit"
            return recovery, "recuperado no horizonte"
    return None, "não recuperado no horizonte"


def cashflow(alternative, rate):
    periods = []
    for year, data in enumerate(alternative["periods"]):
        operation = (
            data["opex"] + alternative["shift_cost_cents"] * data["shifts"] / 100
        )
        net = data["benefit"] + data["residual"] - data["capex"] - operation
        discount = (1 + rate) ** -year
        periods.append(
            {
                **data,
                "year": year,
                "operation": operation,
                "net": net,
                "discount": discount,
                "present": net * discount,
            }
        )
    flows = [p["net"] for p in periods]
    present = [p["present"] for p in periods]
    investment = fsum(p["capex"] * p["discount"] for p in periods)
    operation = fsum(p["operation"] * p["discount"] for p in periods)
    benefit = fsum((p["benefit"] + p["residual"]) * p["discount"] for p in periods)
    residual = fsum(p["residual"] * p["discount"] for p in periods)
    tir, tir_status = irr(flows)
    simple, simple_status = payback(flows)
    discounted, discounted_status = payback(present)
    return {
        "desks": alternative["desks"],
        "technical_feasible": alternative["technical_feasible"],
        "capex": fsum(p["capex"] for p in periods),
        "opex": fsum(p["operation"] for p in periods),
        "npv": fsum(present),
        "lcc": investment + operation - residual,
        "irr_pct": tir,
        "irr_status": tir_status,
        "payback": simple,
        "payback_status": simple_status,
        "discounted_payback": discounted,
        "discounted_payback_status": discounted_status,
        "present_components": {
            "investment": investment,
            "operation": operation,
            "benefit": benefit,
        },
        "periods": periods,
    }


def risk_analysis(config, evaluations):
    risk = config["risk"]
    gen = Random(risk["seed"])
    draws = [
        {
            key: gen.triangular(risk[key][0], risk[key][2], risk[key][1])
            for key in FACTORS
        }
        for _ in range(risk["samples"])
    ]

    def npv(parts, factors):
        return (
            parts["benefit"] * factors["benefit"]
            - parts["investment"] * factors["investment"]
            - parts["operation"] * factors["operation"]
        )

    def percentile(sorted_values, fraction):
        return sorted_values[max(0, ceil(fraction * len(sorted_values)) - 1)]

    delta = config["sensitivity_pct"] / 100
    summary, sensitivity = [], []
    for result in evaluations:
        parts = result["present_components"]
        values = sorted(npv(parts, factors) for factors in draws)
        summary.append(
            {
                "Balcões": result["desks"],
                "VPL P05 (R$)": percentile(values, 0.05),
                "VPL P50 (R$)": percentile(values, 0.5),
                "VPL P95 (R$)": percentile(values, 0.95),
                "VPL médio (R$)": fsum(values) / len(values),
                "VPL negativo (%)": 100 * sum(v < 0 for v in values) / len(values),
            }
        )
        for key in FACTORS:
            for variation in (-delta, delta):
                factors = {name: 1.0 for name in FACTORS}
                factors[key] += variation
                sensitivity.append(
                    {
                        "Balcões": result["desks"],
                        "Fator": key,
                        "Variação (%)": variation * 100,
                        "VPL (R$)": npv(parts, factors),
                    }
                )
    return summary, sensitivity


def evaluate(config):
    evaluations = [
        cashflow(a, config["discount_pct"] / 100) for a in config["alternatives"]
    ]
    baseline = next(r for r in evaluations if r["desks"] == config["baseline_desks"])
    for result in evaluations:
        result["incremental_npv"] = result["npv"] - baseline["npv"]
    risk, sensitivity = risk_analysis(config, evaluations)
    projections = [
        {
            "Balcões": r["desks"],
            "Ano": p["year"],
            "Turnos": p["shifts"],
            "CAPEX (R$)": p["capex"],
            "OPEX (R$)": p["operation"],
            "Benefícios (R$)": p["benefit"],
            "Residual (R$)": p["residual"],
            "Fluxo líquido (R$)": p["net"],
            "Fluxo presente (R$)": p["present"],
        }
        for r in evaluations
        for p in r["periods"]
    ]
    return {
        "economics": {
            "version": "economics/1",
            "alternatives": evaluations,
            "risk": risk,
            "sensitivity": sensitivity,
        },
        "message": f"Avaliação em BRL, taxa anual {config['discount_pct']}%, classificação {config['classification']}. VPL incremental em relação a {baseline['desks']} balcões. Valores e riscos condicionados às premissas declaradas.",
        "rows": [
            {
                "Balcões": r["desks"],
                "Viabilidade técnica": r["technical_feasible"],
                "CAPEX (R$)": r["capex"],
                "OPEX total (R$)": r["opex"],
                "VPL (R$)": r["npv"],
                "VPL incremental (R$)": r["incremental_npv"],
                "LCC (R$)": r["lcc"],
                "TIR (%)": r["irr_pct"],
                "Situação TIR": r["irr_status"],
                "Payback (anos)": r["payback"],
                "Situação payback": r["payback_status"],
                "Payback descontado (anos)": r["discounted_payback"],
                "Situação descontada": r["discounted_payback_status"],
            }
            for r in evaluations
        ],
        "details": {
            "title": "Fluxo de caixa e projeções anuais",
            "message": "Ano 0 na data-base; fluxos posteriores no fim de cada ano. OPEX inclui turnos ao custo calculado pelo modelo e outros custos declarados. LCC = VP(CAPEX + OPEX − residual).",
            "rows": projections,
        },
        "sections": [
            {
                "title": "Risco econômico — Monte Carlo",
                "message": f"{config['risk']['samples']} amostras triangulares independentes; semente {config['risk']['seed']}. Os mesmos multiplicadores são utilizados nas alternativas; benefícios e valor residual compartilham um fator. Percentis por ordem empírica.",
                "rows": risk,
            },
            {
                "title": "Sensibilidade econômica",
                "message": "Variação de um fator por vez; demais mantidos na premissa original.",
                "rows": sensitivity,
            },
        ],
    }
