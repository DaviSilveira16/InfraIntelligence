import tempfile
import unittest
from pathlib import Path

from infra import studies
from infra.core import Store
from infra.economics import cashflow, irr, payback
from infra.intake import Invalid
from infra.study_report import render
from infra.transfer import transfer


def period(capex=0, opex=0, benefit=0, residual=0, shifts=0):
    return {
        "capex": capex,
        "opex": opex,
        "benefit": benefit,
        "residual": residual,
        "shifts": shifts,
    }


class Cashflow(unittest.TestCase):
    def test_reference_metrics(self):
        data = {
            "desks": 7,
            "technical_feasible": True,
            "shift_cost_cents": 141254,
            "periods": [period(capex=100), period(benefit=110)],
        }
        result = cashflow(data, 0.1)
        self.assertAlmostEqual(result["npv"], 0)
        self.assertAlmostEqual(result["irr_pct"], 10)
        self.assertAlmostEqual(result["payback"], 100 / 110)
        self.assertAlmostEqual(result["discounted_payback"], 1)
        self.assertEqual(result["lcc"], 100)
        data["periods"] = [period(capex=100), period(opex=50, residual=10, shifts=1)]
        result = cashflow(data, 0)
        self.assertAlmostEqual(result["lcc"], 100 + 50 + 1412.54 - 10)
        self.assertIsNone(result["irr_pct"])
        self.assertIsNone(result["payback"])

    def test_nonconventional_and_zero(self):
        self.assertAlmostEqual(irr([-100, 50])[0], -50)
        self.assertAlmostEqual(irr([-100, 100])[0], 0)
        self.assertIsNone(irr([-100, 230, -132])[0])
        self.assertIsNone(irr([0, 0])[0])
        self.assertIsNone(irr([1, 2])[0])
        self.assertIsNone(payback([0, 10])[0])
        self.assertEqual(
            payback([-100, 100, -20]),
            (1, "recuperação inicial seguida de novo déficit"),
        )


class EconomicStudy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = Store(self.root / "source.sqlite")
        self.store.seed()
        self.sid = studies.add(
            self.store,
            1,
            {
                "kind": "checkin_optimization",
                "title": "Otimização",
                "source": "Sintético",
                "did": 1,
                "params": {
                    "minimum": 7,
                    "maximum": 8,
                    "objective": "pareto",
                    "rate_cents": 5000,
                    "target_s": 600,
                },
            },
        )
        self.params = {
            "optimization_study": self.sid,
            "discount_pct": 0,
            "classification": "ficticio",
            "baseline_desks": 7,
            "sensitivity_pct": 10,
            "alternatives": [
                {
                    "desks": 7,
                    "periods": [period(capex=1000), period(shifts=1, benefit=3000)],
                },
                {
                    "desks": 8,
                    "periods": [period(capex=1000), period(shifts=1, benefit=3000)],
                },
            ],
            "risk": {
                "samples": 10,
                "seed": 427,
                "investment": [1, 1, 1],
                "operation": [1, 1, 1],
                "benefit": [1, 1, 1],
            },
        }

    def add(self, **changes):
        return studies.add(
            self.store,
            1,
            {
                "kind": "economics",
                "title": "Investimento",
                "source": "Sintético",
                "params": {**self.params, **changes},
            },
        )

    def test_linked_costs_risk_transfer_reproducibility(self):
        item = studies.read(self.store, 1, self.add())
        result = item["result"]["economics"]
        self.assertAlmostEqual(result["alternatives"][0]["npv"], 587.46)
        self.assertAlmostEqual(result["alternatives"][1]["incremental_npv"], -201.79)
        self.assertAlmostEqual(result["risk"][0]["VPL P05 (R$)"], 587.46)
        self.assertEqual(
            studies.read(self.store, 1, self.add())["result"], item["result"]
        )
        report = render(self.store.state(1)["project"], item)
        self.assertIn("Risco econômico", report)
        self.assertIn(item["params"]["optimization"]["result_sha256"], report)
        target = Store(self.root / "target.sqlite")
        target.seed()
        studies.add(
            target,
            1,
            {
                "kind": "checkin_optimization",
                "title": "Antes",
                "source": "Sintético",
                "did": 1,
                "params": {
                    "minimum": 7,
                    "maximum": 8,
                    "objective": "cost",
                    "rate_cents": 5000,
                    "target_s": 600,
                },
            },
        )
        pid = transfer(self.store.path, target.path, 1)
        found = studies.read(target, pid, studies.read(target, pid)[0]["id"])
        source = studies.read(target, pid, found["params"]["optimization"]["id"])
        self.assertEqual(source["kind"], "checkin_optimization")
        self.assertEqual(found["result"], item["result"])

    def test_validation_and_isolation(self):
        other = self.store.create("Outro", "Cliente", "Analista")
        with self.assertRaises(Invalid):
            studies.add(
                self.store,
                other,
                {
                    "kind": "economics",
                    "title": "X",
                    "source": "X",
                    "params": self.params,
                },
            )
        for changes in (
            {"discount_pct": -100},
            {"classification": ""},
            {"baseline_desks": 6},
            {"risk": {**self.params["risk"], "samples": 2001}},
            {"alternatives": [{"desks": 6, "periods": [period(), period()]}]},
            {"alternatives": [{"desks": 7, "periods": [period(capex=-100), period()]}]},
        ):
            with self.subTest(changes=changes), self.assertRaises(Invalid):
                self.add(**changes)
