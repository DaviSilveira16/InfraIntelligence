import base64
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from infra import documents, report, studies
from infra.core import ROOT, Store
from infra.domains.terminal import simulate
from infra.evidence import envelope, geo, overlaps
from infra.intake import Invalid
from infra.review import Status
from infra.revisions import compare
from infra.transfer import transfer


class Documents(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(Path(tmp.name) / "docs.sqlite")
        self.store.seed()
        self.raw = (
            "O limite máximo é 10 min.\fO cliente deve revisar.\n" + "Contexto\n" * 51
        ).encode()
        self.sid = studies.add(
            self.store,
            1,
            {
                "kind": "document",
                "title": "Ata",
                "source": "Sintético",
                "discipline": "Aeroportos",
                "filename": "teste.txt",
                "file": base64.b64encode(self.raw),
            },
        )
        self.review = {
            "sid": self.sid,
            "decision": "Aceitar evidência",
            "item": 1,
            "author": "Lia",
            "reason": "Conferência manual",
        }

    def test_search(self):
        self.assertEqual(documents.original(self.store, 1, self.sid), (self.raw, "txt"))
        self.assertEqual(
            documents.matrix(self.store, 1, "maximo", "Aeroportos")["rows"][0][
                "tokens"
            ],
            "10 min",
        )
        self.assertEqual(
            documents.matrix(self.store, 1, "cliente")["rows"][0]["page"], 2
        )
        self.assertEqual(
            documents.matrix(self.store, 1, discipline="Rodovias")["rows"], []
        )
        self.assertTrue(documents.matrix(self.store, 1)["more"])
        self.assertEqual(len(documents.matrix(self.store, 1, page=2)["rows"]), 3)
        studies.review(self.store, 1, self.review)
        self.assertEqual(
            len(documents.matrix(self.store, 1, mode="pending")["rows"]), 1
        )
        studies.review(self.store, 1, {**self.review, "decision": "Solicitar correção"})
        self.assertEqual(
            len(documents.matrix(self.store, 1, mode="pending")["rows"]), 2
        )
        other = self.store.create("Outro", "Outro", "Outro")
        self.assertFalse(documents.matrix(self.store, other)["rows"])
        with self.assertRaises(Invalid):
            documents.original(self.store, other, self.sid)
        pid = transfer(self.store.path, self.store.path.parent / "dest.db", 1)
        self.assertEqual(
            len(
                documents.matrix(
                    Store(self.store.path.parent / "dest.db"), pid, mode="requirements"
                )["rows"]
            ),
            2,
        )

    def test_document_revision_aligns_inserted_lines(self):
        original = studies.read(self.store, 1, self.sid)
        sid = studies.add(
            self.store,
            1,
            {
                "kind": "document",
                "title": "Ata revisada",
                "source": "Sintético v2",
                "filename": "revisada.txt",
                "file": base64.b64encode(
                    b"Cabecalho novo\n" + self.raw.replace(b"10 min.", b"12 min.")
                ),
            },
        )
        outcome = compare(original, studies.read(self.store, 1, sid))
        self.assertEqual(outcome["document"]["blocks"], 1)
        self.assertEqual(outcome["blocks"][0]["current"][1]["line"], 2)
        self.assertEqual(outcome["blocks"][0]["after_count"], 2)
        self.assertEqual(outcome["blocks"][0]["before_count"], 1)
        self.assertTrue(
            any(field["field"] == "Origem.sha256" for field in outcome["metadata"])
        )

    def test_gates(self):
        data = {
            "did": 1,
            "rid": 1,
            "sid": self.sid,
            "item": 1,
            "target": Status.REVIEWED,
            "signer": "Ana Dias",
            "reference": "Ata 1",
            "confirmed": True,
        }

        def submit(**overrides):
            documents.record(self.store, 1, {**data, **overrides})

        with self.assertRaises(Invalid):
            submit()
        studies.review(self.store, 1, self.review)
        with self.assertRaises(Invalid):
            submit()
        self.store.verify(1, 1, 1)
        for args in (
            {"confirmed": False},
            {"target": Status.APPROVED},
            {"signer": "analista  local"},
            {"item": 2},
        ):
            with self.assertRaises(Invalid):
                submit(**args)
        submit()
        studies.review(self.store, 1, {**self.review, "item": 2})
        with self.assertRaises(Invalid):
            submit(target=Status.APPROVED, item=2)
        with self.assertRaises(Invalid):
            submit(target=Status.APPROVED, signer="Bia")
        submit(target=Status.APPROVED, signer="Bia", item=2, reference="Ata 2")
        state = self.store.state(1)
        run = next(r for r in state["runs"] if r["id"] == 1)
        self.assertEqual(run["status"], Status.APPROVED)
        self.assertEqual(run["records"][1]["excerpt"]["Página"], 2)
        self.assertIn("Ata 2", report.render(state))

    def test_optional_triage(self):
        raw = "A espera máxima para balcão deve ser 10 min.\nA espera máxima para balcão deve ser 15 min.".encode()
        sid = studies.add(
            self.store,
            1,
            {
                "kind": "document",
                "title": "Versões",
                "source": "Sintético",
                "discipline": "BIM e GIS",
                "filename": "versoes.txt",
                "file": base64.b64encode(raw),
            },
        )
        studies.review(self.store, 1, {**self.review, "sid": sid})
        with self.assertRaises(Invalid):
            documents.triage(self.store, 1, {"enabled": False, "limit": 2})
        with self.assertRaises(Invalid):
            documents.triage(
                self.store, 1, {"enabled": True, "limit": 1, "discipline": "BIM e GIS"}
            )
        found = documents.triage(
            self.store, 1, {"enabled": True, "limit": 2, "discipline": "BIM e GIS"}
        )
        self.assertEqual(found["comparisons"], 1)
        self.assertEqual(
            found["pairs"][0]["reason"], "Possível divergência de parâmetros"
        )
        self.assertEqual(found["pairs"][0]["reference"]["sid"], sid)

    def test_migration_backfills_existing_document(self):
        old = self.store.path.parent / "schema2.sqlite"
        with self.store.connect() as source:
            row = source.execute(
                "SELECT * FROM studies WHERE id=?", (self.sid,)
            ).fetchone()
            project = source.execute("SELECT * FROM projects WHERE id=1").fetchone()
        legacy = sqlite3.connect(old)
        try:
            for name in ("001", "002"):
                legacy.executescript(
                    (ROOT / f"infra/{name}.sql").read_text(encoding="utf8")
                )
            snapshot = json.loads(row["snapshot"])
            snapshot.pop("discipline")
            values = list(row)
            values[5] = json.dumps(snapshot)
            legacy.execute("INSERT INTO projects VALUES(?,?,?,?,?)", tuple(project))
            legacy.execute("INSERT INTO studies VALUES(?,?,?,?,?,?,?)", values)
            legacy.commit()
        finally:
            legacy.close()
        installed = Store(old)
        index = documents.matrix(installed, 1, query="máximo", discipline="Geral")[
            "rows"
        ]
        self.assertEqual((len(index), index[0]["sid"]), (1, self.sid))
        self.assertEqual(documents.original(installed, 1, self.sid)[0], self.raw)

    def test_terminal_integration(self):
        sid = studies.add(
            self.store,
            1,
            {
                "did": 1,
                "kind": "terminal",
                "title": "Terminal",
                "source": "Sintético",
                "params": {
                    "desks": 7,
                    "stages": [
                        {
                            "name": "Embarque",
                            "service_s": 30,
                            "walking_s": 90,
                            "counters": 1,
                        }
                    ],
                },
            },
        )
        result = studies.read(self.store, 1, sid)["result"]
        self.assertEqual(result["rows"][0]["P95 da espera (s)"], 407)
        self.assertGreater(result["excess"], 0)

    def test_terminal_document_duration(self):
        cfg = {
            "did": 1,
            "kind": "terminal",
            "title": "Terminal verificado documentalmente",
            "source": "Sintético",
            "params": {
                "desks": 7,
                "stages": [
                    {
                        "name": "Embarque",
                        "service_s": 600,
                        "walking_s": 90,
                        "counters": 1,
                    }
                ],
            },
        }
        evidence = {
            "sid": self.sid,
            "item": 1,
            "stage": 1,
            "parameter": "service_s",
            "confirmed": True,
        }
        with self.assertRaisesRegex(Invalid, "aceita"):
            studies.add(self.store, 1, {**cfg, "evidence": evidence})
        studies.review(self.store, 1, self.review)
        with self.assertRaisesRegex(Invalid, "corresponder"):
            studies.add(
                self.store,
                1,
                {**cfg, "evidence": {**evidence, "parameter": "walking_s"}},
            )
        sid = studies.add(self.store, 1, {**cfg, "evidence": evidence})
        snapshot = studies.read(self.store, 1, sid)["parameter_evidence"]
        self.assertEqual(
            (
                snapshot["seconds"],
                snapshot["checked_by"],
                snapshot["excerpt"]["Página"],
            ),
            (600, "Lia", 1),
        )
        other = Store(self.store.path.parent / "proof-copy.db")
        other.seed()
        studies.add(
            other,
            1,
            {
                "kind": "document",
                "title": "Prévio",
                "filename": "outro.txt",
                "source": "Sintético",
                "file": base64.b64encode(b"Texto."),
            },
        )
        pid = transfer(self.store.path, other.path, 1)
        copied = studies.read(other, pid, studies.read(other, pid)[0]["id"])[
            "parameter_evidence"
        ]
        self.assertNotEqual(copied["sid"], snapshot["sid"])
        self.assertEqual(documents.original(other, pid, copied["sid"])[0], self.raw)

    def test_terminal_holdout(self):
        baseline = (ROOT / "examples/observacoes-terminal.csv").read_bytes()
        body = {
            "did": 1,
            "kind": "terminal_validation",
            "title": "Validação",
            "source": "Sintético",
            "params": {
                "desks": 7,
                "stages": [
                    {
                        "name": "Inspeção",
                        "counters": 1,
                        "service_s": 55,
                        "walking_s": 90,
                    }
                ],
                "mae_tolerance_s": 5,
            },
            "filename": "observacoes.csv",
            "file": base64.b64encode(baseline),
        }
        sid = studies.add(self.store, 1, body)
        study = studies.read(self.store, 1, sid)
        before, after = study["result"]["rows"]
        self.assertGreater(before["MAE (s)"], 0)
        self.assertEqual(after["MAE (s)"], 0)
        self.assertEqual(after["Zeros excluídos"], 1)
        overlap = baseline.replace(b"P0004", b"P0003").replace(b",93,", b",46,")
        with self.assertRaisesRegex(Invalid, "coorte"):
            studies.add(self.store, 1, {**body, "file": base64.b64encode(overlap)})
        with self.assertRaisesRegex(Invalid, "passageiro"):
            studies.add(
                self.store,
                1,
                {
                    **body,
                    "file": base64.b64encode(baseline.replace(b"P0006", b"SEM_ID")),
                },
            )


class Engineering(unittest.TestCase):
    def test_overtaking(self):
        params = {
            "arrivals": [[0, 10], [1, 2], [2, 1]],
            "target_s": 5,
            "desks": 2,
            "dataset_sha256": "test",
            "stages": [
                {"name": "Inspeção", "counters": 1, "walking_s": 5, "service_s": 10}
            ],
        }
        # Saídas 10, 3, 4. Ordem na inspeção 2, 3, 1. Esperas 0, 9, 13.
        result = simulate(params)
        self.assertEqual(
            (result["queue_p95"], result["excess"], result["elapsed_p95"]), (13, 8, 38)
        )
        params["stages"][0]["walking_s"] = -1
        with self.assertRaises(Invalid):
            simulate(params)

    def test_projection(self):
        def feature(kind, coords):
            return {
                "type": "Feature",
                "geometry": {"type": kind, "coordinates": coords},
            }

        data = {
            "type": "FeatureCollection",
            "features": [
                feature("Point", [-39, -4]),
                feature("LineString", [[0, 0], [1, 0]]),
                feature("Polygon", [[[0, 0], [0, 1], [1, 1], [1, 0], [0, 0]]]),
            ],
        }
        point, line, polygon = geo(json.dumps(data))["rows"]
        self.assertEqual(point["EPSG UTM"], 32724)
        self.assertEqual(point["E (m)"], 500000)
        self.assertAlmostEqual(
            line["Extensão ou perímetro externo (m)"], 111319.491, places=3
        )
        self.assertTrue(1.23e10 < polygon["Área (m²)"] < 1.24e10)

    def test_clash(self):
        box = envelope([0, 0, 0, 1, 1, 1])
        self.assertTrue(overlaps(box, envelope([0.8, 0, 0, 1.5, 2, 2])))
        self.assertFalse(overlaps(box, envelope([1, 0, 0, 2, 2, 2])))
