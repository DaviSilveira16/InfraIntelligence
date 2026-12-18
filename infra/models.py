"""Contratos de modelos registrados e otimizadores de engenharia."""

from dataclasses import asdict, dataclass
from typing import Literal

from .domains import airport
from .intake import Invalid


@dataclass(frozen=True)
class CheckinProblem:
    minimum: int
    maximum: int
    target_s: int
    rate_cents: int
    objective: Literal["cost", "wait", "pareto"]
    budget_cents: int | None = None

    @classmethod
    def from_params(cls, params):
        fields = {
            "minimum",
            "maximum",
            "target_s",
            "rate_cents",
            "objective",
            "budget_cents",
        }
        if set(params) - fields:
            raise Invalid("Parâmetro desconhecido no problema de check-in.")
        values = {}
        for name, lower, upper in (
            ("minimum", 1, 64),
            ("maximum", 1, 64),
            ("target_s", 0, 14400),
            ("rate_cents", 1, 10000000),
        ):
            value = params.get(name)
            if type(value) is not int or not lower <= value <= upper:
                raise Invalid(f"{name} deve ser inteiro entre {lower} e {upper}.")
            values[name] = value
        if values["minimum"] > values["maximum"]:
            raise Invalid("O mínimo de balcões deve ser menor ou igual ao máximo.")
        objective = params.get("objective")
        if objective not in ("cost", "wait", "pareto"):
            raise Invalid("Selecione custo, espera ou fronteira de Pareto.")
        budget = params.get("budget_cents")
        if budget is not None and (
            type(budget) is not int or not 0 <= budget <= 10**12
        ):
            raise Invalid("Informe o orçamento em centavos, de 0 a 10¹².")
        return cls(**values, objective=objective, budget_cents=budget)


CHECKIN = {
    "id": airport.MODEL,
    "problem": "checkin-optimization/1",
    "name": "Dimensionamento de balcões de check-in",
    "algorithm": airport.ALGORITHM,
    "method": "Enumeração inteira exaustiva com simulação FCFS determinística",
    "input_schema": "passengers/1",
    "decision_variables": [
        {"name": "k", "type": "integer", "unit": "balcões", "minimum": 1, "maximum": 64}
    ],
    "objectives": [
        {"name": "cost", "direction": "minimize", "unit": "centavos BRL"},
        {"name": "wait", "direction": "minimize", "unit": "s"},
    ],
    "assumptions": airport.ASSUMPTIONS,
    "limitations": [
        "O ótimo e a fronteira são exatos no domínio inteiro declarado, sob as hipóteses do modelo.",
        "O resultado depende da demanda e dos serviços importados; o modelo exige calibração para uso operacional.",
        "A tarifa representa apenas a operação do turno; investimentos e outros custos exigem avaliação econômica.",
    ],
}


def solve_checkin(rows, problem: CheckinProblem):
    """Avalia cada inteiro da faixa e preserva as duas restrições separadamente."""
    alternatives = []
    for k in range(problem.minimum, problem.maximum + 1):
        result = airport.simulate(rows, k, problem.target_s, problem.rate_cents)
        budget_violation = (
            max(0, result["cost"] - problem.budget_cents)
            if problem.budget_cents is not None
            else 0
        )
        alternatives.append(
            {
                "id": k,
                "desks": k,
                "result": {
                    "cost": result["cost"],
                    "p95": result["p95"],
                    "mean": result["mean"],
                    "utilization": result["utilization"],
                    "end": result["end"],
                    "wait_violation_s": result["violation"],
                    "budget_violation_cents": budget_violation,
                    "feasible": result["feasible"] and budget_violation == 0,
                },
            }
        )
    comparison = airport.compare(alternatives)
    feasible = [a for a in alternatives if a["result"]["feasible"]]
    selected = comparison["best"] if problem.objective == "cost" else None
    if feasible and problem.objective == "wait":
        selected = min(
            feasible,
            key=lambda a: (a["result"]["p95"], a["result"]["cost"], a["desks"]),
        )["id"]
    status = (
        "infeasible"
        if not feasible
        else "pareto_complete"
        if problem.objective == "pareto"
        else "optimal"
    )
    outcome = {
        "status": status,
        "evaluated": len(alternatives),
        "expected": problem.maximum - problem.minimum + 1,
        "feasible_count": len(feasible),
        "selected": selected,
        "frontier": comparison["frontier"],
        "alternatives": alternatives,
    }
    conclusion = {
        "infeasible": "Nenhuma alternativa na faixa declarada satisfaz todas as restrições.",
        "pareto_complete": "Fronteira de Pareto completa das alternativas viáveis na faixa declarada.",
        "optimal": f"Ótimo no domínio declarado: {selected} balcões.",
    }[status]
    objective = {
        "cost": "Minimizar C(k), desempate por P95 e k",
        "wait": "Minimizar P95(k), desempate por C e k",
        "pareto": "Minimizar simultaneamente C(k) e P95(k)",
    }[problem.objective]
    formulation = [
        ("Variável", f"k ∈ ℤ, {problem.minimum} ≤ k ≤ {problem.maximum} balcões"),
        ("Objetivo", objective),
        ("Restrição de espera", f"P95(k) ≤ {problem.target_s} s"),
        (
            "Restrição de custo",
            f"C(k) ≤ {problem.budget_cents} centavos BRL"
            if problem.budget_cents is not None
            else "Sem teto de custo declarado",
        ),
        (
            "Fila FCFS",
            "j = argmin(fⱼ, j); bᵢ = max(aᵢ, fⱼ); wᵢ = bᵢ − aᵢ; fⱼ = bᵢ + dᵢ",
        ),
        ("Percentil", "P95(k) = w₍⌈0,95 n⌉₎ após ordenar as esperas"),
        ("Horizonte", "T = max(14.400, maxⱼ fⱼ) s"),
        (
            "Custo",
            f"C(k) = ⌊(k × T × {problem.rate_cents} + 1800) / 3600⌋ centavos BRL",
        ),
        ("Método", CHECKIN["method"] + " · " + CHECKIN["algorithm"]),
        (
            "Critério de conclusão",
            f"{len(alternatives)}/{outcome['expected']} valores inteiros avaliados; apenas viáveis participam da fronteira",
        ),
        *(("Hipótese", line) for line in CHECKIN["assumptions"]),
        *(("Limitação", line) for line in CHECKIN["limitations"]),
    ]
    return {
        "model_contract": CHECKIN,
        "configuration": asdict(problem),
        "optimization": outcome,
        "message": conclusion + " " + CHECKIN["limitations"][0],
        "rows": [
            {
                "Balcões": a["desks"],
                "Custo (R$)": a["result"]["cost"] / 100,
                "P95 (s)": a["result"]["p95"],
                "Ocupação (%)": 100 * a["result"]["utilization"],
                "Excesso de espera (s)": a["result"]["wait_violation_s"],
                "Excesso de custo (R$)": a["result"]["budget_violation_cents"] / 100,
                "Viável": a["result"]["feasible"],
                "Pareto": a["id"] in outcome["frontier"],
                "Selecionada": a["id"] == selected,
            }
            for a in alternatives
        ],
        "details": {
            "title": "Formulação matemática e método",
            "message": conclusion,
            "rows": [
                {"Elemento": name, "Definição": value} for name, value in formulation
            ],
        },
    }


MODEL_CATALOG = {CHECKIN["problem"]: CHECKIN}
