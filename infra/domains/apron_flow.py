"""Planejamento discreto de ocupação e circulação em uma malha de pátio."""

from collections import defaultdict
from dataclasses import dataclass
from heapq import heappop, heappush
from math import ceil, dist

from ..core import integer, label
from ..intake import Invalid
from ..lab import number
from ..report import number as format_number

DAY = 86400
MAX_STATES = 30000
MAX_OPTIONS = 600
Resource = tuple[str, ...]


@dataclass(frozen=True)
class Link:
    start: str
    end: str
    seconds: int
    span: float

    @property
    def resource(self):
        return ("Ligação", *sorted((self.start, self.end)))


@dataclass(frozen=True)
class Window:
    resource: Resource
    start: int
    end: int


@dataclass(frozen=True)
class Option:
    flight: str
    stand: str
    delay: int
    cost: int
    arrival: tuple[Link, ...]
    departure: tuple[Link, ...]
    windows: tuple[Window, ...]


def whole(value, maximum, field):
    if type(value) is not int or not 0 <= value <= maximum:
        raise Invalid(f"Use {field} inteiro de 0 a {maximum} s.")
    return value


def unique_rows(rows, limit, field):
    if not isinstance(rows, list) or not 1 <= len(rows) <= limit:
        raise Invalid(f"Informe de 1 a {limit} registros em {field}.")
    indexed = {label(row["id"], 45): row for row in rows}
    if len(indexed) != len(rows):
        raise Invalid(f"Use identificadores distintos em {field}.")
    return indexed


def read_network(data):
    from shapely.geometry import LineString, Point

    nodes = {
        key: (number(value["x"], -1e5, 1e5), number(value["y"], -1e5, 1e5))
        for key, value in unique_rows(data["nodes"], 60, "nodes").items()
    }
    if len(set(nodes.values())) != len(nodes):
        raise Invalid("Nós distintos precisam ter coordenadas distintas.")
    edges = data["links"]
    if not isinstance(edges, list) or not 1 <= len(edges) <= 90:
        raise Invalid("Informe de 1 a 90 ligações.")
    paths = {}
    restrictions = defaultdict(list)
    for row in edges:
        a, b = label(row["from"], 45), label(row["to"], 45)
        both = row.get("both", True)
        key = tuple(sorted((a, b)))
        if (
            a == b
            or a not in nodes
            or b not in nodes
            or key in paths
            or type(both) is not bool
        ):
            raise Invalid("Confira os nós, sentidos e ligações duplicadas.")
        line = LineString([nodes[a], nodes[b]])
        for other, test in paths.items():
            shared = set(key).intersection(other)
            intersection = line.intersection(test)
            if not intersection.is_empty and (
                not shared or not intersection.equals(Point(nodes[next(iter(shared))]))
            ):
                raise Invalid("Modele cada cruzamento da malha como um nó em comum.")
        paths[key] = line
        seconds = max(
            1, ceil(dist(nodes[a], nodes[b]) / number(row["speed_mps"], 0.1, 50))
        )
        span = number(row["max_span_m"], 1, 200)
        restrictions[a].append(Link(a, b, seconds, span))
        if both:
            restrictions[b].append(Link(b, a, seconds, span))
    for links in restrictions.values():
        links.sort(key=lambda edge: edge.end)
    return nodes, restrictions, list(paths)


def routes(graph, start, end, span, blocked, count, budget):
    """Enumere caminhos simples em ordem crescente de tempo."""
    heap = [(0, (start,), ())]
    found = []
    while heap and len(found) < count:
        time, visited, path = heappop(heap)
        budget[0] -= 1
        if budget[0] < 0:
            raise Invalid(
                "A busca de caminhos excedeu o limite. Reduza a malha ou o número de alternativas."
            )
        if visited[-1] == end:
            found.append((time, path))
            continue
        for edge in graph.get(visited[-1], ()):
            if (
                edge.span >= span
                and edge.end not in visited
                and (edge.end == end or edge.end not in blocked)
            ):
                heappush(
                    heap, (time + edge.seconds, (*visited, edge.end), (*path, edge))
                )
    return found


def movement(path, start, link_clear, node_clear):
    windows = []
    for edge in path:
        finish = start + edge.seconds
        windows.extend(
            (
                Window(("Nó", edge.start), start, start + node_clear),
                Window(edge.resource, start, finish + link_clear),
            )
        )
        start = finish
    windows.append(Window(("Nó", path[-1].end), start, start + node_clear))
    return windows


def conflict_pairs(options):
    groups = defaultdict(list)
    for i, option in enumerate(options):
        for window in option.windows:
            groups[window.resource].append((window.start, window.end, i))
    all_pairs = set()
    by_resource = {}
    for resource, intervals in groups.items():
        active = []
        pairs = set()
        for start, end, i in sorted(intervals):
            active = [(until, j) for until, j in active if until > start]
            for _, j in active:
                if options[i].flight != options[j].flight:
                    pairs.add(tuple(sorted((i, j))))
            active.append((end, i))
        if pairs:
            by_resource[resource] = len(pairs)
            all_pairs.update(pairs)
    return sorted(all_pairs), by_resource


def validate_flights(rows, nodes, parked):
    flights = {}
    for key, row in rows.items():
        entry, exit_ = label(row["entry"], 45), label(row["exit"], 45)
        if (
            entry not in nodes
            or exit_ not in nodes
            or entry in parked
            or exit_ in parked
        ):
            raise Invalid(f"Entrada ou saída de {key} sem nó válido fora das posições.")
        start = whole(row["start_s"], DAY, "início de ocupação")
        end = whole(row["end_s"], DAY, "fim de ocupação")
        if start >= end:
            raise Invalid(f"Fim da ocupação de {key} deve suceder o início.")
        push = whole(row.get("pushback_s", 0), 600, "reboque")
        tug = label(row["tug"], 45) if push else None
        flights[key] = (
            entry,
            exit_,
            start,
            end,
            number(row["span_m"], 1, 200),
            push,
            tug,
        )
    return flights


def closed_windows(rows, nodes, graph, stands, flights):
    if not isinstance(rows, list) or len(rows) > 48:
        raise Invalid("Informe até 48 indisponibilidades em closures.")
    known = {
        (resource, key)
        for resource, keys in (
            ("Nó", nodes),
            ("Posição", stands),
            ("Rebocador", {flight[-1] for flight in flights.values() if flight[-1]}),
        )
        for key in keys
    }
    known.update(edge.resource for edges in graph.values() for edge in edges)
    by_resource = defaultdict(list)
    types = {"node": "Nó", "stand": "Posição", "tug": "Rebocador", "link": "Ligação"}
    for row in rows:
        kind = row.get("type")
        if kind not in types:
            raise Invalid("A indisponibilidade deve indicar node, link, stand ou tug.")
        resource = (
            ("Ligação", *sorted((label(row["from"], 45), label(row["to"], 45))))
            if kind == "link"
            else (types[kind], label(row["id"], 45))
        )
        start = whole(row["start_s"], DAY, "início da indisponibilidade")
        end = whole(row["end_s"], DAY, "fim da indisponibilidade")
        if resource not in known or end <= start:
            raise Invalid(
                "A indisponibilidade precisa de um recurso existente e um intervalo crescente."
            )
        by_resource[resource].append((start, end))
    return by_resource


def candidates(data, nodes, graph):
    stands = {}
    for key, row in unique_rows(data["stands"], 12, "stands").items():
        node = label(row["node"], 45)
        if node not in nodes or any(s[0] == node for s in stands.values()):
            raise Invalid("Cada posição precisa de um nó exclusivo existente na malha.")
        stands[key] = (node, number(row["max_span_m"], 1, 200), number(row["cost"]))
    parked = {s[0] for s in stands.values()}
    flights = validate_flights(
        unique_rows(data["flights"], 18, "flights"), nodes, parked
    )
    closures = closed_windows(data.get("closures", []), nodes, graph, stands, flights)
    link_clear = whole(data["link_clearance_s"], 600, "liberação de ligação")
    node_clear = integer(data["node_clearance_s"], 600)
    stand_clear = whole(data["stand_clearance_s"], 600, "liberação de posição")
    path_count = integer(data.get("paths_per_leg", 2), 3)
    raw_delays = data.get("departure_delays_s", [0])
    if not isinstance(raw_delays, list) or not 1 <= len(raw_delays) <= 4:
        raise Invalid("Informe de um a quatro atrasos de saída em departure_delays_s.")
    delays = sorted({whole(value, 600, "atraso de saída") for value in raw_delays})
    if 0 not in delays or len(delays) != len(raw_delays):
        raise Invalid("Os atrasos devem ser distintos e incluir zero.")
    taxi_cost = number(data.get("taxi_cost_per_s", 0), 0, 1000)
    delay_cost = number(data.get("delay_cost_per_s", 0), 0, 1000)
    options = []
    missing = []
    budget = [MAX_STATES]
    cache = {}
    blocked = 0

    def path_options(start, end, span):
        key = (start, end, span)
        if key not in cache:
            cache[key] = routes(graph, start, end, span, parked, path_count, budget)
        return cache[key]

    for flight, (entry, exit_, start, end, span, push, tug) in flights.items():
        before = len(options)
        for stand, (node, width, fee) in stands.items():
            if span > width:
                continue
            arrival = path_options(entry, node, span)
            departure = path_options(node, exit_, span)
            for inbound_s, inbound in arrival:
                begin = start - inbound_s
                if begin < 0:
                    continue
                inbound_windows = movement(inbound, begin, link_clear, node_clear)
                for outbound_s, outbound in departure:
                    for delay in delays:
                        release = end + delay + push
                        if release + outbound_s > DAY:
                            continue
                        extra = (
                            [Window(("Rebocador", tug), end + delay, release)]
                            if tug
                            else []
                        )
                        windows = (
                            Window(("Posição", stand), start, release + stand_clear),
                            *inbound_windows,
                            *extra,
                            *movement(outbound, release, link_clear, node_clear),
                        )
                        if any(
                            window.start < end_s and start_s < window.end
                            for window in windows
                            for start_s, end_s in closures.get(window.resource, ())
                        ):
                            blocked += 1
                            continue
                        cost = round(
                            100
                            * (
                                fee
                                + taxi_cost * (inbound_s + outbound_s + push)
                                + delay_cost * delay
                            )
                        )
                        options.append(
                            Option(
                                flight, stand, delay, cost, inbound, outbound, windows
                            )
                        )
                        if len(options) > MAX_OPTIONS:
                            raise Invalid(
                                "Mais de 600 combinações válidas. Reduza voos, posições, caminhos ou atrasos."
                            )
        if len(options) == before:
            missing.append(
                {
                    "Voo": flight,
                    "Restrição": "Nenhuma alternativa individual após conferir largura, caminhos, janelas e indisponibilidades.",
                }
            )
    return flights, options, missing, path_count, blocked


def solve(options, flight_ids, pairs):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import coo_array

    index = {key: i for i, key in enumerate(flight_ids)}
    row = [index[option.flight] for option in options]
    col = list(range(len(options)))
    for p, (a, b) in enumerate(pairs, len(index)):
        row.extend((p, p))
        col.extend((a, b))
    constraint = coo_array(
        (np.ones(len(row)), (row, col)),
        shape=(len(index) + len(pairs), len(options)),
    ).tocsc()
    result = milp(
        [option.cost for option in options],
        integrality=np.ones(len(options)),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(
            constraint, np.r_[np.ones(len(index)), np.zeros(len(pairs))], 1
        ),
        options={"time_limit": 8, "mip_rel_gap": 0.0},
    )
    if result.status == 2:
        return None, "Inviável no conjunto enumerado"
    if result.x is None:
        raise Invalid(
            "O solver terminou sem solução candidata e sem prova de inviabilidade. Reduza o recorte."
        )
    chosen = [option for option, value in zip(options, result.x) if value > 0.5]
    # Reconstrua a ocupação selecionada antes de publicar uma candidata.
    reservations = defaultdict(list)
    for option in chosen:
        for window in option.windows:
            reservations[window.resource].append(
                (window.start, window.end, option.flight)
            )
    sorted_windows = [sorted(windows) for windows in reservations.values()]
    conflicting = any(
        left[1] > right[0] and left[2] != right[2]
        for windows in sorted_windows
        for i, left in enumerate(windows)
        for right in windows[i + 1 :]
    )
    if sorted(option.flight for option in chosen) != sorted(flight_ids) or conflicting:
        raise Invalid("A candidata diverge da conferência de ocupação dos recursos.")
    return (
        chosen,
        "Mínimo comprovado no conjunto enumerado"
        if result.success
        else "Candidata. Mínimo não comprovado.",
    )


def path_names(path):
    return [path[0].start, *(link.end for link in path)]


def simulate(data):
    nodes, graph, links = read_network(data)
    flights, options, missing, path_count, blocked = candidates(data, nodes, graph)
    if missing:
        return {
            "rows": [],
            "checks": missing,
            "message": "Sem plano. Há voos sem alternativa individual no recorte.",
        }
    pairs, resources = conflict_pairs(options)
    chosen, status = solve(options, flights, pairs)
    checks = [
        {"Recurso": " · ".join(resource), "Pares de alternativas em conflito": count}
        for resource, count in sorted(
            resources.items(), key=lambda pair: (-pair[1], pair[0])
        )[:12]
    ]
    if chosen is None:
        return {
            "rows": [],
            "checks": checks,
            "message": f"{status}. As reservas se sobrepõem mesmo após combinar os caminhos, posições e atrasos disponíveis. O quadro indica recursos disputados no conjunto, sem atribuir uma causa única.",
        }
    rows = []
    movements = []
    for option in chosen:
        _, _, start, end, _, push, tug = flights[option.flight]
        rows.append(
            {
                "Voo": option.flight,
                "Posição": option.stand,
                "Ocupa desde (s)": start,
                "Libera após (s)": option.windows[0].end,
                "Chegada em circulação (s)": sum(
                    link.seconds for link in option.arrival
                ),
                "Saída em circulação (s)": sum(
                    link.seconds for link in option.departure
                ),
                "Reboque (s)": push,
                "Rebocador": tug,
                "Atraso adicional (s)": option.delay,
                "Saída da malha (s)": end
                + option.delay
                + push
                + sum(link.seconds for link in option.departure),
                "Custo (R$)": option.cost / 100,
            }
        )
        movements.append(
            {
                "flight": option.flight,
                "arrival": path_names(option.arrival),
                "departure": path_names(option.departure),
                "reservations": [
                    {"resource": " · ".join(w.resource), "start": w.start, "end": w.end}
                    for w in sorted(
                        option.windows, key=lambda w: (w.start, w.end, w.resource)
                    )
                ],
            }
        )
    total = format_number(sum(option.cost for option in chosen) / 100)
    return {
        "rows": rows,
        "checks": checks,
        "blocked_by_closures": blocked,
        "apron": {"nodes": nodes, "links": links, "movements": movements},
        "message": f"{status}. {len(options)} alternativas de voo e {len(pairs)} pares incompatíveis conferidos. "
        f"Custo de R$ {total}. Até {path_count} caminhos por direção e posição. "
        + (
            f"{blocked} alternativas eliminadas por indisponibilidade. "
            if blocked
            else ""
        )
        + "Os movimentos seguem segmentos retos em tempo discreto. As reservas são parâmetros de estudo, sujeitos a validação para uso operacional.",
    }
