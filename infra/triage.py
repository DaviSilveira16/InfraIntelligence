"""Triagem local opcional pelo vizinho mais próximo em vetores TF-IDF."""

import re
from collections import Counter
from math import log, sqrt

from .intake import Invalid


def rank(rows, limit):
    if not rows or len(rows) > limit or sum(len(r["excerpt"]) for r in rows) > 300000:
        raise Invalid(
            "Use uma disciplina com até 300 mil caracteres dentro da cota de trechos informada."
        )

    def words(text):
        return Counter(
            t
            for t in re.findall(r"[^\W\d_]+", text.casefold())
            if len(t) >= 3
            and t
            not in {
                "para",
                "deve",
                "como",
                "com",
                "por",
                "que",
                "dos",
                "das",
                "uma",
                "deverá",
            }
        )

    counts = [words(r["excerpt"]) for r in rows]
    freq = Counter(term for group in counts for term in group)

    def vector(group):
        values = {
            t: (1 + log(n)) * (1 + log((len(rows) + 1) / (1 + freq[t])))
            for t, n in group.items()
        }
        size = sqrt(sum(v * v for v in values.values()))
        return {t: v / size for t, v in values.items()}

    vectors = list(map(vector, counts))
    accepted = [i for i, r in enumerate(rows) if r["decision"] == "Aceitar evidência"]
    pending = [
        i
        for i, r in enumerate(rows)
        if r["decision"] in ("Pendente", "Solicitar correção")
    ]
    if len(accepted) * len(pending) > 50000:
        raise Invalid("O limite de 50 mil pares foi excedido. Restrinja a disciplina.")
    result = []
    for i in pending:
        scores = [
            (sum(v * vectors[j].get(t, 0) for t, v in vectors[i].items()), j)
            for j in accepted
        ]
        if not scores:
            break
        score, j = max(scores)
        if score < 0.35:
            continue
        a, b = rows[i], rows[j]
        if a["tokens"] and b["tokens"] and a["tokens"] != b["tokens"]:
            reason = "Possível divergência de parâmetros"
        elif not a["tokens"] and b["tokens"]:
            reason = "Confira a ausência de parâmetro"
        else:
            reason = "Termos em comum"
        result.append(
            {
                "pending": a,
                "reference": b,
                "score": round(min(score, 1), 4),
                "reason": reason,
            }
        )
    result.sort(key=lambda r: -r["score"])
    return {
        "pairs": result[:20],
        "count": len(rows),
        "comparisons": len(accepted) * len(pending),
        "method": "tfidf-cosine/1",
    }
