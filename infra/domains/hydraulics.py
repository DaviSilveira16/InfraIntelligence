"""Triagem hidráulica estacionária de uma rede ramificada com fonte única."""

from math import pi

from ..core import label
from ..intake import Invalid
from ..lab import number
from ..report import number as format_number

GRAVITY = 9.80665


def keyed(rows, limit, field, key="id"):
    if not isinstance(rows, list) or not 1 <= len(rows) <= limit:
        raise Invalid(f"Informe de 1 a {limit} registros em {field}.")
    mapped = {label(row[key], 45): row for row in rows}
    if len(mapped) != len(rows):
        raise Invalid(f"Identificadores repetidos em {field}.")
    return mapped


def tree(data, source, nodes):
    pipes = keyed(data["pipes"], 59, "pipes")
    incoming = {}
    following = {node: [] for node in nodes}
    for key, pipe in pipes.items():
        a, b = label(pipe["from"], 45), label(pipe["to"], 45)
        if a not in nodes or b not in nodes or a == b or b == source or b in incoming:
            raise Invalid(
                "A rede deve ter uma fonte e um único trecho de entrada em cada nó atendido."
            )
        incoming[b] = key
        following[a].append((b, key))
    traversal = [source]
    for a in traversal:
        traversal.extend(b for b, _ in following[a])
    if set(traversal) != set(nodes):
        raise Invalid("Há nós desconectados da fonte ou ciclos na rede.")
    return pipes, following, traversal


def pipe_settings(pipe):
    length = number(pipe["length_m"], 0.01, 1e6)
    diameter = number(pipe["diameter_mm"], 1, 10000) / 1000
    friction = number(pipe["friction_factor"], 0.0001, 1)
    minor = number(pipe.get("minor_k", 0), 0, 1e4)
    return diameter, length, friction, minor


def check_case(case, source, nodes, head, pipes, following, traversal, velocity_limit):
    factor = number(case["demand_factor"], 0, 10)
    loads = {key: node["demand_lps"] * factor for key, node in nodes.items()}
    flow = {}
    for a in reversed(traversal):
        for b, key in following[a]:
            flow[key] = loads[b]
            loads[a] += loads[b]
    heads = {source: head}
    rows = []
    worst_node = None
    margin = float("inf")
    vmax = 0.0
    for a in traversal:
        pressure = heads[a] - nodes[a]["elevation_m"]
        if a != source:
            gap = pressure - nodes[a]["min_head_m"]
            if gap < margin:
                margin, worst_node = gap, a
        for b, key in following[a]:
            diameter, length, friction, minor = pipes[key]
            velocity = flow[key] / 1000 / (pi * diameter**2 / 4)
            loss = (friction * length / diameter + minor) * velocity**2 / (2 * GRAVITY)
            heads[b] = heads[a] - loss
            vmax = max(vmax, velocity)
            downstream = heads[b] - nodes[b]["elevation_m"]
            rows.append(
                {
                    "Trecho": key,
                    "Origem": a,
                    "Destino": b,
                    "Vazão imposta (L/s)": round(flow[key], 3),
                    "Velocidade (m/s)": round(velocity, 4),
                    "Perda de carga (m)": round(loss, 4),
                    "Carga de pressão a jusante (m)": round(downstream, 4),
                    "Pressão mínima declarada (m)": nodes[b]["min_head_m"],
                }
            )
    return {
        "margin": margin,
        "node": worst_node,
        "vmax": vmax,
        "source_flow": loads[source],
        "meets_pressure": margin >= -1e-9,
        "meets_velocity": vmax <= velocity_limit + 1e-9,
        "rows": rows,
    }


def assess(data):
    raw = keyed(data["nodes"], 60, "nodes")
    source = label(data["source"], 45)
    if source not in raw or len(raw) < 2:
        raise Invalid("Informe uma fonte existente e ao menos um nó atendido.")
    nodes = {
        key: {
            "demand_lps": number(node.get("demand_lps", 0), 0, 1e4),
            "elevation_m": number(node["elevation_m"], -1000, 10000),
            "min_head_m": number(node.get("min_head_m", 0), 0, 500),
        }
        for key, node in raw.items()
    }
    if nodes[source]["demand_lps"]:
        raise Invalid("Informe a demanda nos nós atendidos, com demanda zero na fonte.")
    head = number(data["source_head_m"], -1000, 10500)
    if head < nodes[source]["elevation_m"]:
        raise Invalid("A carga na fonte precisa ser maior ou igual à sua cota.")
    vmax = number(data["max_velocity_mps"], 0.01, 20)
    raw_pipes, following, traversal = tree(data, source, nodes)
    pipes = {key: pipe_settings(pipe) for key, pipe in raw_pipes.items()}
    cases = keyed(data["cases"], 12, "cases", key="name")
    alternatives = {"Rede base": {"changes": {}, "cost": 0}}
    if "alternatives" in data:
        extra = keyed(data["alternatives"], 12, "alternatives", key="name")
        if "Rede base" in extra:
            raise Invalid("Reserve o nome Rede base para a configuração original.")
        alternatives.update(extra)
    rows = []
    results = {}
    for name, alternative in alternatives.items():
        changes = alternative["changes"]
        if not isinstance(changes, dict) or set(changes) - pipes.keys():
            raise Invalid("As alterações devem referenciar trechos da rede.")
        configured = dict(pipes)
        for pipe, diameter in changes.items():
            configured[pipe] = pipe_settings(
                {**raw_pipes[pipe], "diameter_mm": diameter}
            )
        cost = number(alternative["cost"])
        for case_name, case in cases.items():
            result = check_case(
                case, source, nodes, head, configured, following, traversal, vmax
            )
            results[(name, case_name)] = result
            rows.append(
                {
                    "Alternativa": name,
                    "Cenário": case_name,
                    "Investimento adicional (R$)": cost,
                    "Vazão total imposta (L/s)": round(result["source_flow"], 3),
                    "Nó limitante": result["node"],
                    "Menor folga de pressão (m)": round(result["margin"], 4),
                    "Pico de velocidade (m/s)": round(result["vmax"], 4),
                    "Atende pressão": result["meets_pressure"],
                    "Atende velocidade": result["meets_velocity"],
                }
            )
    viable = [
        name
        for name in alternatives
        if all(
            results[(name, case)]["meets_pressure"]
            and results[(name, case)]["meets_velocity"]
            for case in cases
        )
    ]
    if viable:
        selected = min(viable, key=lambda name: alternatives[name]["cost"])
        message = f"Menor investimento que atende aos limites declarados em todos os cenários • {selected} • R$ {format_number(alternatives[selected]['cost'])}."
    else:
        selected = "Rede base"
        message = "Nenhuma alternativa atende simultaneamente à pressão mínima e à velocidade máxima em todos os cenários."
    critical = min(cases, key=lambda name: results[(selected, name)]["margin"])
    return {
        "rows": rows,
        "selected": selected if viable else None,
        "details": {
            "title": "Trechos no cenário de menor folga de pressão",
            "message": f"{selected} · {critical}. A vazão é imposta pelo cenário de demanda. Valores baixos ou negativos de pressão indicam que essa demanda não é sustentada pelas hipóteses do modelo.",
            "rows": results[(selected, critical)]["rows"],
        },
        "message": message
        + " Rede ramificada de seção cheia, carga fixa, demandas impostas e fatores de atrito informados. Não inclui malhas, bombas, reservação ou transientes.",
    }
