"""Planejamento agregado de equipe com saldo de passageiros a cada período."""

from itertools import product
from math import exp, prod
from random import Random
from time import perf_counter

from ..core import integer
from ..intake import Invalid
from ..lab import number


def queue_stats(arrivals, schedule, speed, limit):
    backlog = peak = area = 0
    for demand, team in zip(arrivals, schedule):
        backlog = max(0, backlog + demand - team * speed)
        peak = max(peak, backlog)
        area += backlog
    return area, peak, max(0, peak - limit) + backlog


def validate_arrivals(arrivals):
    if not isinstance(arrivals, list) or not all(
        type(v) is int and 0 <= v <= 100000 for v in arrivals
    ):
        raise Invalid("Use uma lista de chegadas inteiras de 0 a 100.000 por período.")
    return arrivals


def robust(p, arrivals, rates, maximum, speed, limit, weight):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    extra = p.get("scenarios")
    if not isinstance(extra, list) or not 1 <= len(extra) <= 6:
        raise Invalid("Informe de um a seis vetores adicionais em scenarios.")
    demand = [arrivals, *(validate_arrivals(option) for option in extra)]
    n = len(arrivals)
    if any(len(option) != n for option in demand):
        raise Invalid("Todos os cenários devem ter o mesmo número de períodos.")
    if len({tuple(option) for option in demand}) != len(demand):
        raise Invalid("Use perfis de demanda distintos.")
    impossible = [
        i
        for i, option in enumerate(demand)
        if queue_stats(option, [maximum] * n, speed, limit)[2]
    ]
    names = ["Nominal", *(f"Alternativo {i}" for i in range(1, len(demand)))]
    if impossible:
        failed = ", ".join(names[i] for i in impossible)
        return {
            "rows": [],
            "message": f"Sem escala viável. Mesmo com a equipe máxima, o limite de fila ou a condição de esvaziamento falha em {failed}.",
        }

    # k[período], q[cenário, período] e epígrafe da fila acumulada máxima.
    variables = n * (1 + len(demand)) + 1
    a = np.zeros(((n + 1) * len(demand), variables))
    lower = []
    upper = [maximum] * n
    for i, option in enumerate(demand):
        j = (n + 1) * i
        offset = n * (i + 1)
        for t in range(n):
            a[j + t, t] = speed
            a[j + t, offset + t] = 1
            if t:
                a[j + t, offset + t - 1] = -1
        a[j + n, offset : offset + n] = -1
        a[j + n, -1] = 1
        lower.extend([*option, 0])
        upper.extend([limit] * (n - 1) + [0])
    result = milp(
        [*rates, *([0] * (n * len(demand))), weight],
        integrality=[1] * n + [0] * (variables - n),
        bounds=Bounds(0, [*upper, n * limit]),
        constraints=LinearConstraint(a, lower, np.inf),
        options={"time_limit": 5, "mip_rel_gap": 0},
    )
    if not result.success:
        raise Invalid("O solver não comprovou o mínimo robusto dentro do limite.")
    schedule = [round(v) for v in result.x[:n]]
    cost = sum(r * k for r, k in zip(rates, schedule))
    stats = [queue_stats(case, schedule, speed, limit) for case in demand]
    objective = cost + weight * max(area for area, _, _ in stats)
    if any(v for _, _, v in stats) or abs(objective - result.fun) > max(
        1e-6, abs(objective) * 1e-8
    ):
        raise Invalid(
            "A escala retornada divergiu da conferência independente dos saldos."
        )
    return {
        "rows": [
            {
                "Cenário": name,
                "Equipe por período": " / ".join(map(str, schedule)),
                "Custo (R$)": round(cost, 2),
                "Fila acumulada (pax·período)": area,
                "Pico (pax)": peak,
            }
            for name, (area, peak, _) in zip(names, stats)
        ],
        "schedule": schedule,
        "objective": round(objective, 2),
        "message": f"Escala comum que minimiza custo mais penalidade da pior fila acumulada entre {len(demand)} cenários. Objetivo de R$ {objective:.2f}. A garantia se limita aos perfis informados.",
    }


def optimize(p):
    if p["method"] == "benchmark":
        return compare_methods(p)
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    arrivals = validate_arrivals(p["arrivals"])
    n = len(arrivals)
    if not 2 <= n <= 24:
        raise Invalid("Use de 2 a 24 períodos.")
    rates = [number(v, 0.01, 100000) for v in p["rates"]]
    if len(rates) != n:
        raise Invalid("Informe um custo por período.")
    maximum = integer(p["maximum"], 40)
    speed = integer(p["capacity"], 5000)
    limit = integer(p["queueLimit"], 100000)
    weight = number(p["penalty"], 0.01, 100000)
    method = p["method"]
    if method == "robust":
        return robust(p, arrivals, rates, maximum, speed, limit, weight)
    explanation = ""
    if method == "auto":
        method = "milp"
        explanation = "Escolha automática • MILP para minimizar o objetivo ponderado com fila limitada. "
    elif method == "auto_pareto":
        small = (maximum + 1) ** n <= 50000
        method = "enumerate" if small else "nsga2"
        explanation = (
            "Escolha automática • enumeração para obter a fronteira completa em até 50.000 escalas. "
            if small
            else "Escolha automática • NSGA-II sob orçamento para aproximar a fronteira de um domínio maior. "
        )
    rng = Random(integer(p["seed"], 2**31))
    budget = integer(p["budget"], 400)
    if budget < 20:
        raise Invalid("Use orçamento de pelo menos 20 avaliações.")
    cache = {}

    def direct(key):
        area, _, violation = queue_stats(arrivals, key, speed, limit)
        return sum(r * k for r, k in zip(rates, key)), area, violation

    def evaluate(schedule):
        key = tuple(int(x) for x in schedule)
        if key not in cache:
            cache[key] = direct(key)
        return cache[key]

    def score(t):
        cost, area, violation = t
        return (
            cost
            + weight * area
            + violation * (1 + sum(rates) * maximum + weight * n * limit)
        )

    # A variável de saldo é positiva e tem custo estritamente positivo.
    a = np.zeros((n, 2 * n))
    for i in range(n):
        a[i, i] = speed
        a[i, n + i] = 1
        if i:
            a[i, n + i - 1] = -1
    bounds = Bounds(np.zeros(2 * n), [maximum] * n + [limit] * (n - 1) + [0])

    def solve(integral):
        return milp(
            rates + [weight] * n,
            integrality=[integral] * n + [0] * n,
            bounds=bounds,
            constraints=LinearConstraint(a, arrivals, np.inf),
            options={"time_limit": 3, "mip_rel_gap": 0},
        )

    relaxation = solve(0)
    if relaxation.status == 2:
        return {
            "rows": [],
            "message": "Sem solução. Capacidade máxima incompatível com limite de fila ou esvaziamento final.",
        }
    if not relaxation.success:
        raise Invalid("Falha ao resolver a relaxação linear.")
    evaluate([maximum] * n)
    detail = ""
    audit = None
    domain = prod([maximum + 1] * n)
    if method == "milp":
        result = solve(1)
        if not result.success:
            raise Invalid("Solver sem prova de término dentro do tempo.")
        evaluate(np.rint(result.x[:n]))
        detail = "Mínimo da função ponderada certificado pelo solver."
    elif method == "enumerate":
        if domain > 50000:
            raise Invalid("Referência exaustiva limitada a 50.000 combinações.")
        for x in product(range(maximum + 1), repeat=n):
            evaluate(x)
        detail = "Referência exaustiva."
    elif method == "constraints":
        nodes = 0

        def branch(schedule, q):
            nonlocal nodes
            nodes += 1
            if nodes > 50000:
                raise Invalid("Limite de 50.000 nós. Reduza o domínio ou use MILP.")
            i = len(schedule)
            if i == n:
                evaluate(schedule)
                return
            for k in range(maximum + 1):
                remaining = max(0, q + arrivals[i] - speed * k)
                if remaining <= (limit if i < n - 1 else 0):
                    branch(schedule + [k], remaining)

        branch([], 0)
        detail = f"Busca por restrições com poda dos prefixos inviáveis • {nodes} nós."
    elif method == "annealing":
        x = [maximum] * n
        for step in range(budget - 1):
            y = x.copy()
            y[rng.randrange(n)] = rng.randint(0, maximum)
            delta = score(evaluate(x)) - score(evaluate(y))
            temp = max(rates) * maximum * (1 - step / budget) ** 2
            if delta >= 0 or rng.random() < exp(delta / temp):
                x = y
        detail = "Recozimento simulado com resfriamento quadrático."
    elif method == "nsga2":
        from deap import base, tools

        class Fitness(base.Fitness):
            weights = (-1.0, -1.0)

        class Individual(list):
            def __init__(self, x):
                super().__init__(x)
                price, area, bad = evaluate(x)
                self.fitness = Fitness(
                    (
                        price + bad * (sum(rates) * maximum + 1),
                        area + bad * (n * limit + 1),
                    )
                )

        pop = [Individual([maximum] * n)]
        for i in range(1, budget):
            first = rng.choice(pop)
            second = rng.choice(pop)
            split = rng.randrange(1, n)
            child = first[:split] + second[split:]
            child[rng.randrange(n)] = rng.randint(0, maximum)
            pop.append(Individual(child))
            if len(pop) > 24:
                pop = tools.selNSGA2(pop, 24)
        detail = (
            "NSGA-II com seleção ambiental por dominância e distância de aglomeração."
        )
    elif method == "bayes":
        from .surrogate import ScheduleSurrogate

        if budget > 80:
            raise Invalid("Busca bayesiana limitada a 80 avaliações.")
        candidates = {
            tuple(rng.randint(0, maximum) for _ in range(n)) for _ in range(1500)
        }
        candidates.discard((maximum,) * n)
        withheld = rng.sample(sorted(candidates), min(8, len(candidates) // 4))
        candidates.difference_update(withheld)
        errors = []
        while len(cache) < budget - len(withheld) and candidates:
            keys = sorted(candidates)
            if len(cache) < 8:
                x = rng.choice(keys)
                evaluate(x)
            else:
                model = ScheduleSurrogate(
                    list(cache), [score(v) for v in cache.values()], maximum
                )
                mu, sigma = model.predict(keys)
                index = int(np.argmin(mu - 2 * sigma))
                x = keys[index]
                errors.append(abs(score(evaluate(x)) - mu[index]))
            candidates.remove(x)
        detail = "Processo gaussiano RBF, aquisição por limite inferior. Previsões para equipes inteiras dentro do domínio declarado."
        if errors:
            detail += f" MAE sequencial do escore penalizado {np.mean(errors):.2f} em {len(errors)} previsões."
        if withheld:
            trained = [score(v) for v in cache.values()]
            model = ScheduleSurrogate(list(cache), trained, maximum)
            means, _ = model.predict(withheld)
            expected = np.asarray([score(direct(x)) for x in withheld])
            audit = {
                "title": "Validação reservada do substituto",
                "message": "Escalas reservadas antes da busca, excluídas do ajuste e da seleção das alternativas. O escore inclui penalidades de fila e inviabilidade. A referência constante usa a média do ajuste.",
                "rows": [
                    {
                        "Escalas de ajuste": len(cache),
                        "Escalas reservadas": len(withheld),
                        "MAE do modelo (R$)": float(np.abs(means - expected).mean()),
                        "RMSE do modelo (R$)": float(
                            np.sqrt(np.mean((means - expected) ** 2))
                        ),
                        "MAE da referência constante (R$)": float(
                            np.abs(np.mean(trained) - expected).mean()
                        ),
                    }
                ],
            }
    else:
        raise Invalid("Método desconhecido.")
    viable = sorted((v[0], v[1], x) for x, v in cache.items() if not v[2])
    rows = []
    smallest = float("inf")
    for cost, area, x in viable:
        if area >= smallest:
            continue
        smallest = area
        rows.append(
            {
                "Equipe por período": " / ".join(map(str, x)),
                "Custo (R$)": round(cost, 2),
                "Fila acumulada (pax·período)": area,
                "Objetivo (R$)": round(cost + area * weight, 2),
            }
        )
    rows.sort(key=lambda r: r["Objetivo (R$)"])
    validation_count = audit["rows"][0]["Escalas reservadas"] if audit else 0
    return {
        "rows": rows,
        "evaluations": len(cache) + validation_count,
        "chosen_method": method,
        "lower_bound": float(relaxation.fun),
        **({"details": audit} if audit else {}),
        "message": f"{explanation}{detail} {len(cache)} escalas distintas avaliadas. Limite inferior linear de R$ {relaxation.fun:.2f}. Opções não dominadas avaliadas, ordenadas por objetivo.",
    }


def compare_methods(params):
    arrivals = validate_arrivals(params["arrivals"])
    maximum = integer(params["maximum"], 40)
    if not 2 <= len(arrivals) <= 24 or (maximum + 1) ** len(arrivals) > 50000:
        raise Invalid(
            "Use um problema pequeno com até 50.000 escalas para conferir a referência."
        )
    integer(params["budget"], 80)
    methods = (
        ("enumerate", "Enumeração"),
        ("milp", "Programação inteira mista"),
        ("constraints", "Restrições com poda"),
        ("annealing", "Recozimento simulado"),
        ("nsga2", "NSGA-II"),
        ("bayes", "Busca bayesiana"),
    )
    rows = []
    reference = None
    reference_front = set()
    for method, name in methods:
        start = perf_counter()
        result = optimize({**params, "method": method})
        elapsed = round(perf_counter() - start, 6)
        if method == "enumerate":
            if not result["rows"]:
                return result
            reference = result["rows"][0]["Objetivo (R$)"]
            reference_front = front_pairs(result["rows"])
        feasible = result["rows"]
        best = feasible[0]["Objetivo (R$)"] if feasible else None
        found = front_pairs(feasible) & reference_front
        rows.append(
            {
                "Método": name,
                "Escalas avaliadas": result["evaluations"],
                "Melhor objetivo (R$)": best,
                "Diferença da referência (R$)": round(best - reference, 2)
                if best is not None
                else None,
                "Pontos da frente exata": len(found),
                "Cobertura (%)": round(100 * len(found) / len(reference_front), 2),
                "Tempo (s)": elapsed,
            }
        )
    return {
        "rows": rows,
        "reference": reference,
        "message": f"A enumeração encontrou {len(reference_front)} combinações distintas de custo e fila na frente de referência. O tempo inclui preparação do solver. A comparação usa o orçamento e a semente informados, sem extrapolar para problemas maiores.",
    }


def front_pairs(rows):
    return {(row["Custo (R$)"], row["Fila acumulada (pax·período)"]) for row in rows}
