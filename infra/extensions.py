"""Estudos comparáveis e indicadores definidos por parâmetros."""

from .core import integer, label
from .domains.routes import route
from .intake import Invalid
from .lab import metrics, number

__all__ = ["benchmark", "calibrate", "indicator", "route"]


def calibrate(params):
    x, y = params["predicted"], params["observed"]
    split = integer(params["train"], len(x) - 1)
    if len(x) != len(y):
        raise Invalid("Informe séries de mesma extensão.")
    metrics(y, x)
    norm = sum(p * p for p in x[:split])
    if norm <= 0:
        raise Invalid("Previsões de treinamento sem variação acima de zero.")
    scale = sum(p * a for p, a in zip(x[:split], y[:split])) / norm
    rows = []
    for name, values in [
        ("Original", x[split:]),
        ("Com ajuste", [v * scale for v in x[split:]]),
    ]:
        s = metrics(y[split:], values)
        rows.append(
            {
                "Validação": name,
                "MAE (s)": s["mae"],
                "RMSE (s)": s["rmse"],
                "MAPE (%)": s["mape"],
                "Zeros excluídos": s["excluded"],
            }
        )
    return {
        "rows": rows,
        "message": f"Fator multiplicativo {scale:.6f} estimado por mínimos quadrados nos primeiros {split} pares. Erros nos {len(x) - split} pares seguintes.",
    }


def benchmark(state, other):
    a, b = state["dataset"], other["dataset"]
    fields = ("schema", "sha256", "mapping", "limit", "rate", "units")
    if (
        not a
        or not b
        or state["project"]["id"] == other["project"]["id"]
        or any(a.get(k) != b.get(k) for k in fields)
    ):
        raise Invalid(
            "Escolha outro projeto com arquivo, mapeamento, unidades, tarifa e limite idênticos."
        )
    rows = []
    for run in state["runs"]:
        peer = next((t for t in other["runs"] if t["desks"] == run["desks"]), None)
        if not peer:
            continue
        if any(peer[k] != run[k] for k in ("model", "algorithm", "assumptions")):
            raise Invalid("Modelos ou hipóteses diferentes.")
        rows.append(
            {
                "Balcões": run["desks"],
                "P95 local (s)": run["result"]["p95"],
                "P95 comparado (s)": peer["result"]["p95"],
                "Δ custo (R$)": (peer["result"]["cost"] - run["result"]["cost"]) / 100,
            }
        )
    if not rows:
        raise Invalid("Os projetos precisam de pelo menos uma equipe em comum.")
    return {
        "rows": rows,
        "message": f"Base #{a['id']} comparada à base #{b['id']} do projeto {other['project']['name']}. SHA-256 {a['sha256']}",
    }


def indicator(state, params):
    if not state["runs"]:
        raise Invalid("Calcule um cenário na base selecionada.")
    name = label(params["name"], 50)
    threshold = number(params["threshold"])
    numerator = params["numerator"]
    denominator = params["denominator"]
    units = {"p95": "s", "mean": "s", "maximum": "s", "cost": "R$", "end": "s"}
    divisor = {"desks": "balcão", "passengers": "passageiro", "one": "1"}
    if numerator not in units or denominator not in divisor:
        raise Invalid("Selecione uma métrica e um divisor válidos.")
    key = f"{name} ({units[numerator]}/{divisor[denominator]})"
    rows = []
    for run in state["runs"]:
        result = run["result"]
        top = result[numerator] / (100 if numerator == "cost" else 1)
        bottom = {"desks": run["desks"], "passengers": result["passengers"], "one": 1}[
            denominator
        ]
        rows.append(
            {
                "Cenário": run["name"],
                "Balcões": run["desks"],
                key: top / bottom,
                "Dentro da meta": top / bottom <= threshold,
            }
        )
    return {
        "rows": rows,
        "message": f"Base #{state['dataset']['id']} • meta do indicador ≤ {threshold} • SHA-256 {state['dataset']['sha256']}",
    }
