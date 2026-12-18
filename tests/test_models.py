import json
import tempfile
import unittest
from pathlib import Path

from infra import studies
from infra.core import Store
from infra.intake import Invalid
from infra.models import CheckinProblem, solve_checkin
from infra.study_report import render
from infra.transfer import transfer

PARAMS = {
    "minimum": 6,
    "maximum": 8,
    "target_s": 600,
    "rate_cents": 5000,
    "objective": "cost",
    "budget_cents": None,
}


class CheckinOptimization(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.store = Store(self.path / "source.sqlite")
        self.store.seed()

    def add(self, **params):
        return studies.add(
            self.store,
            1,
            {
                "kind": "checkin_optimization",
                "title": "Dimensionamento",
                "source": "Simulação sintética",
                "did": 1,
                "params": {**PARAMS, **params},
            },
        )

    def test_manual_objectives_and_constraints(self):
        rows = [("a", 0, 60), ("b", 0, 90), ("c", 90, 30)]
        cfg = {**PARAMS, "minimum": 1, "maximum": 2, "target_s": 60}
        for objective, selected in [("cost", 1), ("wait", 2), ("pareto", None)]:
            result = solve_checkin(
                rows, CheckinProblem.from_params({**cfg, "objective": objective})
            )
            self.assertEqual(result["optimization"]["selected"], selected)
            self.assertEqual(result["optimization"]["frontier"], [1, 2])
        result = solve_checkin(
            rows,
            CheckinProblem.from_params({**cfg, "target_s": 59, "budget_cents": 20000}),
        )
        self.assertEqual(result["optimization"]["status"], "infeasible")
        self.assertEqual(result["rows"][0]["Excesso de espera (s)"], 1)
        self.assertEqual(result["rows"][1]["Excesso de custo (R$)"], 200)

    def test_exhaustive_study_and_transfer(self):
        sid = self.add(minimum=1, maximum=64)
        entry = studies.read(self.store, 1, sid)
        result = entry["result"]["optimization"]
        self.assertEqual((result["selected"], result["evaluated"]), (7, 64))
        self.assertEqual(
            [a["result"]["p95"] for a in result["alternatives"][5:8]], [883, 407, 152]
        )
        self.assertEqual(
            entry["params"]["dataset"]["sha256"],
            self.store.state(1)["dataset"]["sha256"],
        )
        self.assertIn(
            "Formulação matemática", render(self.store.state(1)["project"], entry)
        )
        target = Store(self.path / "target.sqlite")
        target.seed()
        pid = transfer(self.store.path, target.path, 1)
        new = studies.read(target, pid, studies.read(target, pid)[0]["id"])
        self.assertEqual(
            new["params"]["dataset"]["id"], target.state(pid)["dataset"]["id"]
        )
        self.assertEqual(new["result"], entry["result"])
        with self.assertRaises(Invalid):
            studies.read(target, 1, new["id"])

    def test_rejects_invalid_and_tampered_inputs(self):
        other = self.store.create("Outro", "Cliente", "Analista")
        with self.assertRaises(Invalid):
            studies.add(
                self.store,
                other,
                {
                    "kind": "checkin_optimization",
                    "title": "X",
                    "source": "X",
                    "did": 1,
                    "params": PARAMS,
                },
            )
        for change in (
            {"minimum": 9},
            {"objective": "invalid"},
            {"target_s": True},
            {"minimum": 1.1},
            {"budget_cents": -1},
            {"rows": []},
        ):
            with self.subTest(change=change), self.assertRaises(Invalid):
                self.add(**change)
        with self.store.connect() as db:
            rows = json.loads(
                db.execute("SELECT rows_json FROM datasets WHERE id=1").fetchone()[0]
            )
            rows[0][2] += 1
            db.execute(
                "UPDATE datasets SET rows_json=? WHERE id=1", (json.dumps(rows),)
            )
        with self.assertRaisesRegex(Invalid, "normalizados"):
            self.add()
        self.assertEqual(studies.read(self.store, 1), [])
