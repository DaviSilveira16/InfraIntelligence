"""Experimentos reproduzíveis de demanda, serviço e custos."""

from itertools import product
from math import ceil, sqrt
from random import Random
from statistics import fmean

from .core import integer, label
from .domains.airport import simulate
from .intake import Invalid


def number(v, lo=0, hi=1e9):
    if type(v) not in (int, float) or not lo <= v <= hi:
        raise Invalid(f"Valor fora do intervalo de {lo} a {hi}.")
    return v


def plan(body):
    method = body["method"]
    cost_class = body.get("costClass", "Ilustrativo")
    if cost_class not in ("Ilustrativo", "Orçamento", "Aprovado externamente"):
        raise Invalid("Informe a origem dos valores.")
    reference = (
        label(body.get("costReference", ""), 180) if cost_class != "Ilustrativo" else ""
    )
    financial = 0 if method == "grade" else number(body.get("financial", 0), 0, 50)
    if method not in ("grade", "lhs", "monte", "sensibilidade", "global", "doe"):
        raise Invalid("Método desconhecido.")
    stochastic = method in ("lhs", "monte", "global")
    distribution = body.get("distribution", "uniforme") if stochastic else "uniforme"
    if distribution not in ("uniforme", "triangular"):
        raise Invalid("Selecione uma distribuição disponível.")
    dependence = number(body.get("dependence", 0), -1, 1) if stochastic else 0
    if method == "global" and dependence:
        raise Invalid("A decomposição de Sobol exige fatores independentes.")
    low, high = integer(body["low"], 64), integer(body["high"], 64)
    n = integer(body["replicas"], 256)
    base_replicas = n
    if method == "grade":
        n = 1
    if method == "sensibilidade":
        n = 9 if financial else 5
    spread = number(body["spread"], 0, 50)
    if method == "doe":
        factors = 2 * bool(spread) + 2 * bool(financial)
        n = 1 + 2**factors if factors else 1
    if method == "global":
        if base_replicas < 16 or not (spread or financial):
            raise Invalid("Use pelo menos 16 amostras de base e algum fator variável.")
        n = base_replicas * (2 + 2 * bool(spread) + 2 * bool(financial))
    if dependence and (not spread or base_replicas < 8):
        raise Invalid(
            "A dependência exige variação operacional e pelo menos oito réplicas."
        )
    if high < low or (high - low + 1) * n > 1024:
        raise Invalid("Use intervalo crescente e até 1.024 avaliações.")
    config = {
        "method": method,
        "low": low,
        "high": high,
        "replicas": n,
        "seed": integer(body["seed"], 2**31),
        "spread": spread,
        "base_replicas": base_replicas,
        "distribution": distribution,
        "dependence": dependence,
        "financial": financial,
        "costClass": cost_class,
        "costReference": reference,
        "years": integer(body["years"], 100),
        "shifts": integer(body["shifts"], 2190),
        "interest": number(body["interest"], 0, 100),
        "capex": number(body["capex"]),
        "maintenance": number(body["maintenance"]),
        "benefit": number(body["benefit"]),
        "source": label(body["source"], 180),
        "seconds": integer(body["seconds"], 3600),
        "memory": integer(body["memory"], 4096),
        "cpu": integer(body["cpu"], 100),
    }
    if config["memory"] < 32:
        raise Invalid("Reserve pelo menos 32 MiB para o processo.")
    return config, (high - low + 1) * n


def samples(config):
    n, method = config["replicas"], config["method"]
    if method == "grade":
        return [(1, 1)]
    rng = Random(config["seed"])
    span = config["spread"] / 100
    monetary = config.get("financial", 0) / 100
    if method == "doe":
        widths = (span, span, monetary, monetary)
        levels = [(1 - w, 1 + w) if w else (1,) for w in widths]
        center = tuple(1 for _ in widths)
        return [center, *product(*levels)] if any(widths) else [center]
    if method == "sensibilidade":
        points = [(1, 1), (1 - span, 1), (1 + span, 1), (1, 1 - span), (1, 1 + span)]
        if not monetary:
            return points
        return [(*p, 1, 1) for p in points] + [
            (1, 1, 1 - monetary, 1),
            (1, 1, 1 + monetary, 1),
            (1, 1, 1, 1 - monetary),
            (1, 1, 1, 1 + monetary),
        ]

    triangular = config.get("distribution") == "triangular"

    def transform(u, width):
        if triangular:
            midpoint = (sqrt(2 * u) - 1) if u < 0.5 else (1 - sqrt(2 * (1 - u)))
            return 1 + width * midpoint
        return 1 + (2 * u - 1) * width

    if method == "global":
        widths = (span, span, monetary, monetary)
        n = config["base_replicas"]
        a, b = (
            [
                tuple(transform(rng.random(), width) for width in widths)
                for _ in range(n)
            ]
            for _ in range(2)
        )
        mixed = [
            tuple(other[k] if k == column else value for k, value in enumerate(row))
            for column, width in enumerate(widths)
            if width
            for row, other in zip(a, b)
        ]
        return a + b + mixed

    def axis(width=span):
        values = [
            (i + rng.random()) / n if method == "lhs" else rng.random()
            for i in range(n)
        ]
        rng.shuffle(values)
        return [transform(x, width) for x in values]

    demand, service = axis(), axis()
    rho = config.get("dependence", 0)
    if rho:
        latent = [rng.gauss(0, 1) for _ in range(n)]
        paired = [rho * z + sqrt(1 - rho * rho) * rng.gauss(0, 1) for z in latent]
        demand = reorder_ranks(demand, latent)
        service = reorder_ranks(service, paired)
    if monetary:
        return list(zip(demand, service, axis(monetary), axis(monetary)))
    return list(zip(demand, service))


def design_report(body):
    config, total = plan(body)
    teams = config["high"] - config["low"] + 1
    n = config["base_replicas"]
    factors = 2 * bool(config["spread"]) + 2 * bool(config["financial"])
    planned_grid = (
        teams * (n**factors) if config["method"] in ("lhs", "monte", "global") else None
    )
    return {
        "teams": teams,
        "evaluations": total,
        "per_team": config["replicas"],
        "active_factors": factors if config["method"] != "grade" else 0,
        "reference_grid": planned_grid,
        "strata": n if config["method"] == "lhs" else None,
    }


def reorder_ranks(values, scores):
    out = list(values)
    for index, value in zip(
        sorted(range(len(scores)), key=scores.__getitem__), sorted(values)
    ):
        out[index] = value
    return out


FACTORS = ("demand", "service", "price", "investment")


def sobol(config, trials):
    if len(trials) != config["replicas"]:
        return None
    n = config["base_replicas"]
    active = [
        key
        for key, spread in zip(
            FACTORS, [config["spread"]] * 2 + [config["financial"]] * 2
        )
        if spread
    ]
    indices = {}
    for field in ("p95", "present"):
        a = [row[field] for row in trials[:n]]
        b = [row[field] for row in trials[n : 2 * n]]
        mean = fmean(a + b)
        variance = fmean((x - mean) ** 2 for x in a + b)
        indices[field] = []
        for i, factor in enumerate(active, 2):
            mixed = [row[field] for row in trials[i * n : (i + 1) * n]]
            indices[field].append(
                {
                    "factor": factor,
                    "first": 1
                    - fmean((y - z) ** 2 for y, z in zip(b, mixed)) / (2 * variance)
                    if variance
                    else None,
                    "total": fmean((x - z) ** 2 for x, z in zip(a, mixed))
                    / (2 * variance)
                    if variance
                    else None,
                }
            )
    return indices


def evaluate(rows, meta, cfg, seq, design):
    group, index = divmod(seq, cfg["replicas"])
    desks = cfg["low"] + group
    demand, service = design[index][:2]
    price, investment = design[index][2:] or (1, 1)
    # Mesmos quantis empíricos de chegada para todas as equipes.
    n = max(1, round(len(rows) * demand))
    adjusted = []
    for i in range(n):
        pid, t, d = rows[min(len(rows) - 1, int((i + 0.5) * len(rows) / n))]
        adjusted.append((pid, t, max(1, round(d * service))))
    result = simulate(
        adjusted,
        desks,
        cfg.get("target_s", meta["limit"] * 60),
        cfg.get("rate", meta["rate"]),
    )
    cost = round(result["cost"] * price)
    feasible = result["feasible"] and (
        cfg.get("budget_cents") is None or cost <= cfg["budget_cents"]
    )
    annual = price * (cfg["shifts"] * result["cost"] / 100 + desks * cfg["maintenance"])
    factor = sum((1 + cfg["interest"] / 100) ** -k for k in range(1, cfg["years"] + 1))
    initial = desks * cfg["capex"] * investment
    pv = initial + annual * factor
    return {
        "desks": desks,
        "replica": index + 1,
        "demand": demand,
        "service": service,
        "price": price,
        "investment": investment,
        "initial": round(initial, 2),
        "annual": round(annual, 2),
        "passengers": n,
        "p95": result["p95"],
        "cost": cost,
        "feasible": feasible,
        "present": round(pv, 2),
        "net": round(cfg["benefit"] * factor - pv, 2),
    }


def correlation(x, y):
    a, b = fmean(x), fmean(y)
    denom = sqrt(sum((i - a) ** 2 for i in x) * sum((j - b) ** 2 for j in y))
    return sum((i - a) * (j - b) for i, j in zip(x, y)) / denom if denom else None


def summarize(trials, config=None):
    result = []
    for desks in sorted({t["desks"] for t in trials}):
        group = [t for t in trials if t["desks"] == desks]
        nominal = (
            group[: 2 * config["base_replicas"]]
            if config and config["method"] == "global"
            else group
        )
        waits = [t["p95"] for t in nominal]
        costs = [t["present"] for t in nominal]

        def percentile(q, values=waits):
            return sorted(values)[ceil(q * len(values)) - 1]

        anomalies = []
        if len(nominal) >= 8:
            q1, q3 = percentile(0.25), percentile(0.75)
            spread = 1.5 * (q3 - q1)
            anomalies = [
                t["replica"]
                for t in nominal
                if not q1 - spread <= t["p95"] <= q3 + spread
            ]
        result.append(
            {
                "desks": desks,
                "n": len(nominal),
                "p05": percentile(0.05),
                "median": percentile(0.5),
                "p95": percentile(0.95),
                "worst": max(waits),
                "anomalies": anomalies,
                "risk": sum(not t["feasible"] for t in nominal) / len(nominal),
                "present": fmean(t["present"] for t in nominal),
                "net": fmean(t["net"] for t in nominal),
                "cost05": percentile(0.05, costs),
                "cost95": percentile(0.95, costs),
                "loss": sum(t["net"] < 0 for t in nominal) / len(nominal),
                "priceR": correlation([t.get("price", 1) for t in nominal], costs),
                "investmentR": correlation(
                    [t.get("investment", 1) for t in nominal], costs
                ),
                "demandR": correlation([t["demand"] for t in nominal], waits),
                "serviceR": correlation([t["service"] for t in nominal], waits),
                "inputR": correlation(
                    [t["demand"] for t in nominal], [t["service"] for t in nominal]
                ),
                "all_feasible": all(t["feasible"] for t in group),
                "sobol": sobol(config, group)
                if config and config["method"] == "global"
                else None,
            }
        )
    return result


def metrics(actual, predicted):
    if not actual or len(actual) != len(predicted):
        raise Invalid("Forneça pares de observações e previsões.")
    errors = [abs(number(a) - number(p)) for a, p in zip(actual, predicted)]
    ratios = [e / a for e, a in zip(errors, actual) if a]
    return {
        "mae": fmean(errors),
        "rmse": sqrt(fmean(e * e for e in errors)),
        "mape": 100 * fmean(ratios) if ratios else None,
        "excluded": len(actual) - len(ratios),
    }
