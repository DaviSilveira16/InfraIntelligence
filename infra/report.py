"""Relatórios autônomos baseados apenas em instantâneos persistidos."""

import json
from html import escape


def number(value):
    return f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def dossier(state):
    return {
        k: state[k] for k in ("project", "dataset", "runs", "best", "frontier", "notes")
    }


def render(state):
    project, data, runs = state["project"], state["dataset"], state["runs"]
    chosen = next((r for r in runs if r["id"] == state["best"]), None)
    conclusion = (
        f"{escape(chosen['name'])} tem o menor custo entre os cenários calculados que atendem ao limite."
        if chosen
        else "Nenhum dos cenários calculados atende ao limite de espera."
    )
    lines = []
    for r in runs:
        y = r["result"]
        lines.append(f"""<tr><td>#{r["id"]} {escape(r["name"])}</td><td>{r["desks"]}</td>
        <td>{number(y["mean"] / 60)}</td><td>{y["p95"]}</td><td>{y["maximum"]}</td>
        <td>{number(100 * y["utilization"])}</td><td>{number(y["cost"] / 100)}</td>
        <td>{"Atende" if y["feasible"] else "+" + str(y["violation"]) + " s"}</td></tr>""")
    details = escape(json.dumps(dossier(state), ensure_ascii=False, indent=2))
    time_anchor = data.get("time_anchor")
    clock = ""
    if time_anchor:
        clock = f"<p>Início da janela no fuso informado: {escape(time_anchor['original'])}. Equivalente UTC: {escape(time_anchor['utc'])}.</p>"
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
    <title>InfraIntelligence • {escape(project["name"])}</title>
    <style>body{{font:15px/1.55 Segoe UI,sans-serif;color:#182d42;max-width:1000px;margin:5% auto;padding:16px}}
    h2,b{{color:#00786d}}table{{border-collapse:collapse;width:100%;text-align:right}}
    td,th{{padding:9px;border-bottom:1px solid #ccdadd}}td:first-child,th:first-child{{text-align:left}}
    pre,p{{overflow-wrap:anywhere;white-space:pre-wrap}}pre{{font-size:11px}}@media print{{pre{{page-break-before:always}}}}</style>
    <body><b>InfraIntelligence • Aeroportos / Check-in</b><h1>{escape(project["name"])}</h1>
    <p>Projeto #{project["id"]} • {escape(project["client"])} • Preparação por {escape(project["author"])}</p>
    <p>Modelo demonstrativo • {"Dados sintéticos" if data["synthetic"] else "Base importada"} • Registros externos declarados localmente, sujeitos à conferência de autoria.</p>
    <h2>Estudo de {data["count"]} passageiros</h2><p>{conclusion}</p>
    <table><thead><tr><th>Cenário</th><th>Balcões</th><th>Média (min)</th><th>P95 (s)</th>
    <th>Máx. (s)</th><th>Uso (%)</th><th>R$</th><th>Limite</th></tr></thead><tbody>{"".join(lines)}</tbody></table>
    <h2>Hipóteses e cálculo</h2><p>Limite de {data["limit"]} min para o P95. Tarifa hipotética de
    R$ {number(data["rate"] / 100)} por balcão-hora. A espera é o intervalo entre chegada e início de serviço.
    O P95 é o valor na posição ⌈0,95 n⌉ da lista ordenada. Custo = tarifa × balcões × horas até o fim da operação.</p>
    <ul>{"".join("<li>" + escape(x) + "</li>" for x in runs[0]["assumptions"])}</ul>
    <h2>Origem e qualidade</h2><p>Base #{data["id"]} • {escape(data["filename"])} • {data["at"]}<br>
    {escape(data["origin"])} • {escape(data["license"])}<br>SHA-256 {data["sha256"]}</p>
    <p>{escape(" ".join(data["warnings"]))}</p>{clock}
    <h2>Revisões e decisões</h2><ul>{"".join("<li>" + escape(r["name"]) + " • " + escape(r["status"]) + " " + escape(" / ".join(a["signer"] + " • " + a["reference"] for a in r.get("records", []))) + "</li>" for r in runs)}</ul>
    <h2>Registro das execuções</h2><p>Séries por chegada em 16 intervalos de 15 min desde 06h local. null indica ausência de chegadas.
    A fronteira compara custo e P95 entre opções viáveis. Os identificadores referem-se a esta base.</p>
    <pre>{details}</pre></body></html>"""
