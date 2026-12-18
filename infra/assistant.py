"""Assistente técnico local por recuperação de evidências e resultados persistidos."""

import json
import re

from .core import digest, integer, label
from .documents import matrix, original
from .intake import Invalid

STOPWORDS = frozenset(
    [
        "a",
        "o",
        "e",
        "de",
        "da",
        "do",
        "das",
        "dos",
        "em",
        "no",
        "na",
        "nos",
        "nas",
        "um",
        "uma",
        "uns",
        "umas",
        "para",
        "por",
        "com",
        "sem",
        "se",
        "que",
        "qual",
        "quais",
        "como",
        "quando",
        "onde",
        "porque",
        "é",
        "são",
        "seria",
        "pode",
        "posso",
        "quero",
        "gostaria",
        "sobre",
        "faça",
        "me",
        "dizer",
        "informe",
        "explique",
        "quanto",
        "qualis",
    ]
)


def prepare(store, pid, params):
    from .studies import read

    if set(params) - {"query", "discipline", "calculation_study", "accepted_only"}:
        raise Invalid("Parâmetro desconhecido do assistente.")
    query = label(params.get("query"), 240)
    discipline = params.get("discipline", "")
    if discipline:
        discipline = label(discipline)
    accepted_only = params.get("accepted_only", False)
    if type(accepted_only) is not bool:
        raise Invalid("Selecione o escopo de evidências.")
    terms = list(
        dict.fromkeys(
            word
            for word in re.findall(r"\w+", query.casefold())
            if len(word) > 1 and word not in STOPWORDS
        )
    )[:15]
    matches = (
        matrix(
            store,
            pid,
            " ".join(terms),
            discipline,
            "accepted" if accepted_only else "all",
            limit=12,
            any_terms=True,
        )["rows"]
        if terms
        else []
    )
    verified = {}
    sources = []
    for row in matches:
        sid = row["sid"]
        if sid not in verified:
            raw, _ = original(store, pid, sid)
            verified[sid] = digest(raw)
        if verified[sid] != row["sha256"]:
            raise Invalid("O documento recuperado diverge do hash de origem.")
        sources.append(
            {
                key: row[key]
                for key in (
                    "sid",
                    "title",
                    "filename",
                    "sha256",
                    "discipline",
                    "item",
                    "page",
                    "line",
                    "excerpt",
                    "candidate",
                    "decision",
                    "author",
                )
            }
        )
    context = None
    if params.get("calculation_study") is not None:
        entry = read(store, pid, integer(params["calculation_study"], 2**31))
        if entry["kind"] in ("document", "assistant"):
            raise Invalid("Selecione um estudo computacional como contexto.")
        result = entry["result"]
        context = {
            "id": entry["id"],
            "title": entry["title"],
            "model": entry["model"],
            "sha256": entry["sha256"],
            "result_sha256": digest(
                json.dumps(
                    result, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                ).encode("utf8")
            ),
            "message": result["message"],
            "rows": result["rows"][:12],
            "total_rows": len(result["rows"]),
            "formulation": result.get("details", {})
            if entry["kind"] == "checkin_optimization"
            else None,
        }
    return {
        "query": query,
        "terms": terms,
        "discipline": discipline,
        "accepted_only": accepted_only,
        "sources": sources,
        "calculation": context,
    }


def answer(params):
    sources, context = params["sources"], params["calculation"]
    accepted = sum(r["decision"] == "Aceitar evidência" for r in sources)
    if accepted:
        message = f"Foram recuperados {accepted} trechos com evidência aceita. Confira se o conteúdo citado é suficiente e aplicável à pergunta."
        status = "evidence_found"
    elif sources:
        message = "Não foi possível concluir com evidência aceita. Os trechos recuperados são candidatos à revisão."
        status = "insufficient_evidence"
    else:
        message = "Não foi possível concluir documentalmente: nenhum trecho relevante foi recuperado para os termos pesquisados."
        status = "insufficient_evidence"
    sections = []
    if context:
        message += " Contexto computacional selecionado: " + context["message"]
        if context["rows"]:
            sections.append(
                {
                    "title": "Resultados do estudo vinculado",
                    "message": f"{context['title']} · {context['model']} · {len(context['rows'])} de {context['total_rows']} linhas do resultado original. SHA-256 {context['result_sha256']}",
                    "rows": context["rows"],
                }
            )
        if context["formulation"]:
            sections.append(context["formulation"])
    return {
        "assistant": {
            "version": "evidence-assistant/1",
            "status": status,
            "accepted_count": accepted,
            "retrieved_count": len(sources),
        },
        "message": message,
        "rows": [
            {
                "Documento": s["filename"],
                "Página": s["page"],
                "Linha": s["line"],
                "Trecho": s["excerpt"],
                "Tipo": s["candidate"],
                "Decisão": s["decision"],
                "SHA-256": s["sha256"],
            }
            for s in sources
        ],
        "sections": sections,
        "details": {
            "title": "Consulta e limites",
            "message": "Recuperação lexical local, trechos literais e resumo computacional registrado. Conteúdo documental é tratado como evidência. A aplicabilidade de requisitos e as conclusões técnicas precisam de conferência humana.",
            "rows": [
                {
                    "Pergunta": params["query"],
                    "Termos pesquisados": " / ".join(params["terms"]),
                    "Escopo": params["discipline"] or "Todas as disciplinas",
                    "Evidências aceitas": accepted,
                }
            ],
        },
    }
