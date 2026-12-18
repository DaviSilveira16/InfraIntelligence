"""Comparação de instantâneos e linhas de documentos armazenados."""

from difflib import SequenceMatcher
from itertools import islice

from .intake import Invalid


def clips(value):
    if isinstance(value, (dict, list)):
        return f"{len(value)} {'registros' if isinstance(value, list) else 'campos'}"
    if isinstance(value, str) and len(value) > 250:
        return value[:249] + "…"
    return value


def differences(old, new, prefix):
    if old == new and type(old) == type(new):
        return
    if isinstance(old, dict) and isinstance(new, dict):
        for name in sorted(old.keys() | new.keys()):
            yield from differences(old.get(name), new.get(name), f"{prefix}.{name}")
    elif (
        isinstance(old, list)
        and isinstance(new, list)
        and max(len(old), len(new)) <= 30
    ):
        for i in range(max(len(old), len(new))):
            yield from differences(
                old[i] if i < len(old) else None,
                new[i] if i < len(new) else None,
                f"{prefix}[{i + 1}]",
            )
    else:
        detailed_old = clips(old)
        detailed_new = clips(new)
        yield {
            "field": prefix,
            "previous": detailed_old,
            "current": detailed_new,
            "summary_only": detailed_old == detailed_new,
        }


def references(rows, start, end):
    return [
        {
            "item": i + 1,
            "page": rows[i]["Página"],
            "line": rows[i]["Linha"],
            "excerpt": rows[i]["Trecho"][:700],
        }
        for i in range(start, min(end, start + 12))
    ]


def compare(previous, current):
    if previous["kind"] != current["kind"]:
        raise Invalid("Compare revisões do mesmo tipo de estudo.")
    metadata = ("filename", "sha256", "source", "model", "app", "ids_hash")
    fields = list(
        islice(
            differences(
                {key: previous.get(key) for key in metadata},
                {key: current.get(key) for key in metadata},
                "Origem",
            ),
            61,
        )
    )
    config = list(
        islice(
            differences(
                previous.get("params", {}), current.get("params", {}), "Parâmetros"
            ),
            61,
        )
    )
    blocks = []
    doc_summary = None
    if current["kind"] == "document":
        a, b = (entry["result"]["rows"] for entry in (previous, current))
        matcher = SequenceMatcher(
            None,
            [" ".join(row["Trecho"].split()) for row in a],
            [" ".join(row["Trecho"].split()) for row in b],
            autojunk=False,
        )
        counts = {"inserted": 0, "removed": 0, "replaced_old": 0, "replaced_new": 0}
        total = 0
        for tag, start_a, end_a, start_b, end_b in matcher.get_opcodes():
            if tag == "equal":
                continue
            total += 1
            if tag == "insert":
                counts["inserted"] += end_b - start_b
            elif tag == "delete":
                counts["removed"] += end_a - start_a
            else:
                counts["replaced_old"] += end_a - start_a
                counts["replaced_new"] += end_b - start_b
            if len(blocks) < 40:
                blocks.append(
                    {
                        "tag": tag,
                        "previous": references(a, start_a, end_a),
                        "current": references(b, start_b, end_b),
                        "before_count": end_a - start_a,
                        "after_count": end_b - start_b,
                    }
                )
        doc_summary = {**counts, "blocks": total}
    return {
        "metadata": fields[:60],
        "params": config[:60],
        "truncated": len(fields) > 60 or len(config) > 60,
        "document": doc_summary,
        "blocks": blocks,
    }
