"""Triagem geométrica e econômica de alternativas de traçado."""

from itertools import pairwise
from math import dist, hypot

from ..core import integer, label
from ..intake import Invalid
from ..lab import number
from ..report import number as format_number


def radius(a, b, c):
    """Raio do círculo pelos três vértices em planta."""
    ux, uy = b[0] - a[0], b[1] - a[1]
    vx, vy = c[0] - b[0], c[1] - b[1]
    u, v = hypot(ux, uy), hypot(vx, vy)
    cross = abs(ux * vy - uy * vx)
    if cross <= 1e-12 * u * v:
        return 0 if ux * vx + uy * vy < 0 else None
    return u * v * hypot(ux + vx, uy + vy) / (2 * cross)


def earth_quantity(a, b, length, width):
    """Integre as áreas positivas e negativas da seção retangular."""
    if min(a, b) >= 0:
        return (a + b) * length * width / 2, 0
    if max(a, b) <= 0:
        return 0, -(a + b) * length * width / 2
    above = max(a, b)
    below = -min(a, b)
    area_factor = length * width / (2 * (above + below))
    return above**2 * area_factor, below**2 * area_factor


def settings(params):
    allowed = {
        "maxGradePct": (0, 100),
        "minRadiusM": (0, 1e6),
        "maxCapex": (0, 1e15),
        "maxMinutes": (0, 1e9),
        "maxVolumeCapacity": (0, 10),
    }
    raw = params.get("limits", {})
    if not isinstance(raw, dict) or set(raw) - allowed.keys():
        raise Invalid(
            "Informe limites de rampa, raio, CAPEX, tempo ou relação volume/capacidade."
        )
    return {key: number(v, *allowed[key]) for key, v in raw.items()}


def build_alignment(line, earth):
    xyz = line["xyz"]
    if (
        not isinstance(xyz, list)
        or not 2 <= len(xyz) <= 2000
        or any(not isinstance(p, list) or len(p) != 3 for p in xyz)
    ):
        raise Invalid("Cada eixo exige de 2 a 2.000 pontos x, y e z em metros.")
    points = [[number(v, -1e7, 1e7) for v in p] for p in xyz]
    ground = line.get("ground")
    if earth and (not isinstance(ground, list) or len(ground) != len(points)):
        raise Invalid(
            "Informe uma cota do terreno para cada vértice de todos os traçados."
        )
    if earth:
        ground = [number(v, -1e7, 1e7) for v in ground]
    width = number(earth["widthM"], 0.01, 500) if earth else None
    horizontals = [dist(a[:2], b[:2]) for a, b in pairwise(points)]
    if min(horizontals) <= 1e-6:
        raise Invalid(
            "Vértices consecutivos precisam de distância horizontal positiva."
        )
    stations = [0.0]
    fill = cut = 0.0
    for i, length in enumerate(horizontals):
        stations.append(stations[-1] + length)
        if earth:
            f, c = earth_quantity(
                points[i][2] - ground[i],
                points[i + 1][2] - ground[i + 1],
                length,
                width,
            )
            fill += f
            cut += c
    grade = max(
        100 * abs(a[2] - b[2]) / length
        for (a, b), length in zip(pairwise(points), horizontals)
    )
    smallest = min(
        (
            r
            for a, b, c in zip(points, points[1:], points[2:])
            if (r := radius(a, b, c)) is not None
        ),
        default=None,
    )
    length = sum(dist(a, b) for a, b in pairwise(points))
    minutes = 0.06 * length / number(line["kmh"], 0.1, 300)
    base_cost = length * number(line["costPerMeter"])
    earth_cost = (
        fill * number(earth["fillCostPerM3"]) + cut * number(earth["cutCostPerM3"])
        if earth
        else 0
    )
    return {
        "xyz": points,
        "profile": [
            {"station": s, "design": p[2], "ground": ground[i] if earth else None}
            for i, (s, p) in enumerate(zip(stations, points))
        ],
        "grade": grade,
        "radius": smallest,
        "length": length,
        "minutes": minutes,
        "fill": fill,
        "cut": cut,
        "earth_cost": earth_cost,
        "capex": base_cost + earth_cost,
    }


def economic_settings(economics):
    years = integer(economics["years"], 100)
    discount = number(economics["discountPct"], 0, 100) / 100
    return {
        "factor": sum((1 + discount) ** -t for t in range(1, years + 1)),
        "trips": number(economics["annualTrips"], 0, 1e9),
        "km_cost": number(economics["vehicleCostPerKm"]),
        "time_cost": number(economics["timeValuePerHour"]),
        "maintenance": number(economics["maintenancePerKmYear"]),
        "vary": number(economics.get("demandSensitivityPct", 20), 0, 100) / 100,
    }


def life_cost(line, econ, factor):
    km = line["length"] / 1000
    trip = line["minutes"] / 60 * econ["time_cost"] + km * econ["km_cost"]
    annual = econ["trips"] * factor * trip + econ["maintenance"] * km
    return line["capex"] + econ["factor"] * annual


def route(params):
    routes = params["routes"]
    if not isinstance(routes, list) or not 1 <= len(routes) <= 50:
        raise Invalid("Informe de 1 a 50 alternativas de traçado.")
    limits = settings(params)
    earth = params.get("earthworks")
    if earth is not None and not isinstance(earth, dict):
        raise Invalid("Informe as premissas de terraplenagem em earthworks.")
    econ = economic_settings(params["economics"]) if "economics" in params else None
    endpoint_tolerance = params.get("endpointToleranceM")
    if endpoint_tolerance is not None:
        endpoint_tolerance = number(endpoint_tolerance, 0, 1000)
    demand = params.get("demandVph")
    if demand is not None:
        demand = number(demand, 0, 1e7)
    if demand is None and "maxVolumeCapacity" in limits:
        raise Invalid("Informe a demanda horária para usar o limite volume/capacidade.")
    alignments = []
    names = set()
    for line in routes:
        name = label(line["name"])
        if name.casefold() in names:
            raise Invalid("Nomeie os traçados de forma distinta.")
        names.add(name.casefold())
        result = build_alignment(line, earth)
        xyz = result["xyz"]
        if alignments and endpoint_tolerance is not None:
            origin = alignments[0]["xyz"]
            if (
                max(dist(xyz[0], origin[0]), dist(xyz[-1], origin[-1]))
                > endpoint_tolerance
            ):
                raise Invalid(
                    f"Extremidades de {name} divergem da referência além da tolerância."
                )
        vc = (
            (demand / number(line["capacityVph"], 1, 1e7))
            if demand is not None
            else None
        )
        result.update(name=name, vc=vc, violations=[])
        constraints = (
            ("maxGradePct", result["grade"], "rampa"),
            ("maxCapex", result["capex"], "CAPEX"),
            ("maxMinutes", result["minutes"], "tempo livre"),
            ("maxVolumeCapacity", vc, "volume/capacidade"),
        )
        for key, value, reason in constraints:
            if key in limits and value > limits[key]:
                result["violations"].append(reason)
        if (
            "minRadiusM" in limits
            and result["radius"] is not None
            and result["radius"] < limits["minRadiusM"]
        ):
            result["violations"].append("raio indicativo")
        result["life"] = life_cost(result, econ, 1) if econ else result["capex"]
        alignments.append(result)

    feasible = [a for a in alignments if not a["violations"]]
    rows = []
    sensitivity = []
    for a in alignments:
        efficient = a in feasible and not any(
            b["life"] <= a["life"]
            and b["minutes"] <= a["minutes"]
            and (b["life"] < a["life"] or b["minutes"] < a["minutes"])
            for b in feasible
        )
        row = {
            "Traçado": a["name"],
            "Comprimento (m)": round(a["length"], 3),
            "Rampa absoluta máxima (%)": round(a["grade"], 3),
            "Raio indicativo mínimo (m)": round(a["radius"], 3)
            if a["radius"] is not None
            else None,
            "Tempo livre (min)": round(a["minutes"], 3),
            "Custo (R$)": round(a["capex"], 2),
        }
        if earth:
            row.update(
                {
                    "Corte (m³)": round(a["cut"], 3),
                    "Aterro (m³)": round(a["fill"], 3),
                    "Terraplenagem (R$)": round(a["earth_cost"], 2),
                }
            )
        if demand is not None:
            row["Volume/capacidade"] = round(a["vc"], 3)
        if econ:
            row["Custo presente (R$)"] = round(a["life"], 2)
            sensitivity.append(
                {
                    "Traçado": a["name"],
                    "Viagens anuais − variação (R$)": round(
                        life_cost(a, econ, 1 - econ["vary"]), 2
                    ),
                    "Viagens anuais nominais (R$)": round(a["life"], 2),
                    "Viagens anuais + variação (R$)": round(
                        life_cost(a, econ, 1 + econ["vary"]), 2
                    ),
                }
            )
        row.update(
            {
                "Situação": "Inviável"
                if a["violations"]
                else "Na fronteira"
                if efficient
                else "Viável dominado",
                "Limites excedidos": ", ".join(a["violations"]) or None,
            }
        )
        rows.append(row)
    best = min(feasible, key=lambda a: (a["life"], a["minutes"])) if feasible else None
    summary = (
        f"Menor custo {'presente' if econ else 'de implantação'} entre alternativas viáveis • {best['name']} • R$ {format_number(best['life'])}."
        if best
        else "Nenhum traçado respeita todos os limites declarados."
    )
    return {
        "rows": rows,
        "features": [
            {"type": "LineString", "coordinates": [p[:2] for p in a["xyz"]]}
            for a in alignments
        ],
        "alignments": [
            {"name": a["name"], "profile": a["profile"]} for a in alignments
        ],
        "sensitivity": sensitivity,
        "message": summary
        + " Geometria em plano cartesiano local. Raio pelos vértices e tempo a velocidade constante. Corte e aterro, quando informados, usam seção retangular. Critérios de projeto e condições de tráfego exigem verificação própria.",
    }
