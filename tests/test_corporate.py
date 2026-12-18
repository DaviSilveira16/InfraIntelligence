"""Ensaio opcional com um PostgreSQL/PostGIS descartável."""

import base64
import os
import secrets
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from infra import corporate, studies
from infra.core import ROOT, Store


@unittest.skipUnless(
    os.environ.get("INFRA_TEST_PG"),
    "Configure PostgreSQL/PostGIS de teste descartável.",
)
class Corporate(unittest.TestCase):
    def test_project_roundtrip_and_permissions(self):
        import psycopg
        from psycopg import sql

        dsn = os.environ["INFRA_TEST_PG"]
        phrase = "frase ficticia do acervo"
        a, b = uuid4(), uuid4()
        accounts = {
            role: secrets.token_urlsafe(20)
            for role in ("editor", "reviewer", "approver", "reader", "peer")
        }
        with psycopg.connect(dsn, autocommit=True) as admin:
            self.assertTrue(
                admin.execute(
                    "SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()"
                ).fetchone()[0]
            )
            corporate.install(admin)
            for pid, name in [(a, "Exemplo A"), (b, "Exemplo B")]:
                admin.execute(
                    "INSERT INTO infra_archive.projects VALUES(%s,%s,%s)",
                    (pid, name, "Área sintética"),
                )
            for role, password in accounts.items():
                user = "infra_demo_" + role
                admin.execute(
                    sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                        sql.Identifier(user), sql.Literal(password)
                    )
                )
                admin.execute(
                    sql.SQL("GRANT infra_workspace TO {}").format(sql.Identifier(user))
                )
                admin.execute(
                    "INSERT INTO infra_archive.memberships VALUES (%s,%s,%s)",
                    (
                        b if role == "reader" else a,
                        user,
                        "reader" if role == "peer" else role,
                    ),
                )

        def login(role):
            return psycopg.connect(
                dsn, user="infra_demo_" + role, password=accounts[role], autocommit=True
            )

        with self.assertRaises(psycopg.OperationalError):
            psycopg.connect(dsn, user="infra_demo_editor", password="incorreta")
        with tempfile.TemporaryDirectory() as temp:
            source = Store(Path(temp) / "source.sqlite")
            source.seed()
            geo = (ROOT / "examples/camadas.geojson").read_bytes()
            studies.add(
                source,
                1,
                {
                    "kind": "geo",
                    "title": "Camadas de ensaio",
                    "source": "Dados sintéticos",
                    "file": base64.b64encode(geo),
                    "filename": "modelo.geojson",
                    "discipline": "BIM e GIS",
                },
            )
            with login("editor") as editor:
                revision = corporate.publish(editor, source.path, 1, a, phrase)
                encrypted = editor.execute(
                    "SELECT package FROM infra_archive.revisions"
                ).fetchone()[0]
                self.assertFalse(encrypted.startswith(b"SQLite format 3"))
                self.assertNotIn(b"Terminal Norte", encrypted)
                self.assertEqual(
                    editor.execute(
                        "SELECT count(*),min(ST_SRID(shape)) FROM infra_archive.features"
                    ).fetchone(),
                    (3, 4326),
                )
                self.assertEqual(
                    editor.execute(
                        "SELECT count(*) FROM infra_archive.projects"
                    ).fetchone()[0],
                    1,
                )
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    corporate.publish(editor, source.path, 1, b, phrase)
                target = Path(temp) / "restored.sqlite"
                with self.assertRaises(ValueError):
                    corporate.receive(
                        editor, a, revision, target, "frase incorreta de ensaio"
                    )
                self.assertFalse(target.exists())
                corporate.receive(editor, a, revision, target, phrase)
                restored = Store(target)
                self.assertEqual(
                    restored.state(1)["dataset"]["sha256"],
                    source.state(1)["dataset"]["sha256"],
                )
                self.assertEqual(
                    [r["key"] for r in restored.state(1)["runs"]],
                    [r["key"] for r in source.state(1)["runs"]],
                )
                for database in (source.path, restored.path):
                    with closing(sqlite3.connect(database)) as db:
                        self.assertEqual(
                            db.execute("SELECT original FROM studies").fetchone()[0],
                            geo,
                        )
            with login("reader") as outsider:
                self.assertEqual(
                    outsider.execute(
                        "SELECT count(*) FROM infra_archive.revisions"
                    ).fetchone()[0],
                    0,
                )
                self.assertEqual(
                    outsider.execute(
                        "SELECT count(*) FROM infra_archive.features"
                    ).fetchone()[0],
                    0,
                )
            with login("peer") as reader:
                self.assertEqual(
                    reader.execute(
                        "SELECT count(*) FROM infra_archive.revisions"
                    ).fetchone()[0],
                    1,
                )
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    corporate.publish(reader, source.path, 1, a, phrase)
            with login("approver") as approver:
                with self.assertRaises(psycopg.errors.CheckViolation):
                    corporate.decision(
                        approver, a, revision, "approver", "Protocolo anterior inválido"
                    )
                with login("reviewer") as reviewer:
                    corporate.decision(
                        reviewer, a, revision, "reviewer", "Revisão fictícia 1"
                    )
                    with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                        reviewer.execute(
                            "UPDATE infra_archive.events SET event='apagado'"
                        )
                corporate.decision(
                    approver, a, revision, "approver", "Aceite fictício 1"
                )
                self.assertEqual(
                    approver.execute(
                        "SELECT event FROM infra_archive.events ORDER BY id"
                    ).fetchall(),
                    [("Publicação",), ("reviewer",), ("approver",)],
                )
