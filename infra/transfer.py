"""Transferência entre bancos locais confiáveis com remapeamento de chaves."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .backup import verify
from .core import Store, event
from .intake import Invalid
from .server import DB

# Somente relacionamentos declarados percorrem a fronteira do projeto.
CHILDREN = {
    "projects": [
        ("datasets", "project"),
        ("events", "project"),
        ("studies", "project"),
    ],
    "datasets": [("runs", "dataset"), ("jobs", "dataset")],
    "runs": [("notes", "run"), ("observations", "run")],
    "jobs": [("trials", "job")],
    "studies": [("findings", "study")],
}


def transfer(source, target, pid):
    with (
        closing(
            sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
        ) as src,
        Store(target).connect() as dst,
    ):
        src.row_factory = sqlite3.Row
        src.execute("BEGIN")
        verify(src)
        if src.execute("PRAGMA user_version").fetchone()[0] not in (2, 3, 4):
            raise Invalid("Abra o banco de origem na versão 0.2 antes de transferir.")
        dst.execute("BEGIN IMMEDIATE")
        mapping = {}
        source_tables = {
            row[0]
            for row in src.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }

        def insert(table, row):
            old = row.pop("id", None)
            if table == "jobs" and row["status"] in ("Na fila", "Executando"):
                row["status"] = "Interrompido"
            if table == "studies" and row["kind"] in (
                "external",
                "terminal",
                "qualification",
                "checkin_optimization",
                "economics",
                "rules",
                "assistant",
            ):
                snap = json.loads(row["snapshot"])
                if row["kind"] == "external":
                    params = snap["params"]
                    data = params["dataset"]
                    data["id"] = mapping[("datasets", data["id"])]
                    runs = [params["run"]] if "run" in params else params["runs"]
                    for run in runs:
                        run["id"] = mapping[("runs", run["id"])]
                if proof := snap.get("parameter_evidence"):
                    proof["sid"] = mapping[("studies", proof["sid"])]
                    proof["finding_id"] = mapping[("findings", proof["finding_id"])]
                if row["kind"] == "qualification":
                    for proof in snap["params"]["references"]:
                        proof["study"] = mapping[("studies", proof["study"])]
                if row["kind"] == "checkin_optimization":
                    data = snap["params"]["dataset"]
                    data["id"] = mapping[("datasets", data["id"])]
                    if validation := snap["params"].get("validation"):
                        validation["id"] = mapping[("studies", validation["id"])]
                if row["kind"] == "economics":
                    optimization = snap["params"]["optimization"]
                    optimization["id"] = mapping[("studies", optimization["id"])]
                if row["kind"] == "rules":
                    params = snap["params"]
                    target_ref = params["target"]
                    table_ref = (
                        "datasets" if target_ref["kind"] == "dataset" else "studies"
                    )
                    target_ref["id"] = mapping[(table_ref, target_ref["id"])]
                    if previous := params.get("previous_validation"):
                        previous["id"] = mapping[("studies", previous["id"])]
                    for rule in params["rules"]:
                        if proof := rule.get("document"):
                            proof["sid"] = mapping[("studies", proof["sid"])]
                            proof["finding_id"] = mapping[
                                ("findings", proof["finding_id"])
                            ]
                if row["kind"] == "assistant":
                    for citation in snap["params"]["sources"]:
                        citation["sid"] = mapping[("studies", citation["sid"])]
                    if calculation := snap["params"]["calculation"]:
                        calculation["id"] = mapping[("studies", calculation["id"])]
                row["snapshot"] = json.dumps(snap)
            placeholders = ",".join("?" for _ in row)
            new = dst.execute(
                f"INSERT INTO {table} VALUES("
                + ("NULL," if old is not None else "")
                + placeholders
                + ")",
                tuple(row.values()),
            ).lastrowid
            mapping[table, old] = new
            for child, fk in CHILDREN.get(table, []):
                if child not in source_tables:
                    continue
                for child_row in src.execute(
                    f"SELECT * FROM {child} WHERE {fk}=? ORDER BY rowid", (old,)
                ):
                    values = dict(child_row)
                    values[fk] = new
                    insert(child, values)
            return new

        project = src.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
        if not project:
            raise Invalid("Projeto ausente.")
        new = insert("projects", dict(project))
        for (table, _), identifier in mapping.items():
            if table == "jobs":
                config = json.loads(
                    dst.execute(
                        "SELECT config FROM jobs WHERE id=?", (identifier,)
                    ).fetchone()[0]
                )
                if optimization := config.get("optimization"):
                    optimization["id"] = mapping[("studies", optimization["id"])]
                if parent := config.get("adaptive_parent"):
                    parent["id"] = mapping[("jobs", parent["id"])]
                if config.get("optimization") or config.get("adaptive_parent"):
                    dst.execute(
                        "UPDATE jobs SET config=? WHERE id=?",
                        (json.dumps(config), identifier),
                    )
        event(
            dst,
            new,
            f"Transferência do projeto #{pid}. Eventos anteriores preservam IDs de origem.",
        )
        verify(dst)
        return new


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["export", "import"])
    parser.add_argument("file", type=Path)
    parser.add_argument("--project", type=int, default=1)
    args = parser.parse_args()
    if args.operation == "export":
        args.file.touch(exist_ok=False)
        print(transfer(DB, args.file, args.project))
    else:
        print(transfer(args.file, DB, args.project))
