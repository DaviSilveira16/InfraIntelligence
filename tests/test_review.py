import tempfile
import unittest
from pathlib import Path

from infra.connectors import ExternalMetric, compare_csv, difference
from infra.core import ROOT, Store
from infra.intake import Invalid
from infra.review import Status, advance, check


class Evidence(unittest.TestCase):
    def test_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "check.sqlite")
            store.seed()
            store.verify(1, 1, 1)
            run = store.state(1)["runs"][0]
            self.assertEqual(run["status"], Status.TESTED)
            self.assertEqual(run["verification"]["expected"]["p95"], 883)
            with self.assertRaises(Invalid):
                store.verify(1, 1, 1)
            with self.assertRaises(Invalid):
                store.verify(1, 1, 70)
            with self.assertRaises(Invalid):
                advance(Status.DRAFT, Status.TESTED, {"matched": True})
            with self.assertRaises(Invalid):
                advance(Status.TESTED, Status.APPROVED, {"matched": True})
            self.assertFalse(check([("x", 0, 1)], 1, 1, 1, run["result"])["matched"])

    def test_synthetic_comparison(self):
        data = {"sha256": "1" * 64}
        run = {"desks": 5, "result": {"p95": 30}}
        self.assertEqual(
            difference(
                ExternalMetric("synthetic", "1", data["sha256"], 5, 32), data, run
            ),
            2,
        )
        with self.assertRaises(Invalid):
            difference(ExternalMetric("synthetic", "1", "0" * 64, 5, 32), data, run)

    def test_csv_interchange(self):
        sample = (ROOT / "examples/metricas-externas.csv").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / "external.sqlite")
            store.seed()
            state = store.state(1)
            result = compare_csv(sample, state["dataset"], state["runs"])["rows"]
            self.assertEqual([row["Diferença (s)"] for row in result], [13, 0])
            for altered in (
                sample.replace(b",min,", b",km,"),
                sample.replace(b",arrivals", b",departures"),
                sample.replace(b",7,14400", b",nan,14400"),
                sample + sample.splitlines(keepends=True)[1],
            ):
                with self.assertRaises(Invalid):
                    compare_csv(altered, state["dataset"], state["runs"])
