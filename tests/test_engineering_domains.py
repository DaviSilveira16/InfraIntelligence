import json
import unittest
from math import pi

from infra.core import ROOT
from infra.domains import hydraulics, rail_timetable, routes
from infra.domains.staffing import optimize
from infra.domains.surrogate import ScheduleSurrogate
from infra.evidence import simplify_mesh
from infra.intake import Invalid, parse


def fixture(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf8"))


class EngineeringDomains(unittest.TestCase):
    def test_route_cost_and_crossing_ground_profile(self):
        a = {
            "name": "R",
            "xyz": [[0, 0, 0], [100, 0, 0]],
            "ground": [-2, 2],
            "kmh": 60,
            "costPerMeter": 10,
        }
        config = {
            "routes": [a],
            "limits": {"maxCapex": 3500},
            "earthworks": {"widthM": 10, "cutCostPerM3": 2, "fillCostPerM3": 3},
        }
        row = routes.route(config)["rows"][0]
        # The difference between terrain and alignment crosses zero halfway.
        self.assertEqual(
            (row["Corte (m³)"], row["Aterro (m³)"], row["Custo (R$)"]), (500, 500, 3500)
        )
        self.assertEqual(row["Situação"], "Na fronteira")
        self.assertEqual(routes.radius((0, 0), (3, 0), (3, 4)), 2.5)
        budget = {**config, "limits": {"maxCapex": 3499.99}}
        self.assertEqual(routes.route(budget)["rows"][0]["Limites excedidos"], "CAPEX")
        with self.assertRaisesRegex(Invalid, "Extremidades"):
            routes.route(
                {
                    **config,
                    "endpointToleranceM": 0,
                    "routes": [
                        a,
                        {**a, "name": "Outro", "xyz": [[0, 0, 0], [100, 0, 1]]},
                    ],
                }
            )

    def test_reference_route_ranking(self):
        result = routes.route(fixture("tracados-sinteticos.json"))
        self.assertEqual(
            [r["Situação"] for r in result["rows"]],
            ["Viável dominado", "Na fronteira", "Inviável"],
        )
        self.assertIn("rampa", result["rows"][2]["Limites excedidos"])
        self.assertIn("Variante sul", result["message"])
        first = result["sensitivity"][0]
        self.assertLess(
            first["Viagens anuais − variação (R$)"],
            first["Viagens anuais nominais (R$)"],
        )

    def test_hydraulic_balance_and_threshold(self):
        cfg = fixture("rede-hidraulica-sintetica.json")
        result = hydraulics.assess(cfg)
        self.assertEqual(result["selected"], "Reforço de 250 mm")
        # Verificação independente de vazão em T1 e perda de carga no trecho reforçado.
        rows = {r["Trecho"]: r for r in result["details"]["rows"]}
        self.assertEqual(rows["T1"]["Vazão imposta (L/s)"], 25.65)
        speed = 0.02565 / (pi * 0.25**2 / 4)
        expected = (0.022 * 500 / 0.25 + 1) * speed**2 / (2 * 9.80665)
        self.assertAlmostEqual(rows["T1"]["Perda de carga (m)"], expected, places=4)
        self.assertAlmostEqual(
            rows["T1"]["Carga de pressão a jusante (m)"], 40 - expected - 24, places=4
        )
        with self.assertRaisesRegex(Invalid, "desconectados"):
            hydraulics.assess({**cfg, "pipes": cfg["pipes"][1:]})

    def test_timetable_single_track_release(self):
        cfg = fixture("grade-ferroviaria-sintetica.json")
        result = rail_timetable.compare(cfg)
        self.assertEqual(result["selected"], "Partida ajustada")
        self.assertEqual(result["checks"][0]["Recurso"], "NO")
        self.assertEqual(
            (result["checks"][0]["Início (s)"], result["checks"][0]["Fim (s)"]),
            (210, 300),
        )
        self.assertEqual(result["rows"][2]["Trens fora da meta"], 1)
        double = {
            **cfg,
            "sections": [{**cfg["sections"][0], "tracks": 2}, cfg["sections"][1]],
        }
        self.assertEqual(rail_timetable.compare(double)["selected"], "Nominal")

    def test_timetable_platform_capacity(self):
        train = {
            "from": "Norte",
            "path": [{"section": "NO", "dwell_s": 60}],
            "departure_s": 100,
        }
        cfg = fixture("grade-ferroviaria-sintetica.json")
        cfg["sections"] = [{**cfg["sections"][0], "release_s": 0}]
        # A trafegabilidade de plataformas é conferida separadamente das seções.
        cfg["stations"].append({"id": "Leste", "platforms": 1})
        cfg["sections"].append(
            {
                "id": "LO",
                "from": "Leste",
                "to": "Oeste",
                "tracks": 1,
                "running_s": 160,
                "release_s": 0,
            }
        )
        cfg["trains"] = [
            {**train, "id": "T1"},
            {
                **train,
                "id": "T2",
                "from": "Leste",
                "path": [{"section": "LO", "dwell_s": 60}],
            },
        ]
        cfg["plans"] = [{"name": "Nominal", "shifts_s": {}}]
        result = rail_timetable.compare(cfg)
        self.assertEqual(result["checks"][0]["Tipo"], "Plataforma")
        self.assertEqual(result["checks"][0]["Início (s)"], 280)

    def test_surrogate_validation_budget(self):
        params = {
            "arrivals": [8, 14, 6],
            "rates": [10, 15, 10],
            "maximum": 3,
            "capacity": 6,
            "queueLimit": 15,
            "penalty": 2,
            "seed": 12,
            "budget": 32,
            "method": "bayes",
        }
        result = optimize(params)
        row = result["details"]["rows"][0]
        self.assertEqual(row["Escalas reservadas"], 8)
        self.assertEqual(row["Escalas de ajuste"] + row["Escalas reservadas"], 32)
        self.assertTrue(row["MAE do modelo (R$)"] >= 0)
        model = ScheduleSurrogate([(0, 0), (1, 0), (0, 1), (1, 1)], [2, 3, 4, 5], 1)
        prediction, _ = model.predict([(1, 1)])
        self.assertAlmostEqual(prediction[0], 5, places=4)
        with self.assertRaises(Invalid):
            model.predict([(2, 1)])
        exact = optimize({**params, "method": "auto_pareto"})
        self.assertEqual(exact["chosen_method"], "enumerate")
        weighted = optimize({**params, "method": "auto"})
        self.assertEqual(weighted["chosen_method"], "milp")
        self.assertEqual(
            weighted["rows"][0]["Objetivo (R$)"], exact["rows"][0]["Objetivo (R$)"]
        )

    def test_mesh_clustering_reports_bound_and_preserves_remaining_faces(self):
        vertices = [0, 0, 0, 0.001, 0, 0, 1, 0, 0, 0, 1, 0]
        faces = [0, 1, 2, 1, 2, 3]
        simple, indices, error = simplify_mesh(vertices, faces, 0.01)
        self.assertEqual(indices, [0, 1, 2])
        self.assertEqual(simple, [0, 0, 0, 1, 0, 0, 0, 1, 0])
        self.assertAlmostEqual(error, 0.001)
        self.assertLess(error, 0.01)

    def test_absolute_times_preserve_elapsed_order(self):
        mapping = {
            "fields": ["id", "inicio", "duracao"],
            "unit": "min",
            "arrival": "iso8601",
            "start": "2026-12-17T06:00:00-03:00",
        }
        raw = b"id,inicio,duracao\nA,2026-12-17T06:45:00-03:00,2\nB,2026-12-17T09:46:00Z,3\n"
        result, _ = parse("chegadas.csv", raw, mapping)
        self.assertEqual(result, [("A", 2700, 120), ("B", 2760, 180)])
        with self.assertRaises(Invalid) as context:
            parse("chegadas.csv", raw.replace(b"09:46:00Z", b"09:46:00"), mapping)
        self.assertIn("fuso", context.exception.issues[0])
        with self.assertRaisesRegex(Invalid, "06:00:00"):
            parse("chegadas.csv", raw, {**mapping, "start": "2026-12-17T10:00:00Z"})
