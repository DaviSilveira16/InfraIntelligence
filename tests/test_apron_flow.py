import json
import unittest

from infra.core import ROOT
from infra.domains.apron_flow import simulate
from infra.intake import Invalid


class ApronFlow(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(
            (ROOT / "examples" / "patio-sintetico.json").read_text(encoding="utf8")
        )

    def test_shared_tug_and_taxiway(self):
        solved = simulate(self.case)
        rows = solved["rows"]
        self.assertEqual([row["Posição"] for row in rows], ["P1", "P2"])
        self.assertEqual(sorted(row["Atraso adicional (s)"] for row in rows), [0, 15])
        # R$ 550 de duas posições, R$ 24 de 96 s de circulação e reboque, mais R$ 22,50.
        self.assertEqual(sum(row["Custo (R$)"] for row in rows), 596.5)
        by_resource = {}
        for move in solved["apron"]["movements"]:
            for slot in move["reservations"]:
                prior = by_resource.setdefault(slot["resource"], [])
                for flight, start, end in prior:
                    if flight != move["flight"]:
                        self.assertTrue(slot["start"] >= end or start >= slot["end"])
                prior.append((move["flight"], slot["start"], slot["end"]))
        # Com dez segundos de atraso o rebocador libera, mas ainda há disputa de ligação.
        no_plan = simulate({**self.case, "departure_delays_s": [0, 10]})
        self.assertFalse(no_plan["rows"])
        self.assertIn("Inviável no conjunto enumerado", no_plan["message"])
        self.assertTrue(
            any("Ligação" in check["Recurso"] for check in no_plan["checks"])
        )

    def test_link_closure_half_open(self):
        closures = [
            {
                "type": "link",
                "from": "Acesso",
                "to": "Junção",
                "start_s": 0,
                "end_s": 101,
            }
        ]
        self.assertEqual(len(simulate({**self.case, "closures": closures})["rows"]), 2)
        closures[0]["end_s"] = 102
        blocked = simulate({**self.case, "closures": closures})
        self.assertFalse(blocked["rows"])
        self.assertEqual(blocked["checks"][0]["Voo"], "V1")
        with self.assertRaisesRegex(Invalid, "recurso existente"):
            simulate({**self.case, "closures": [{**closures[0], "to": "ausente"}]})

    def test_width_and_direction(self):
        self.case["links"][0] = {**self.case["links"][0], "max_span_m": 35}
        result = simulate(self.case)
        self.assertEqual(result["checks"][0]["Voo"], "V2")
        self.case["links"][0] = {
            **self.case["links"][0],
            "max_span_m": 45,
            "both": False,
        }
        self.assertEqual(len(simulate(self.case)["checks"]), 2)

    def test_unmodeled_crossing(self):
        self.case["links"].append(
            {"from": "Norte", "to": "Sul", "speed_mps": 10, "max_span_m": 45}
        )
        self.case["nodes"].append({"id": "Fora", "x": 200, "y": 0})
        self.case["links"].append(
            {"from": "Junção", "to": "Fora", "speed_mps": 10, "max_span_m": 45}
        )
        with self.assertRaisesRegex(Invalid, "cruzamento"):
            simulate(self.case)

    def test_alternate_route_at_equal_arrival_times(self):
        nodes = {
            "A": (0, 0),
            "J": (40, 0),
            "N": (70, 20),
            "S": (70, -20),
            "B": (0, -70),
            "K": (40, -70),
        }
        links = [("A", "J"), ("J", "N"), ("J", "S"), ("A", "B"), ("B", "K"), ("K", "S")]
        self.case.update(
            nodes=[{"id": k, "x": x, "y": y} for k, (x, y) in nodes.items()],
            links=[
                {"from": a, "to": b, "speed_mps": 10, "max_span_m": 50}
                for a, b in links
            ],
            stands=[
                {**row, "node": node}
                for row, node in zip(self.case["stands"], ["N", "S"])
            ],
            flights=[
                {
                    **row,
                    "start_s": 100,
                    "end_s": 400 + i * 100,
                    "entry": "A",
                    "exit": "A",
                }
                for i, row in enumerate(self.case["flights"])
            ],
            departure_delays_s=[0],
        )
        self.assertFalse(simulate({**self.case, "paths_per_leg": 1})["rows"])
        result = simulate(self.case)
        self.assertEqual(len(result["rows"]), 2)
        v2 = next(row for row in result["apron"]["movements"] if row["flight"] == "V2")
        self.assertEqual(v2["arrival"], ["A", "B", "K", "S"])
