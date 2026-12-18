import io
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook

from infra.backup import copy_database
from infra.core import DEFAULT, SAMPLE, Store
from infra.domains.airport import compare, simulate
from infra.intake import Invalid, parse
from infra.report import dossier, render

HEADER = b"id,chegada_s,atendimento_s\n"


def reference(rows, desks):
    ends = [0] * desks
    waits = []
    for _, t, d in rows:
        ends.sort()
        start = max(t, ends[0])
        waits.append(start - t)
        ends[0] = start + d
    waits.sort()
    p95 = next(t for i, t in enumerate(waits, 1) if 100 * i >= 95 * len(waits))
    return p95, sum(waits) / len(rows), max(14400, max(ends))


class Queue(unittest.TestCase):
    def test_manual_and_boundary(self):
        rows = [("a", 0, 60), ("b", 0, 90), ("c", 90, 30)]
        r = simulate(rows, 1, 60, 5000)
        self.assertEqual((r["mean"], r["p95"], r["cost"]), (40, 60, 20000))
        self.assertTrue(r["feasible"])
        self.assertEqual(r["series"][1]["mean"], None)
        self.assertFalse(simulate(rows, 1, 59, 5000)["feasible"])
        self.assertEqual(simulate(rows, 2, 60, 5000)["p95"], 0)

    def test_overtime_and_units(self):
        r = simulate([("a", 14399, 1801)], 2, 300, 1000)
        self.assertEqual((r["cost"], r["end"]), (9000, 16200))
        self.assertEqual(r["series"][-1]["n"], 1)

    def test_reference_and_repeatability(self):
        gen = random.Random(469)
        for n in [1, 19, 20, 21, 100, 10000]:
            rows = [
                (i, t, gen.randint(1, 3600))
                for i, t in enumerate(sorted(gen.randrange(14400) for _ in range(n)))
            ]
            for d in (1, 3, 11, 64):
                r = simulate(rows, d, 600, 100)
                self.assertEqual((r["p95"], r["mean"], r["end"]), reference(rows, d))
                self.assertEqual(r, simulate(rows, d, 600, 100))

    def test_demo_exhaustive(self):
        rows, _ = parse(SAMPLE.name, SAMPLE.read_bytes())
        result = [
            {"id": d, "desks": d, "result": simulate(rows, d, 600, 5000)}
            for d in range(1, 65)
        ]
        for r in result:
            self.assertEqual(r["result"]["p95"], reference(rows, r["desks"])[0])
        self.assertEqual(compare(result)["best"], 7)
        self.assertEqual(compare(result[:6]), {"best": None, "frontier": []})
        self.assertEqual(compare(result[5:8])["frontier"], [7, 8])
        self.assertEqual([x["result"]["p95"] for x in result[5:8]], [883, 407, 152])
        self.assertEqual(result[6]["result"]["cost"], 141254)


class Intake(unittest.TestCase):
    def test_formats(self):
        expected = [("A", 0, 100)]
        self.assertEqual(
            parse("a.csv", b"atendimento_s,id,chegada_s\n100,A,0")[0], expected
        )
        self.assertEqual(
            parse("a.json", b'[{"id":"A","chegada_s":0,"atendimento_s":100}]')[0],
            expected,
        )
        for duration in [100, "=5*20"]:
            book = Workbook()
            book.active.append(["id", "chegada_s", "atendimento_s"])
            book.active.append(["A", 0, duration])
            out = io.BytesIO()
            book.save(out)
            if duration == 100:
                self.assertEqual(parse("a.xlsx", out.getvalue())[0], expected)
            else:
                with self.assertRaises(Invalid):
                    parse("a.xlsx", out.getvalue())

    def test_invalid(self):
        for data in [
            b"",
            b"A,1,",
            b"A,1,4\nA,2,4",
            b"B,5,3\nC,0,5",
            b"A,14400,4",
            b"B,1,3601",
            b"A,1,0",
            b"A,-1,5",
            b"=SUM(B1),0,1",
            b"1,1,1,1",
            b"A,1.5,2",
        ]:
            with self.subTest(data=data), self.assertRaises(Invalid):
                parse("a.csv", HEADER + data)
        for name, data in [
            ("a.csv", HEADER.replace(b"_s", b"_min") + b"A,0,1"),
            ("a.csv", b"x" * 2000001),
            ("a.json", b'[{"id":1,"id":2}]'),
            ("a.xlsx", b"bad"),
            ("a.xlsm", b"A"),
        ]:
            with self.assertRaises(Invalid):
                parse(name, data)


class Storage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.s = Store(self.root / "test.sqlite")
        self.s.seed()

    def test_backup(self):
        copy_database(self.s.path, self.root / "backup")
        copy_database(self.root / "backup", self.root / "restore")
        self.assertEqual(self.s.state(1), Store(self.root / "restore").state(1))
        with self.assertRaises(FileExistsError):
            copy_database(self.root / "backup", self.s.path)

    def test_versions_isolation(self):
        pid = self.s.create("B", "C", "D")
        self.assertIsNone(self.s.state(pid)["dataset"])
        with self.assertRaises(Invalid):
            self.s.run(pid, 1, [1], ["A"])
        did = self.s.load(1, SAMPLE.name, SAMPLE.read_bytes(), **DEFAULT)
        self.s.run(1, did, [7], ["Réplica"])
        self.assertTrue(self.s.state(1)["runs"][0]["cached"])
        self.assertEqual(len(self.s.state(1, 1)["runs"]), 3)
        changed = self.s.load(
            1, SAMPLE.name, SAMPLE.read_bytes(), **{**DEFAULT, "limit": 1}
        )
        self.s.run(1, changed, [7], ["Réplica"])
        self.assertFalse(self.s.state(1)["runs"][0]["cached"])
        self.assertIsNone(self.s.state(1)["best"])
        with self.assertRaises(Invalid):
            self.s.run(1, did, [12], ["Antigo"])

    def test_atomic_rejection(self):
        before = self.s.state(1)
        with self.assertRaises(Invalid):
            self.s.load(1, "x.csv", HEADER, **DEFAULT)
        for bad in [[1, 6], [0], [65], [1.5], [True], [3, 3], list(range(1, 40))]:
            with self.assertRaises(Invalid):
                self.s.run(1, 1, bad, [str(i) for i in bad])
        self.assertEqual(before, self.s.state(1))

    def test_report_no_recalculation(self):
        self.s.run(1, 1, [9], ["<img onerror=alert()>"])
        with patch("infra.core.calculate", side_effect=AssertionError):
            state = self.s.state(1)
            report = render(state)
            self.assertIn("1.412,54", report)
            self.assertIn(state["dataset"]["sha256"], report)
            self.assertNotIn("<img", report)
            self.assertEqual(
                json.loads(json.dumps(dossier(state)))["runs"], state["runs"]
            )
            self.assertNotIn("projects", dossier(state))
