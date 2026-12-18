"""Comparação de grades em recursos ferroviários discretos."""

from collections import defaultdict
from dataclasses import dataclass

from ..core import integer, label
from ..intake import Invalid

HORIZON = 86400


@dataclass(frozen=True)
class Use:
    train: str
    start: int
    end: int


def seconds(value, limit, field):
    if type(value) is not int or not 0 <= value <= limit:
        raise Invalid(f"Informe {field} de 0 a {limit} segundos inteiros.")
    return value


def index(items, limit, field, name="id"):
    if not isinstance(items, list) or not 1 <= len(items) <= limit:
        raise Invalid(f"Informe de 1 a {limit} registros em {field}.")
    result = {label(item[name], 48): item for item in items}
    if len(result) != len(items):
        raise Invalid(f"Use identificadores distintos em {field}.")
    return result


def prepare(data):
    nodes = {
        key: integer(row["platforms"], 12)
        for key, row in index(data["stations"], 40, "stations").items()
    }
    sections = {}
    for key, row in index(data["sections"], 60, "sections").items():
        a, b = label(row["from"], 48), label(row["to"], 48)
        tracks = integer(row["tracks"], 2)
        if a == b or a not in nodes or b not in nodes:
            raise Invalid("Todas as seções precisam de estações distintas na rede.")
        sections[key] = (
            a,
            b,
            tracks,
            integer(row["running_s"], 3600),
            seconds(row["release_s"], 1800, "liberação"),
        )
    return nodes, sections


def slots(trains, sections, shifts):
    resources = defaultdict(list)
    rows = []
    for key, train in trains.items():
        delay = seconds(shifts.get(key, 0), 3600, "atraso adicional")
        start = seconds(train["departure_s"], HORIZON, "partida")
        now = start + delay
        node = label(train["from"], 48)
        steps = train["path"]
        if not isinstance(steps, list) or not 1 <= len(steps) <= 30:
            raise Invalid("Use de 1 a 30 trechos em cada caminho.")
        for row in steps:
            name = label(row["section"], 48)
            if name not in sections or node not in sections[name][:2]:
                raise Invalid(f"Seção ausente ou caminho interrompido no trem {key}.")
            a, b, tracks, running, release = sections[name]
            endpoint = b if node == a else a
            direction = (
                node + " → " + endpoint if tracks == 2 else "sentidos compartilhados"
            )
            resources[("Seção", name, direction)].append(
                Use(key, now, now + running + release)
            )
            now += running
            stop = seconds(row.get("dwell_s", 0), 3600, "parada")
            if stop:
                resources[("Plataforma", endpoint, "")].append(
                    Use(key, now, now + stop)
                )
            now += stop
            node = endpoint
        early = seconds(
            train.get("arrival_target_s", HORIZON), HORIZON, "meta de conclusão"
        )
        if now > HORIZON:
            raise Invalid("Os movimentos devem caber na janela de 24 h.")
        rows.append(
            {
                "Trem": key,
                "Partida (s)": start + delay,
                "Fim do percurso (s)": now,
                "Atraso adicional (s)": delay,
                "Excesso sobre a meta (s)": max(0, now - early),
            }
        )
    return rows, resources


def occupancy(uses, limit):
    # Processar liberações antes de admissões simultâneas.
    timeline = defaultdict(list)
    for use in uses:
        timeline[use.start].append((1, use.train))
        timeline[use.end].append((-1, use.train))
    moments = sorted(timeline)
    active = defaultdict(int)
    blocks = []
    for i, time in enumerate(moments[:-1]):
        for direction, train in sorted(timeline[time]):
            active[train] += direction
            if not active[train]:
                del active[train]
        if sum(active.values()) > limit:
            names = tuple(sorted(active))
            end = moments[i + 1]
            if blocks and blocks[-1][1] == time and blocks[-1][2] == names:
                blocks[-1] = (blocks[-1][0], end, names)
            else:
                blocks.append((time, end, names))
    return blocks


def compare(data):
    nodes, sections = prepare(data)
    trains = index(data["trains"], 32, "trains")
    plans = index(data["plans"], 16, "plans", "name")
    summary = []
    cases = {}
    for name, plan in plans.items():
        shifts = plan["shifts_s"]
        if not isinstance(shifts, dict) or set(shifts) - trains.keys():
            raise Invalid("A grade contém ajuste para um trem desconhecido.")
        scheduled, uses = slots(trains, sections, shifts)
        conflicts = []
        for (kind, resource, direction), intervals in uses.items():
            simultaneous = nodes[resource] if kind == "Plataforma" else 1
            for left, right, trains_in_conflict in occupancy(intervals, simultaneous):
                conflicts.append(
                    {
                        "Tipo": kind,
                        "Recurso": resource,
                        "Sentido": direction or None,
                        "Início (s)": left,
                        "Fim (s)": right,
                        "Trens": ", ".join(trains_in_conflict),
                    }
                )
        delay = sum(row["Atraso adicional (s)"] for row in scheduled)
        late = sum(row["Excesso sobre a meta (s)"] > 0 for row in scheduled)
        eligible = not conflicts and late == 0
        summary.append(
            {
                "Grade": name,
                "Conflitos de ocupação": len(conflicts),
                "Trens fora da meta": late,
                "Atraso total (trem·s)": delay,
                "Dentro dos critérios": eligible,
            }
        )
        cases[name] = (scheduled, conflicts)
    viable = [row for row in summary if row["Dentro dos critérios"]]
    best = (
        min(viable, key=lambda row: row["Atraso total (trem·s)"])["Grade"]
        if viable
        else None
    )
    focus = best or summary[0]["Grade"]
    scheduled, _ = cases[focus]
    return {
        "rows": summary,
        "checks": [
            {"Grade": name, **conflict}
            for name, (_, conflicts) in cases.items()
            for conflict in conflicts
        ],
        "selected": best,
        "details": {
            "title": "Percursos e horários da grade de referência",
            "message": focus,
            "rows": scheduled,
        },
        "message": (
            f"Menor atraso total entre as grades que respeitam os critérios • {best}."
            if best
            else "Nenhuma grade respeita simultaneamente a ocupação e as metas de horário."
        )
        + " Tempos de percurso, parada e liberação são informados pelo usuário. A via dupla reserva uma via por sentido. A análise usa seções agregadas e não representa sinalização ou condução operacional.",
    }
