"""Relatório HTML local baseado no instantâneo de um estudo."""

from html import escape

from .report import number


def cell(value):
    if value is None:
        return "—"
    if type(value) is bool:
        return "Sim" if value else "Não"
    if type(value) is float:
        return number(value)
    return escape(str(value))


def table(rows):
    if not rows:
        return "<p>O estudo não produziu linhas de resultado.</p>"
    fields = list(dict.fromkeys(field for row in rows for field in row))
    columns = "".join(f"<th scope='col'>{escape(field)}</th>" for field in fields)
    body = "".join(
        "<tr>"
        + "".join(f"<td>{cell(row.get(field))}</td>" for field in fields)
        + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{columns}</tr></thead><tbody>{body}</tbody></table>"


def render(project, entry):
    result = entry["result"]
    title = escape(entry["title"])
    proof = entry.get("parameter_evidence")
    references = ""
    if entry["kind"] == "checkin_optimization":
        data = entry["params"]["dataset"]
        references = (
            f"<h2>Base de passageiros</h2><p>Base #{cell(data['id'])} · "
            f"{cell(data['count'])} passageiros · "
            f"{'Dados sintéticos' if data['synthetic'] else 'Base importada'} · "
            f"{cell(data['origin'])}<br>SHA-256 {cell(data['sha256'])}<br>"
            f"SHA-256 normalizado {cell(data['normalized_sha256'])}</p>"
        )
        if validation := entry["params"].get("validation"):
            references += f"<p>Validação vinculada #{cell(validation['id'])} · {cell(validation['divergences'])} regras divergentes · {cell(validation['human_review'])} em revisão humana · SHA-256 {cell(validation['sha256'])}</p>"
    if entry["kind"] == "economics":
        source = entry["params"]["optimization"]
        references = (
            f"<h2>Alternativas de engenharia vinculadas</h2><p>Estudo #{cell(source['id'])} · {cell(source['model'])}<br>"
            f"SHA-256 do estudo {cell(source['sha256'])}<br>"
            f"SHA-256 do resultado {cell(source['result_sha256'])}<br>"
            f"SHA-256 da base de passageiros {cell(source['dataset_sha256'])}</p>"
        )
    if entry["kind"] == "rules":
        target = entry["params"]["target"]
        references = f"<h2>Origem da validação</h2><p>{cell(target['kind'])} #{cell(target['id'])} · {cell(target['model'])}<br>SHA-256 {cell(target['sha256'])}<br>SHA-256 dos registros {cell(target['rows_sha256'])}</p>"
        if previous := entry["params"].get("previous_validation"):
            references += f"<p>Validação anterior #{cell(previous['id'])} · {cell(previous['sha256'])}</p>"
        for rule in entry["params"]["rules"]:
            if proof := rule.get("document"):
                excerpt = proof["excerpt"]
                references += f"<p>Regra {cell(rule['id'])} · {cell(proof['filename'])} · página {cell(excerpt['Página'])}, linha {cell(excerpt['Linha'])} · SHA-256 {cell(proof['sha256'])}</p><blockquote>{cell(excerpt['Trecho'])}</blockquote>"
    if proof:
        line = proof["excerpt"]
        references = (
            f"<h2>Referência do parâmetro</h2><p>{cell(proof['stage_name'])} · "
            f"{cell(proof['parameter'])} · {cell(proof['seconds'])} s.</p><p>"
            f"{cell(proof['filename'])}, página {cell(line['Página'])}, linha {cell(line['Linha'])}."
            f" Revisão de {cell(proof['checked_by'])}. Confirmação por {cell(proof['confirmed_by'])}.</p>"
            f"<blockquote>{cell(line['Trecho'])}</blockquote><p>SHA-256 {cell(proof['sha256'])}</p>"
        )
    findings = [
        {
            "Item": f["item"],
            "Data (UTC)": f["created"],
            "Responsável": f["author"],
            "Decisão": f["decision"],
            "Justificativa": f["reason"],
        }
        for f in entry["findings"]
    ]
    reviews = (
        table(findings) if findings else "<p>Aguardando revisão do responsável.</p>"
    )
    checks = (
        f"<h2>Verificações do modelo</h2>{table(result['checks'])}"
        if result.get("checks")
        else ""
    )
    profile = result.get("profile")
    if profile:
        checks += f"<h2>Balanço por período</h2><p>{cell(profile['message'])}</p>{table(profile['rows'])}"
    if details := result.get("details"):
        checks += f"<h2>{cell(details['title'])}</h2><p>{cell(details['message'])}</p>{table(details['rows'])}"
    for section in result.get("sections", []):
        checks += f"<h2>{cell(section['title'])}</h2><p>{cell(section['message'])}</p>{table(section['rows'])}"
    if sensitivity := result.get("sensitivity"):
        checks += "<h2>Sensibilidade à demanda anual</h2>" + table(sensitivity)
    apron = result.get("apron")
    if apron:
        checks += "<h2>Reservas de circulação</h2>" + table(
            [
                {
                    "Voo": move["flight"],
                    "Recurso": slot["resource"],
                    "Início (s)": slot["start"],
                    "Liberação (s)": slot["end"],
                }
                for move in apron["movements"]
                for slot in move["reservations"]
            ]
        )
    return f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{title} · InfraIntelligence</title>
<style>
body{{font:15px/1.55 system-ui,sans-serif;color:#172b3a;max-width:1100px;padding:24px;margin:3% auto}}
header,h2{{border-bottom:1px solid #cedbe2}}.state{{color:#724b1b}}p,td{{overflow-wrap:anywhere}}
table{{border-collapse:collapse;width:100%;font-size:.85rem}}td,th{{text-align:left;padding:.5em;border-bottom:1px solid #cedbe2}}
th{{background:#f1f6f8;vertical-align:bottom}}blockquote{{border-inline-start:3px solid #258776;margin:1em 0;padding:.5em 1em}}
@media print{{tr{{break-inside:avoid}}body{{padding:0}}}}
</style>
<body><header><div>InfraIntelligence · Estudo #{cell(entry["id"])}</div><h1>{title}</h1>
<p class="state">Rascunho para revisão técnica</p><p>Projeto #{cell(project["id"])} · {cell(project["name"])} · {cell(project["client"])}</p></header>
<h2>Proveniência</h2><p>{cell(entry["filename"])} · {cell(entry["source"])}<br>
Preparação por {cell(entry["author"])} · {cell(entry["created"])}<br>
Modelo {cell(entry["model"])} · App {cell(entry["app"])} · SHA-256 {cell(entry["sha256"])}</p>
<h2>Hipóteses e interpretação do cálculo</h2><p>{cell(result["message"])}</p>
<h2>Resultados registrados</h2>{table(result["rows"])}{checks}
{references}<h2>Revisões humanas</h2>{reviews}
<p>Consulte o dossiê JSON do estudo para os parâmetros completos e valores com precisão original.</p></body></html>"""
