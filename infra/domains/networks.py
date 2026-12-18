"""Modelos de balanço estacionário para triagem de alternativas."""

from decimal import Decimal
from itertools import combinations
from math import pi

from ..core import integer, label
from ..intake import Invalid
from ..lab import number


def road(p):
    lanes = integer(p["lanes"], 20)
    capacity = lanes * number(p["perLane"], 1, 10000)
    return capacity, "veículos/h", lanes, "faixas"


def rail(p):
    tracks = integer(p["tracks"], 20)
    capacity = tracks * 3600 / number(p["headway"], 1, 86400)
    return capacity, "trens/h", tracks, "vias independentes"


def water(p):
    diameter = number(p["diameter"], 1, 10000)
    capacity = 1000 * number(p["speed"], 0.01, 20) * pi * (diameter / 2000) ** 2
    return capacity, "L/s", diameter, "mm"


def compare(domain, params):
    if "upgrades" in params:
        return expansion(domain, params)
    if "links" in params:
        return network(domain, params)
    demand = number(params["demand"], 0, 1e7)
    options = params["options"]
    if not isinstance(options, list) or not 1 <= len(options) <= 64:
        raise Invalid("Use de 1 a 64 alternativas.")
    rows = []
    for option in options:
        capacity, unit, size, dimension = {"road": road, "rail": rail, "water": water}[
            domain
        ](option)
        rows.append(
            {
                "Dimensão": f"{size} {dimension}",
                f"Capacidade ({unit})": round(capacity, 4),
                f"Déficit ({unit})": round(max(0, demand - capacity), 4),
                "Utilização (%)": round(100 * demand / capacity, 2),
                "Investimento (R$)": number(option["cost"]),
                "Atende demanda": demand <= capacity,
            }
        )
    valid = [r for r in rows if r["Atende demanda"]]
    best = min(valid, key=lambda r: r["Investimento (R$)"]) if valid else None
    return {
        "rows": rows,
        "message": "Menor investimento viável • " + best["Dimensão"]
        if best
        else "Todas as opções têm capacidade insuficiente.",
    }


def network(domain, params):
    from collections import deque

    from scipy.sparse import csr_array
    from scipy.sparse.csgraph import maximum_flow

    demand = number(params["demand"], 0, 1e7)
    source, sink = label(params["from"], 40), label(params["to"], 40)
    links = params["links"]
    if source == sink or not isinstance(links, list) or not 1 <= len(links) <= 80:
        raise Invalid("Indique origem e destino distintos e de 1 a 80 ligações.")
    model = {"road": road, "rail": rail, "water": water}[domain]
    nodes = {source: 0, sink: 1}
    edges = {}
    for link in links:
        a, b = label(link["from"], 40), label(link["to"], 40)
        if a == b or (a, b) in edges:
            raise Invalid(
                "Use ligações direcionadas distintas, sem laços ou paralelas."
            )
        # Arcos em sentidos opostos usam recursos independentes.
        capacity, unit, _, _ = model(link)
        nodes.setdefault(a, len(nodes))
        nodes.setdefault(b, len(nodes))
        edges[a, b] = (int(capacity * 1000), number(link["cost"]))
    if len(nodes) > 40:
        raise Invalid("Use até 40 nós.")
    starts, ends = zip(*((nodes[a], nodes[b]) for a, b in edges))
    capacities = [c for c, _ in edges.values()]
    graph = csr_array(
        (capacities, (starts, ends)), shape=(len(nodes),) * 2, dtype="int64"
    )
    solution = maximum_flow(graph, 0, 1)
    residual = (graph - solution.flow).toarray()
    reachable = {0}
    queue = deque([0])
    while queue:
        for node, remaining_capacity in enumerate(residual[queue.popleft()]):
            if remaining_capacity > 0 and node not in reachable:
                reachable.add(node)
                queue.append(node)
    cut = sum(
        c
        for (a, b), (c, _) in edges.items()
        if nodes[a] in reachable and nodes[b] not in reachable
    )
    if cut != solution.flow_value:
        raise Invalid("O fluxo calculado diverge do corte de referência.")
    capacity = cut / 1000
    rows = []
    for (a, b), (limit, cost) in edges.items():
        rows.append(
            {
                "Origem": a,
                "Destino": b,
                f"Capacidade ({unit})": limit / 1000,
                f"Fluxo no máximo ({unit})": max(0, solution.flow[nodes[a], nodes[b]])
                / 1000,
                "Corte mínimo": nodes[a] in reachable and nodes[b] not in reachable,
                "Investimento (R$)": cost,
            }
        )
    total = sum(cost for _, cost in edges.values())
    result = {
        "rows": rows,
        "capacity": capacity,
        "unit": unit,
        "gap": max(0, demand - capacity),
        "investment": total,
        "message": f"Capacidade de {capacity:g} {unit} entre {source} e {sink}. Déficit de {max(0, demand - capacity):g} {unit}. "
        f"Investimento total de R$ {total:,.2f}. Corte verificado. "
        "Cada ligação tem capacidade fixa, arredondada para baixo a 0,001 unidade. "
        "Fluxo agregado com origem e destino únicos. Sem interseções, ocupação dinâmica ou perdas de carga.",
    }
    if "profile" in params:
        result["profile"] = balance_profile(domain, capacity, params["profile"])
    return result


def balance_profile(domain, capacity, profile):
    """Balanço de demanda por período no limite agregado da rede."""
    if not isinstance(profile, list) or not 1 <= len(profile) <= 96:
        raise Invalid("Informe um perfil de 1 a 96 períodos em profile.")
    # O excedente de água é volume não entregue naquele período. Nas redes
    # de transporte, a demanda que espera é carregada ao período seguinte.
    water_domain = domain == "water"
    unit = {"road": "veículos/h", "rail": "trens/h", "water": "L/s"}[domain]
    volume = {"road": "veículos", "rail": "trens", "water": "L"}[domain]
    balance = 0.0
    rows = []
    for i, period in enumerate(profile, 1):
        minutes = integer(period["minutes"], 1440)
        demand = number(period["demand"], 0, 1e7)
        duration = minutes * (60 if water_domain else 1 / 60)
        requested = balance + demand * duration
        delivered = min(requested, capacity * duration)
        remaining = max(0, requested - delivered)
        rows.append(
            {
                "Período": i,
                "Duração (min)": minutes,
                f"Demanda ({unit})": demand,
                f"Disponível ({volume})": round(capacity * duration, 3),
                f"Atendido ({volume})": round(delivered, 3),
                f"Volume não entregue ({volume})"
                if water_domain
                else f"Fila final ({volume})": round(remaining, 3),
            }
        )
        balance = 0 if water_domain else remaining
    return {
        "rows": rows,
        "message": (
            "Balanço de volumes por período. Sem armazenamento ou redistribuição de água entre períodos."
            if water_domain
            else "Fila agregada na origem, com taxas constantes por período. Valores fracionários representam fluxo médio. Sem viagem, sinalização, cruzamentos ou bloqueio entre trechos."
        ),
    }


DIMENSIONS = {
    "road": (road, ("lanes", "perLane")),
    "rail": (rail, ("tracks", "headway")),
    "water": (water, ("diameter", "speed")),
}


def cents(value):
    prices = Decimal(str(number(value))) * 100
    if prices != prices.to_integral_value():
        raise Invalid("Use valores em reais com até duas casas decimais.")
    return int(prices)


def expansion(domain, params):
    """Enumere reforços discretos e compare custo incremental e capacidade."""
    budget = cents(params["budget"])
    base = {
        key: value
        for key, value in params.items()
        if key not in ("profile", "upgrades", "budget")
    }
    reference = network(domain, base)
    demands = number(params["demand"], 0, 1e7)
    model, dimensions = DIMENSIONS[domain]
    links = {
        (label(link["from"], 40), label(link["to"], 40)): link for link in base["links"]
    }
    raw = params["upgrades"]
    if not isinstance(raw, list) or not 1 <= len(raw) <= 8:
        raise Invalid("Cadastre de um a oito reforços para comparar por enumeração.")
    upgrades = []
    names = set()
    for option in raw:
        name = label(option["name"], 50)
        key = (label(option["from"], 40), label(option["to"], 40))
        patch = option["upgrade"]
        if name.casefold() in names or key not in links:
            raise Invalid("Use nomes distintos e ligações existentes na rede.")
        if (
            not isinstance(patch, dict)
            or not patch
            or not set(patch) <= set(dimensions)
        ):
            raise Invalid("Informe somente dimensões da disciplina no reforço.")
        link = {**links[key], **patch}
        if int(1000 * model(link)[0]) <= int(1000 * model(links[key])[0]):
            raise Invalid("Cada reforço deve ampliar a capacidade da ligação.")
        names.add(name.casefold())
        upgrades.append((name, key, cents(option["cost"]), link))

    trials = [(0, reference["capacity"], ())]
    skipped = 0
    for size in range(1, len(upgrades) + 1):
        for subset in combinations(upgrades, size):
            patches = {key: link for _, key, _, link in subset}
            if len(patches) != size:
                continue
            cost = sum(option[2] for option in subset)
            if cost > budget:
                skipped += 1
                continue
            candidate = network(
                domain,
                {
                    **base,
                    "links": [patches.get(key, link) for key, link in links.items()],
                },
            )
            trials.append((cost, candidate["capacity"], subset))
    trials.sort(key=lambda value: (value[0], -value[1]))
    feasible = next((trial for trial in trials if trial[1] >= demands), None)
    selected = feasible or min(trials, key=lambda v: (-v[1], v[0]))
    rows = []
    last = -1
    unit = reference["unit"]
    for trial in trials:
        cost, capacity, selection = trial
        efficient = capacity > last
        last = max(last, capacity)
        rows.append(
            {
                "Alternativa": " + ".join(o[0] for o in selection) or "Rede base",
                "Investimento adicional (R$)": cost / 100,
                f"Capacidade ({unit})": capacity,
                f"Déficit ({unit})": round(max(0, demands - capacity), 3),
                "Na fronteira": efficient,
                "Atende à demanda": capacity >= demands,
                "Selecionada": trial is selected,
            }
        )
    selected_name = " + ".join(o[0] for o in selected[2]) or "Rede base"
    outcome = (
        "Menor investimento que atende à demanda"
        if feasible
        else "Demanda não atendida. Maior capacidade dentro do orçamento"
    )
    result = {
        "rows": rows,
        "selected_capacity": selected[1],
        "selected_cost": selected[0] / 100,
        "message": f"{outcome} • {selected_name}. {len(trials)} combinações avaliadas e {skipped} acima do orçamento. "
        "Até um reforço por ligação. Os custos são incrementais. A solução vale para as capacidades declaradas e alternativas cadastradas.",
    }
    if "profile" in params:
        result["profile"] = balance_profile(domain, selected[1], params["profile"])
    return result
