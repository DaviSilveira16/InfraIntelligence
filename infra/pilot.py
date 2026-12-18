"""Apuração de uma rodada pareada com dados fictícios identificados."""

from statistics import fmean

from .core import label
from .intake import Invalid
from .lab import number

PHASES = ("preparation", "comparison", "review", "rework")


def session(record):
    raw = record["seconds"]
    if not isinstance(raw, dict) or set(raw) != set(PHASES):
        raise Invalid(
            "Separe preparação, comparação, revisão e retrabalho em segundos."
        )
    times = {key: number(raw[key], 0, 86400) for key in PHASES}
    verified = record["reproduced"]
    if type(verified) is not bool:
        raise Invalid("Informe se o resultado foi reproduzido com um valor booleano.")
    count = {
        key: number(record[key], 0, 10000)
        for key in ("alternatives", "true_findings", "false_alerts", "missed")
    }
    if any(int(value) != value for value in count.values()):
        raise Invalid("As contagens da sessão devem ser inteiras.")
    return times, count, verified, number(record["computed_cost"], 0, 1e12)


def summarize(params):
    if params.get("synthetic") is not True:
        raise Invalid("Esta rodada de ensaio exige sessões fictícias declaradas.")
    reference = number(params["reference_cost"], 0, 1e12)
    truth = number(params["planted_findings"], 0, 10000)
    if int(truth) != truth:
        raise Invalid("A quantidade de inconsistências de referência deve ser inteira.")
    case = label(params["case"], 80)
    trials = params["pairs"]
    if not isinstance(trials, list) or not 2 <= len(trials) <= 100:
        raise Invalid("Informe de 2 a 100 pares fictícios.")
    seen = set()
    rows = []
    orders = set()
    by_tool = {"Baseline": [], "InfraIntelligence": []}
    for pair in trials:
        participant = label(pair["participant"], 40)
        first = pair["first"]
        if participant.casefold() in seen or first not in by_tool:
            raise Invalid(
                "Use identificadores distintos e indique a ordem de aplicação."
            )
        seen.add(participant.casefold())
        orders.add(first)
        baseline, app = (session(pair[k]) for k in ("baseline", "app"))
        if any(
            item[1]["true_findings"] + item[1]["missed"] != truth
            for item in (baseline, app)
        ):
            raise Invalid(
                "Inconsistências encontradas e omitidas devem conferir com a quantidade de referência."
            )
        total_before = sum(baseline[0].values())
        total_after = sum(app[0].values())
        rows.append(
            {
                "Participante fictício": participant,
                "Primeira ferramenta": first,
                "Preparação inicial (s)": baseline[0]["preparation"],
                "Preparação com app (s)": app[0]["preparation"],
                "Comparação inicial (s)": baseline[0]["comparison"],
                "Comparação com app (s)": app[0]["comparison"],
                "Tempo total inicial (s)": total_before,
                "Tempo total com app (s)": total_after,
                "Diferença calculada (h)": round(
                    (total_before - total_after) / 3600, 5
                ),
            }
        )
        by_tool["Baseline"].append(baseline)
        by_tool["InfraIntelligence"].append(app)
    if len(orders) < 2:
        raise Invalid("Inclua as duas ordens de aplicação no ensaio pareado.")
    summary = []
    for name, results in by_tool.items():
        summary.append(
            {
                "Ferramenta": name,
                "Alternativas médias": fmean(row[1]["alternatives"] for row in results),
                "Inconsistências detectadas": sum(
                    row[1]["true_findings"] for row in results
                ),
                "Falsos alertas": sum(row[1]["false_alerts"] for row in results),
                "Omissões": sum(row[1]["missed"] for row in results),
                "Resultados reproduzidos": sum(row[2] for row in results),
                "Diferença média ao custo de referência (R$)": round(
                    fmean(row[3] - reference for row in results), 2
                ),
            }
        )
    return {
        "rows": rows,
        "details": {
            "title": "Qualidade das sessões pareadas",
            "message": case,
            "rows": summary,
        },
        "message": "Reprodução fictícia do protocolo pareado. As diferenças de tempo foram calculadas sobre valores simulados e não demonstram economia observada.",
    }
