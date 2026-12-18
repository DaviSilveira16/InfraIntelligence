import base64
import tempfile
import unittest
from pathlib import Path

from infra import studies
from infra.core import DEFAULT, Store
from infra.intake import Invalid
from infra.study_report import render
from infra.transfer import transfer


class Rules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = Store(self.root / "source.sqlite")
        self.store.seed()

    def add(self, target, rules, previous=None):
        return studies.add(
            self.store,
            1,
            {
                "kind": "rules",
                "title": "Conferência",
                "source": "Sintético",
                "params": {
                    "target": target,
                    "rules": rules,
                    "previous_validation": previous,
                },
            },
        )

    def test_range_units_correction_and_optimization(self):
        document = studies.add(
            self.store,
            1,
            {
                "kind": "document",
                "title": "Premissa",
                "source": "Fictício",
                "filename": "premissa.txt",
                "file": base64.b64encode(
                    b"O atendimento deve durar ate 100 s."
                ).decode(),
            },
        )
        studies.review(
            self.store,
            1,
            {
                "sid": document,
                "item": 1,
                "author": "Analista",
                "reason": "Exemplo sintético",
                "decision": "Aceitar evidência",
            },
        )
        common = {
            "version": 1,
            "severity": "erro",
            "reference": "Conferência sintética",
        }
        rule = {
            **common,
            "id": "S",
            "field": "atendimento_s",
            "operation": "range",
            "minimum": 0,
            "maximum": 100,
            "unit": "s",
            "document": {"sid": document, "item": 1},
        }
        first = self.add({"kind": "dataset", "id": 1}, [rule])
        self.assertEqual(
            studies.read(self.store, 1, first)["result"]["validation"]["rules"][0][
                "status"
            ],
            "fail",
        )
        did = self.store.load(
            1, "novo.csv", b"id,chegada_s,atendimento_s\nA,0,60\nB,60,90\n", **DEFAULT
        )
        second = self.add(
            {"kind": "dataset", "id": did},
            [
                rule,
                {
                    **common,
                    "id": "DIM",
                    "field": "atendimento_s",
                    "operation": "dimension",
                    "unit": "min",
                },
                {
                    **common,
                    "id": "ERR",
                    "field": "atendimento_s",
                    "operation": "dimension",
                    "unit": "m",
                },
                {**common, "id": "MISS", "field": "ausente", "operation": "required"},
            ],
            first,
        )
        entry = studies.read(self.store, 1, second)
        result = entry["result"]["validation"]["rules"]
        self.assertEqual(
            [r["status"] for r in result], ["pass", "pass", "fail", "fail"]
        )
        self.assertEqual(result[0]["correction"], "Divergência anterior resolvida")
        self.assertIn("premissa.txt", render(self.store.state(1)["project"], entry))
        sid = studies.add(
            self.store,
            1,
            {
                "kind": "checkin_optimization",
                "title": "Otimização",
                "source": "Sintético",
                "did": did,
                "params": {
                    "minimum": 1,
                    "maximum": 2,
                    "target_s": 60,
                    "rate_cents": 5000,
                    "objective": "cost",
                    "validation_study": second,
                },
            },
        )
        self.assertEqual(
            studies.read(self.store, 1, sid)["params"]["validation"]["divergences"], 2
        )
        target = Store(self.root / "target.sqlite")
        target.seed()
        pid = transfer(self.store.path, target.path, 1)
        last = studies.read(target, pid, studies.read(target, pid)[0]["id"])
        validation = studies.read(target, pid, last["params"]["validation"]["id"])
        self.assertEqual(
            validation["params"]["target"]["id"], target.state(pid)["dataset"]["id"]
        )
        self.assertEqual(validation["result"], entry["result"])
        self.assertEqual(
            studies.read(
                target, pid, validation["params"]["rules"][0]["document"]["sid"]
            )["kind"],
            "document",
        )

    def test_invalid_rules(self):
        rule = {
            "id": "X",
            "version": 1,
            "severity": "erro",
            "field": "id",
            "operation": "required",
            "reference": "Teste",
        }
        for rules in (
            [rule, rule],
            [{**rule, "operation": "eval"}],
            [{**rule, "operation": "dimension", "unit": "x"}],
        ):
            with self.assertRaises(Invalid):
                self.add({"kind": "dataset", "id": 1}, rules)
        other = self.store.create("Outro", "Cliente", "Analista")
        with self.assertRaises(Invalid):
            studies.add(
                self.store,
                other,
                {
                    "kind": "rules",
                    "title": "X",
                    "source": "X",
                    "params": {"target": {"kind": "dataset", "id": 1}, "rules": [rule]},
                },
            )
