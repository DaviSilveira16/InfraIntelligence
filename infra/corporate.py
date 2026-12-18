"""Ponte de arquivos locais para um acervo PostgreSQL/PostGIS autenticado."""

import argparse
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory

from .backup import MAX_SEALED, decrypt_payload, encrypt_payload, restore_payload
from .core import ROOT
from .server import DB
from .transfer import transfer


def install(connection):
    connection.execute((ROOT / "infra/corporate.sql").read_text(encoding="utf8"))


def publish(connection, source, pid, project, password):
    with TemporaryDirectory() as temp:
        path = Path(temp) / "project.sqlite"
        transfer(source, path, pid)
        if path.stat().st_size > MAX_SEALED:
            raise ValueError("Use um projeto de até 128 MiB no acervo.")
        archive = encrypt_payload(path.read_bytes(), password)
        with closing(sqlite3.connect(path)) as db:
            shapes = [
                shape
                for (snapshot,) in db.execute(
                    "SELECT snapshot FROM studies WHERE kind='geo' ORDER BY id"
                )
                for shape in json.loads(snapshot)["result"]["features"]
            ]
    sha = hashlib.sha256(archive).hexdigest()
    with connection.transaction():
        version = connection.execute(
            "INSERT INTO infra_archive.revisions(project,package,sha) VALUES (%s,%s,%s) RETURNING id",
            (project, archive, sha),
        ).fetchone()[0]
        if shapes:
            with connection.cursor() as cursor:
                cursor.executemany(
                    """INSERT INTO infra_archive.features(project,revision,ordinal,shape)
                    VALUES (%s,%s,%s,public.ST_SetSRID(public.ST_GeomFromGeoJSON(%s::jsonb),4326))""",
                    [
                        (project, version, i, json.dumps(shape))
                        for i, shape in enumerate(shapes, 1)
                    ],
                )
    return version


def receive(connection, project, revision, target, password):
    row = connection.execute(
        "SELECT package,sha FROM infra_archive.revisions WHERE project=%s AND id=%s",
        (project, revision),
    ).fetchone()
    if row is None:
        raise ValueError("Revisão ausente no acervo autorizado.")
    data, sha = row
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError("Cópia corporativa divergente ou grande demais.")
    restore_payload(decrypt_payload(data, password), target)


def decision(connection, project, revision, stage, reference):
    connection.execute(
        "INSERT INTO infra_archive.decisions(project,revision,stage,evidence) VALUES (%s,%s,%s,%s)",
        (project, revision, stage, reference),
    )


def main():
    import psycopg

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("install")
    send = commands.add_parser("publish")
    send.add_argument("project")
    send.add_argument("--local-project", type=int, default=1)
    get = commands.add_parser("receive")
    get.add_argument("project")
    get.add_argument("revision", type=int)
    get.add_argument("target", type=Path)
    review = commands.add_parser("decision")
    review.add_argument("project")
    review.add_argument("revision", type=int)
    review.add_argument("stage", choices=["reviewer", "approver"])
    review.add_argument("reference")
    args = parser.parse_args()
    # Parâmetros libpq vêm do serviço configurado pelo operador. A senha pode vir de passfile.
    with psycopg.connect(
        os.environ.get("INFRA_PG_DSN", ""),
        sslmode="verify-full",
        autocommit=args.action == "install",
    ) as connection:
        if args.action == "install":
            install(connection)
        elif args.action == "publish":
            print(
                publish(
                    connection,
                    DB,
                    args.local_project,
                    args.project,
                    getpass("Frase-senha do acervo: "),
                )
            )
        elif args.action == "receive":
            receive(
                connection,
                args.project,
                args.revision,
                args.target,
                getpass("Frase-senha do acervo: "),
            )
        else:
            decision(
                connection, args.project, args.revision, args.stage, args.reference
            )


if __name__ == "__main__":
    main()
