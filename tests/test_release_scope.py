"""Conferência do recorte sintético, migrações e recuperação."""

import hashlib
import json
import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from infra import backup, connectors, observations, pilot, studies
from infra.core import ROOT, Store
from infra.intake import Invalid
from infra.transfer import transfer


class SyntheticRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.store = Store(self.folder / "project.sqlite")
        self.store.seed()

    def test_catalog_profiles(self):
        state = self.store.state(1)
        entries = (ROOT / "docs/INTEGRATIONS.md").read_text(encoding="utf8")
        for profile, product in connectors.PRODUCTS.items():
            with self.subTest(profile=profile):
                self.assertIn(product, entries)
                raw = connectors.example_csv(profile, state["dataset"], state["runs"])
                result = connectors.normalize_demo(
                    profile, raw, state["dataset"], state["runs"]
                )
                self.assertEqual(result["connector_profile"], profile)
                self.assertTrue(
                    all(row["Diferença (s)"] == 13 for row in result["rows"])
                )
        self.assertEqual(len(connectors.PRODUCTS), 8)
        sid = studies.add(
            self.store,
            1,
            {
                "kind": "external",
                "title": "Ensaio de integração",
                "source": "Sintético",
                "discipline": "Aeroportos",
                "did": 1,
                "params": {"profile": "cast"},
            },
        )
        self.assertEqual(
            studies.read(self.store, 1, sid)["result"]["connector_profile"], "cast"
        )
        sample = connectors.example_csv("aviplan", state["dataset"], state["runs"])
        with self.assertRaises(Invalid):
            connectors.normalize_demo("cast", sample, state["dataset"], state["runs"])

    def test_monitor_idempotence_scope_freshness_and_transfer(self):
        reading = {
            "pid": 1,
            "did": 1,
            "rid": 1,
            "synthetic": True,
            "captured": "2020-01-01T06:00:00-03:00",
            "passengers": 659,
            "p95_seconds": 500,
        }
        self.assertTrue(observations.publish(self.store, 1, reading))
        self.assertFalse(observations.publish(self.store, 1, reading))
        with self.assertRaises(Invalid):
            observations.publish(self.store, 1, {**reading, "p95_seconds": 501})
        with self.assertRaises(Invalid):
            observations.publish(self.store, 1, {**reading, "synthetic": False})
        other = self.store.create("Outro", "Cliente", "Ana")
        with self.assertRaises(Invalid):
            observations.read(self.store, other, 1, 1)
        actual = observations.read(
            self.store, 1, 1, 1, datetime(2020, 1, 1, 9, 2, 59, tzinfo=UTC)
        )
        self.assertEqual(actual["status"], "Atual")
        self.assertEqual(actual["rows"][0]["captured"], "2020-01-01T09:00:00+00:00")
        stale = observations.read(
            self.store, 1, 1, 1, datetime(2020, 1, 1, 9, 3, tzinfo=UTC)
        )
        self.assertEqual(stale["status"], "Desatualizado")
        target = self.folder / "copy.sqlite"
        pid = transfer(self.store.path, target, 1)
        self.assertEqual(
            observations.read(Store(target), pid, 1, 1)["rows"], actual["rows"]
        )

    def test_encrypted_backup_and_authentication(self):
        protected = self.folder / "protected.inf"
        phrase = "senha ficticia do ensaio"
        backup.seal(self.store.path, protected, phrase)
        raw = protected.read_bytes()
        self.assertFalse(raw.startswith(b"SQLite format 3"))
        self.assertNotIn(b"Terminal Norte", raw)
        target = self.folder / "restored.sqlite"
        with self.assertRaises(ValueError):
            backup.unseal(protected, target, "frase incorreta ficticia")
        self.assertFalse(target.exists())
        altered = self.folder / "altered.inf"
        altered.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaises(ValueError):
            backup.unseal(altered, target, phrase)
        self.assertFalse(target.exists())
        backup.unseal(protected, target, phrase)
        self.assertEqual(Store(target).state(1)["runs"], self.store.state(1)["runs"])

    def test_transaction_aborts_failed_migration(self):
        old = self.folder / "old.sqlite"
        backup.copy_database(self.store.path, old)
        with closing(sqlite3.connect(old)) as db:
            db.executescript("DROP TABLE observations; PRAGMA user_version=3;")
        mock = self.folder / "fake"
        (mock / "infra").mkdir(parents=True)
        (mock / "infra/004.sql").write_text(
            "BEGIN IMMEDIATE; CREATE TABLE interrupted (x); INVALID SQL; COMMIT;",
            encoding="utf8",
        )
        with patch("infra.core.ROOT", mock), self.assertRaises(sqlite3.Error):
            Store(old)
        with closing(sqlite3.connect(old)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 3)
            self.assertIsNone(
                db.execute(
                    "SELECT name FROM sqlite_master WHERE name='interrupted'"
                ).fetchone()
            )
            backup.verify(db)
        self.assertEqual(Store(old).state(1)["runs"], self.store.state(1)["runs"])

    def test_atomic_restore_does_not_publish_failed_copy(self):
        before = hashlib.sha256(self.store.path.read_bytes()).hexdigest()
        target = self.folder / "never.sqlite"
        check = backup.verify
        count = 0

        def damaged(db):
            nonlocal count
            count += 1
            if count == 2:
                raise ValueError("Falha de armazenamento simulada")
            check(db)

        with patch("infra.backup.verify", damaged), self.assertRaises(ValueError):
            backup.copy_database(self.store.path, target)
        self.assertFalse(target.exists())
        self.assertEqual(
            hashlib.sha256(self.store.path.read_bytes()).hexdigest(), before
        )

    def test_paired_protocol(self):
        params = json.loads(
            (ROOT / "examples/ensaio-pareado-sintetico.json").read_text(encoding="utf8")
        )
        report = pilot.summarize(params)
        self.assertEqual(report["rows"][0]["Diferença calculada (h)"], 0.1)
        self.assertLess(report["rows"][1]["Diferença calculada (h)"], 0)
        self.assertEqual(report["details"]["rows"][1]["Resultados reproduzidos"], 2)
        with self.assertRaises(Invalid):
            pilot.summarize({**params, "synthetic": False})

    def test_synthetic_qualification_records_evidence_and_failure(self):
        sid = studies.add(
            self.store,
            1,
            {
                "kind": "route",
                "title": "Eixo 100 m",
                "source": "Sintético",
                "params": {
                    "routes": [
                        {
                            "name": "A",
                            "xyz": [[0, 0, 0], [100, 0, 0]],
                            "kmh": 60,
                            "costPerMeter": 10,
                        }
                    ]
                },
            },
        )
        criterion = {
            "study": sid,
            "row": 1,
            "field": "Comprimento (m)",
            "expected": 100,
            "tolerance": 0,
            "reference": "Geometria cartesiana por inspeção",
        }
        checked = studies.add(
            self.store,
            1,
            {
                "kind": "qualification",
                "title": "Referências",
                "source": "Ensaio",
                "params": {
                    "synthetic": True,
                    "criteria": [criterion, {**criterion, "expected": 99}],
                },
            },
        )
        answer = studies.read(self.store, 1, checked)
        self.assertEqual(
            [row["Resultado"] for row in answer["result"]["rows"]],
            ["Conferido", "Divergente"],
        )
        self.assertEqual(
            answer["params"]["references"][0]["sha256"],
            studies.read(self.store, 1, sid)["sha256"],
        )
        other = self.store.create("Outro", "Cliente", "Ana")
        with self.assertRaises(Invalid):
            studies.add(
                self.store,
                other,
                {
                    "kind": "qualification",
                    "title": "Fora",
                    "source": "Ensaio",
                    "params": {"synthetic": True, "criteria": [criterion]},
                },
            )


class Documentation(unittest.TestCase):
    def test_pinned_dependencies_are_in_inventory(self):
        inventory = (ROOT / "docs/LICENSES.md").read_text(encoding="utf8")
        for filename in ("requirements.txt", "requirements-corporate.txt"):
            for line in (ROOT / filename).read_text().splitlines():
                if line.strip() and not line.startswith("#"):
                    name, version = line.split("==")
                    self.assertIn(f"{name} | {version} |", inventory)

    def test_prompt_roadmap_and_local_links(self):
        rows = (ROOT / "docs/ROADMAP.md").read_text(encoding="utf8").splitlines()
        ids = [r.split(" | ")[0] for r in rows if re.match(r"R\d{3} \|", r)]
        self.assertEqual(set(ids), {f"R{i:03}" for i in range(1, 124)})
        self.assertEqual(len(ids), 123)
        deferred = [r.split(" | ")[0] for r in rows if " | adiado | " in r]
        self.assertEqual(deferred, ["R106", "R107"])
        self.assertEqual(len(ids) - len(deferred), 121)
        for name in (
            "BRIEF.md",
            "PRODUCT_SPEC.md",
            "ARCHITECTURE.md",
            "ROADMAP.md",
            "VALIDATION.md",
            "DEMO.md",
            "LABORATORIO.md",
            "INTEGRATIONS.md",
            "RECORTE-SINTETICO.md",
            "CORPORATIVO.md",
        ):
            doc = ROOT / "docs" / name
            self.assertTrue(doc.is_file())
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf8")):
                if not link.startswith(("http:", "https:", "#")):
                    path = link.split("#")[0]
                    self.assertTrue((doc.parent / path).exists(), f"{doc.name}: {path}")
