import tempfile
import unittest
from pathlib import Path

from infra import studies
from infra.core import DEFAULT, Store
from infra.domains.staffing import optimize
from infra.issues import bcf
from infra.transfer import transfer


class Extensions(unittest.TestCase):
    def test_extra_models(self):
        from infra.core import SAMPLE
        from infra.extensions import benchmark, calibrate, indicator, route
        from infra.intake import Invalid

        result = route(
            {
                "routes": [
                    {
                        "name": "R",
                        "xyz": [[0, 0, 0], [3, 4, 0]],
                        "kmh": 30,
                        "costPerMeter": 20,
                    }
                ]
            }
        )
        self.assertEqual(result["rows"][0]["Custo (R$)"], 100)
        adjusted = calibrate(
            {"train": 2, "observed": [2, 4, 10], "predicted": [1, 2, 5]}
        )
        self.assertEqual(adjusted["rows"][1]["MAE (s)"], 0)
        with tempfile.TemporaryDirectory() as folder:
            s = Store(Path(folder) / "test.sqlite")
            s.seed()
            baseline = s.state(1)
            value = indicator(
                baseline,
                {
                    "name": "Custo",
                    "numerator": "cost",
                    "denominator": "passengers",
                    "threshold": 3,
                },
            )
            self.assertAlmostEqual(
                value["rows"][1]["Custo (R$/passageiro)"], 1412.54 / 659
            )
            p = s.create("Replicação", "Empresa", "Autor")
            for limit in [10, 5]:
                d = s.load(
                    p, SAMPLE.name, SAMPLE.read_bytes(), **{**DEFAULT, "limit": limit}
                )
                s.run(p, d, [7], ["Sete"])
                if limit == 10:
                    self.assertEqual(
                        benchmark(baseline, s.state(p))["rows"][0]["Δ custo (R$)"], 0
                    )
                else:
                    with self.assertRaises(Invalid):
                        benchmark(baseline, s.state(p))

    def test_methods(self):
        params = {
            "arrivals": [15, 40, 22, 10],
            "rates": [80, 70, 75, 90],
            "maximum": 5,
            "capacity": 10,
            "queueLimit": 30,
            "penalty": 2,
            "seed": 427,
            "budget": 60,
        }

        def solve(method):
            return optimize(dict(params, method=method))["rows"][0]["Objetivo (R$)"]

        reference = solve("enumerate")
        self.assertEqual(reference, solve("milp"))
        self.assertEqual(reference, solve("constraints"))
        for method in ("annealing", "nsga2", "bayes"):
            self.assertGreaterEqual(solve(method), reference)
            self.assertEqual(solve(method), solve(method))
        audit = optimize({**params, "method": "benchmark"})
        self.assertEqual(audit["reference"], reference)
        self.assertEqual(audit["rows"][0]["Cobertura (%)"], 100)
        self.assertGreaterEqual(len(audit["rows"]), 6)

    def test_robust_staffing(self):
        from itertools import product

        params = {
            "method": "robust",
            "arrivals": [0, 10],
            "scenarios": [[15, 0]],
            "rates": [1, 3],
            "maximum": 2,
            "capacity": 10,
            "queueLimit": 10,
            "penalty": 1,
        }
        result = optimize(params)
        feasible = [
            a + 3 * b + max(0, 15 - 10 * a)
            for a, b in product(range(3), repeat=2)
            if b >= 1 and a >= 1 and 10 * b >= 15 - 10 * a
        ]
        self.assertEqual(result["objective"], min(feasible))
        self.assertEqual(result["schedule"], [2, 1])
        params["scenarios"] = [[21, 21]]
        self.assertIn("Sem escala viável", optimize(params)["message"])

    def test_project(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Store(Path(folder) / "original.sqlite")
            source.seed()
            pid = source.create("Segundo", "Cliente", "João")
            did = source.load(
                pid,
                "teste.csv",
                b"nome,t,d\na,0,2\nb,1,3",
                mapping={"fields": ["nome", "t", "d"], "unit": "min"},
                **DEFAULT,
            )
            source.run(pid, did, [1], ["Teste"])
            rid = source.state(pid)["runs"][0]["id"]
            source.verify(pid, did, rid)
            studies.note(
                source,
                pid,
                {"rid": rid, "kind": "Decisão", "author": "Ana", "text": "Teste"},
            )
            path = Path(folder) / "copia.sqlite"
            new = transfer(source.path, path, pid)
            state = Store(path).state(new)
            self.assertEqual(len(state["projects"]), 1)
            self.assertEqual(state["notes"][0]["text"], "Teste")
            self.assertEqual(state["runs"][0]["result"]["p95"], 60)
            restored = transfer(path, source.path, new)
            self.assertEqual(source.state(restored)["runs"][0]["result"]["p95"], 60)

    def test_bcf(self):
        from bcf.v2.bcfxml import BcfXml

        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "review.bcfzip"
            file.write_bytes(
                bcf(
                    {
                        "kind": "ifc",
                        "title": "Exemplo",
                        "sha256": "1" * 64,
                        "findings": [
                            {
                                "item": 1,
                                "decision": "Solicitar correção",
                                "reason": "Sem classe",
                                "author": "Ana",
                            }
                        ],
                        "result": {
                            "rows": [
                                {"Nome": "Porta", "GUID": "2YWKaMe3T2KxxnVhVvEW1u"}
                            ]
                        },
                    }
                )
            )
            with BcfXml.load(file) as model:
                self.assertEqual(len(model.topics), 1)
