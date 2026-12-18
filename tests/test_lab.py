import json
import tempfile
import time
import unittest
from pathlib import Path

from infra import jobs, studies
from infra.core import Store
from infra.domains import apron, networks
from infra.evidence import building, document, geo
from infra.intake import Invalid
from infra.lab import correlation, design_report, metrics, plan, samples, sobol

CONFIG = {
    "method": "grade",
    "low": 1,
    "high": 32,
    "seed": 53,
    "replicas": 8,
    "spread": 20,
    "interest": 8,
    "years": 5,
    "shifts": 365,
    "capex": 1000,
    "maintenance": 200,
    "benefit": 500000,
    "source": "Sintético",
    "seconds": 60,
    "cpu": 100,
    "memory": 256,
}


class Laboratory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Store(Path(tmp.name) / "lab.sqlite")
        self.store.seed()

    def wait(self, test):
        for _ in range(500):
            job = jobs.read(self.store, 1)[0]
            self.assertNotEqual(job["status"], "Falhou", job)
            if test(job):
                return
            time.sleep(0.02)
        self.fail(str(job))

    def test_restart(self):
        jid = jobs.create(self.store, 1, 1, {**CONFIG, "cpu": 40})
        worker = jobs.Worker(self.store)
        worker.start()
        try:
            self.wait(lambda j: j["done"] >= 1)
        finally:
            worker.close()
        old = jobs.read(self.store, 1, jid)
        self.assertLess(old["done"], 32)
        with self.store.connect() as db:
            db.execute("UPDATE jobs SET status='Executando'")
        worker = jobs.Worker(Store(self.store.path))
        worker.start()
        self.addCleanup(worker.close)
        self.assertEqual(jobs.read(self.store, 1, jid)["status"], "Interrompido")
        jobs.change(self.store, 1, jid, "resume")
        self.wait(lambda j: j["status"] == "Concluído")
        current = jobs.read(self.store, 1, jid)
        self.assertEqual(current["trials"][: old["done"]], old["trials"])
        self.assertEqual(len(current["trials"]), 32)
        self.assertEqual(current["robust"], 7)
        self.assertEqual(current["trials"][6]["p95"], 407)

    def test_linked_optimization_and_doe(self):
        sid = studies.add(
            self.store,
            1,
            {
                "kind": "checkin_optimization",
                "title": "Restrições",
                "source": "Sintético",
                "did": 1,
                "params": {
                    "minimum": 6,
                    "maximum": 8,
                    "objective": "cost",
                    "target_s": 450,
                    "rate_cents": 6000,
                    "budget_cents": 180000,
                },
            },
        )
        body = {**CONFIG, "low": 6, "high": 8, "optimization_study": sid}
        self.assertEqual(jobs.preview(self.store, 1, 1, body)["evaluations"], 3)
        with self.assertRaises(Invalid):
            jobs.create(self.store, 1, 1, {**body, "low": 5})
        jid = jobs.create(self.store, 1, 1, body)
        worker = jobs.Worker(self.store)
        worker.start()
        try:
            self.wait(lambda j: j["status"] == "Concluído")
        finally:
            worker.close()
        job = jobs.read(self.store, 1, jid)
        source = studies.read(self.store, 1, sid)["result"]["optimization"][
            "alternatives"
        ]
        self.assertEqual(
            [(t["cost"], t["p95"], t["feasible"]) for t in job["trials"]],
            [
                (a["result"]["cost"], a["result"]["p95"], a["result"]["feasible"])
                for a in source
            ],
        )
        self.assertEqual(job["config"]["optimization"]["id"], sid)
        self.assertEqual(job["robust"], 7)
        cfg, count = plan({**body, "method": "doe", "financial": 10})
        self.assertEqual(count, 3 * 17)
        design = samples(cfg)
        self.assertEqual(len(set(design)), 17)
        self.assertEqual(design[0], (1, 1, 1, 1))
        self.assertIn((0.8, 1.2, 0.9, 1.1), design)
        with self.assertRaises(Invalid):
            jobs.refine(self.store, 1, jid)
        uncertain = jobs.create(
            self.store, 1, 1, {**body, "method": "lhs", "replicas": 4}
        )
        worker = jobs.Worker(self.store)
        worker.start()
        try:
            self.wait(lambda j: j["status"] == "Concluído")
        finally:
            worker.close()
        parent = jobs.read(self.store, 1, uncertain)
        child = jobs.refine(self.store, 1, uncertain)
        refined = jobs.read(self.store, 1, child)
        center = min(
            parent["summary"], key=lambda r: (r["risk"], r["present"], r["desks"])
        )["desks"]
        self.assertEqual(refined["config"]["adaptive_parent"]["center"], center)
        self.assertEqual(refined["config"]["seed"], parent["config"]["seed"] + 1)
        self.assertEqual(refined["config"]["replicas"], 8)
        from infra.transfer import transfer

        target = Store(self.store.path.parent / "target.sqlite")
        target.seed()
        jobs.create(target, 1, 1, CONFIG)
        studies.add(
            target,
            1,
            {
                "kind": "checkin_optimization",
                "title": "Outro",
                "source": "Sintético",
                "did": 1,
                "params": {
                    "minimum": 6,
                    "maximum": 8,
                    "objective": "cost",
                    "target_s": 450,
                    "rate_cents": 6000,
                },
            },
        )
        pid = transfer(self.store.path, target.path, 1)
        new_job = jobs.read(target, pid, jobs.read(target, pid)[0]["id"])
        self.assertNotEqual(new_job["config"]["optimization"]["id"], sid)
        self.assertNotEqual(new_job["config"]["adaptive_parent"]["id"], uncertain)
        self.assertEqual(
            jobs.read(target, pid, new_job["config"]["adaptive_parent"]["id"])[
                "status"
            ],
            "Concluído",
        )
        self.assertEqual(
            studies.read(target, pid, new_job["config"]["optimization"]["id"])["title"],
            "Restrições",
        )

    def test_cancel(self):
        jid = jobs.create(self.store, 1, 1, CONFIG)
        with self.assertRaises(Invalid):
            jobs.change(self.store, 2, jid, "cancel")
        jobs.change(self.store, 1, jid, "cancel")
        self.assertEqual(jobs.read(self.store, 1, jid)["status"], "Cancelado")
        jobs.change(self.store, 1, jid, "resume")
        with self.assertRaises(Invalid):
            jobs.change(self.store, 1, jid, "resume")

    def test_trial_rejects_inconsistent_indicators(self):
        config = {"low": 6, "replicas": 4, "limit": 10}
        output = {
            "desks": 6,
            "replica": 2,
            "p95": 407,
            "feasible": True,
            "passengers": 659,
            "present": 3000.0,
            "net": -200.0,
        }
        jobs.verify_trial(output, config, 1)
        for change in [
            {"p95": 601},
            {"replica": 1},
            {"desks": 7},
            {"net": float("nan")},
        ]:
            with self.assertRaises(Invalid):
                jobs.verify_trial({**output, **change}, config, 1)

    def test_uncertainty(self):
        cfg, _ = plan({**CONFIG, "method": "lhs"})
        values = samples(cfg)
        self.assertEqual(values, samples(cfg))
        for dim in zip(*values):
            self.assertEqual(sorted(int((v - 0.8) * 20) for v in dim), list(range(8)))
        self.assertEqual(
            metrics([0, 2], [1, 3]), {"mae": 1, "rmse": 1, "mape": 50, "excluded": 1}
        )
        with self.store.connect() as db:
            rows = json.loads(
                db.execute("SELECT rows_json FROM datasets").fetchone()[0]
            )
        trials = [
            jobs.evaluate(rows, {"limit": 10, "rate": 5000}, cfg, i, values)
            for i in range(8)
        ]
        self.assertGreater(len({r["p95"] for r in trials}), 1)

    def test_design_report_compares_strata_and_full_grid(self):
        cfg = {**CONFIG, "high": 2, "method": "lhs", "replicas": 8, "financial": 20}
        result = design_report(cfg)
        self.assertEqual(result["evaluations"], 16)
        self.assertEqual(result["reference_grid"], 2 * 8**4)
        self.assertEqual(result["strata"], 8)
        with self.assertRaises(Invalid):
            design_report({**cfg, "high": 64, "replicas": 256})

    def test_time_and_memory_limits(self):
        cfg = {"seconds": 2, "memory": 32}
        self.assertEqual(jobs.time_available(cfg, 1.5, 32 * 1024**2), 0.5)
        with self.assertRaises(TimeoutError):
            jobs.time_available(cfg, 2, 100)
        with self.assertRaises(MemoryError):
            jobs.time_available(cfg, 1, 32 * 1024**2 + 1)

    def test_price_and_investment(self):
        cfg, n = plan(
            {
                **CONFIG,
                "high": 1,
                "interest": 0,
                "shifts": 1,
                "years": 2,
                "benefit": 1000,
                "method": "sensibilidade",
                "financial": 10,
            }
        )
        self.assertEqual(n, 9)
        # Um balcão por quatro horas a R$ 50/h e manutenção de R$ 200/ano.
        # Dois anos de R$ 400 mais investimento inicial de R$ 1.000.
        trials = [
            jobs.evaluate(
                [("A", 0, 10)], {"limit": 10, "rate": 5000}, cfg, i, samples(cfg)
            )
            for i in range(n)
        ]
        self.assertEqual(trials[0]["net"], 200)
        self.assertEqual(
            [t["present"] for t in trials[4:]], [1800, 1720, 1880, 1700, 1900]
        )
        summary = jobs.summarize(trials)[0]
        self.assertEqual(
            (summary["cost05"], summary["cost95"], summary["loss"]), (1700, 1900, 0)
        )
        cfg.update(interest=10, years=1)
        self.assertEqual(
            jobs.evaluate(
                [("A", 0, 10)], {"limit": 10, "rate": 5000}, cfg, 0, samples(cfg)
            )["present"],
            1363.64,
        )
        with self.assertRaises(Invalid):
            plan({**CONFIG, "costClass": "Aprovado externamente"})
        cfg, _ = plan(
            {
                **CONFIG,
                "method": "lhs",
                "financial": 20,
                "costClass": "Orçamento",
                "costReference": "Doc 1",
            }
        )
        self.assertEqual(len(samples(cfg)[0]), 4)
        for dim in zip(*samples(cfg)):
            self.assertEqual(sorted(int((v - 0.8) * 20) for v in dim), list(range(8)))

    def test_dependence_preserves_marginals(self):
        cfg, _ = plan(
            {
                **CONFIG,
                "method": "lhs",
                "high": 1,
                "replicas": 80,
                "distribution": "triangular",
                "dependence": -1,
            }
        )
        dependent = samples(cfg)
        independent = samples({**cfg, "dependence": 0})
        self.assertEqual(dependent, samples(cfg))
        self.assertEqual(
            [sorted(x) for x in zip(*dependent)], [sorted(x) for x in zip(*independent)]
        )
        self.assertLess(correlation(*zip(*dependent)), -0.95)

    def test_sobol_analytic_reference(self):
        cfg, n = plan(
            {
                **CONFIG,
                "method": "global",
                "high": 1,
                "replicas": 256,
                "distribution": "triangular",
            }
        )
        self.assertEqual(n, 1024)
        trials = [{"p95": a + 2 * b, "present": 12} for a, b, _, _ in samples(cfg)]
        result = sobol(cfg, trials)
        for row, expected in zip(result["p95"], [0.2, 0.8]):
            self.assertAlmostEqual(row["first"], expected, delta=0.15)
            self.assertAlmostEqual(row["total"], expected, delta=0.15)
        self.assertIsNone(result["present"][0]["first"])
        self.assertIsNone(sobol(cfg, trials[:-1]))
        with self.assertRaises(Invalid):
            plan({**CONFIG, "method": "global", "dependence": 0.7})

    def test_network_cuts(self):
        cases = [
            ("road", {"lanes": 1, "perLane": 1000}, 1000),
            ("rail", {"tracks": 1, "headway": 120}, 30),
            ("water", {"diameter": 200, "speed": 1}, 31.415),
        ]
        for kind, segment, bound in cases:
            with self.subTest(kind=kind):
                links = [
                    {**segment, "from": a, "to": b, "cost": 20}
                    for a, b in [("A", "B"), ("A", "C"), ("B", "C"), ("C", "D")]
                ]
                result = networks.compare(
                    kind, dict(demand=2000, links=links, **{"from": "A", "to": "D"})
                )
                self.assertEqual(result["capacity"], bound)
                self.assertEqual(
                    [r["Origem"] for r in result["rows"] if r["Corte mínimo"]], ["C"]
                )
                self.assertAlmostEqual(result["gap"], 2000 - bound)

    def test_network_temporal_mass_balance(self):
        plan = [{"minutes": 30, "demand": 14}, {"minutes": 30, "demand": 4}]
        road = networks.balance_profile("road", 10, plan)["rows"]
        self.assertEqual([r["Fila final (veículos)"] for r in road], [2, 0])
        self.assertEqual([r["Atendido (veículos)"] for r in road], [5, 4])
        water = networks.balance_profile("water", 10, plan)["rows"]
        self.assertEqual([r["Volume não entregue (L)"] for r in water], [7200, 0])
        self.assertEqual([r["Atendido (L)"] for r in water], [18000, 7200])

    def test_ifc_overlay_scope(self):
        dummy = {
            "rows": [{"GUID": "parede"}],
            "meshes": [{"name": "parede"}],
            "message": "Modelo sintético.",
        }
        state = self.store.state(1)
        proof = studies.ifc_overlay(dummy, state, {"parede": 7})
        self.assertEqual(proof["links"]["parede"]["p95_seconds"], 407)
        self.assertEqual(dummy["meshes"][0]["waitStatus"], "within")
        with self.assertRaises(Invalid):
            studies.ifc_overlay(dummy, state, {"região ausente": 7})
        with self.assertRaises(Invalid):
            studies.ifc_overlay(dummy, state, {"parede": 71})

    def test_network_expansion(self):
        links = [
            {"from": a, "to": b, "lanes": 1, "perLane": 1000, "cost": 1000}
            for a, b in [("A", "B"), ("B", "C")]
        ]
        improvements = [
            {
                "name": name,
                "from": a,
                "to": b,
                "upgrade": {"lanes": lanes},
                "cost": cost,
            }
            for name, a, b, lanes, cost in [
                ("Entrada", "A", "B", 2, 200),
                ("Saída", "B", "C", 2, 300),
                ("Saída dupla", "B", "C", 3, 500),
            ]
        ]
        cfg = {
            "from": "A",
            "to": "C",
            "demand": 1900,
            "budget": 500,
            "links": links,
            "upgrades": improvements,
        }
        result = networks.compare("road", cfg)
        self.assertEqual(
            (result["selected_capacity"], result["selected_cost"]), (2000, 500)
        )
        efficient = [
            row["Alternativa"] for row in result["rows"] if row["Na fronteira"]
        ]
        self.assertEqual(efficient, ["Rede base", "Entrada + Saída"])
        self.assertEqual(
            networks.compare("road", {**cfg, "budget": 499.99})["selected_capacity"],
            1000,
        )
        with self.assertRaises(Invalid):
            networks.compare(
                "road", {**cfg, "upgrades": [{**improvements[0], "from": "Z"}]}
            )

    def test_domains(self):
        self.assertEqual(networks.road({"lanes": 2, "perLane": 1000})[0], 2000)
        self.assertEqual(networks.rail({"tracks": 2, "headway": 180})[0], 40)
        self.assertAlmostEqual(
            networks.water({"diameter": 1000, "speed": 1})[0], 785.398163, places=5
        )
        with self.assertRaises(Invalid):
            networks.rail({"tracks": 1, "headway": 0})
        data = {
            "flights": [
                {"id": "A", "start": 0, "end": 30, "span": 12},
                {"id": "B", "start": 30, "end": 50, "span": 14},
            ],
            "stands": [{"id": "P1", "width": 16, "cost": 1}],
            "buffer": 0,
        }
        self.assertEqual(len(apron.allocate(data)["rows"]), 2)
        self.assertEqual(apron.allocate({**data, "buffer": 1})["rows"], [])

    def test_documents(self):
        text = b"Exemplo\fO tempo deve ser 5 min"
        row = document(text, ".txt")["rows"][1]
        self.assertEqual((row["Página"], row["Parâmetros"]), (2, "5 min"))
        study = studies.add(
            self.store,
            1,
            {
                "kind": "road",
                "source": "Teste",
                "title": "Rodovia",
                "params": {
                    "demand": 1500,
                    "options": [{"lanes": 1, "perLane": 1100, "cost": 100}],
                },
            },
        )
        with self.assertRaises(Invalid):
            studies.read(self.store, 2, study)
        self.assertEqual(
            studies.read(self.store, 1, study)["result"]["rows"][0][
                "Déficit (veículos/h)"
            ],
            400,
        )
        studies.note(
            self.store,
            1,
            {"rid": 1, "kind": "Comentário", "author": "Ana", "text": "Rever fluxo"},
        )
        self.assertEqual(self.store.state(1)["notes"][0]["text"], "Rever fluxo")

    def test_models(self):
        import ifcopenshell

        model = ifcopenshell.file(schema="IFC4")
        model.create_entity("IfcWall", GlobalId=ifcopenshell.guid.new(), Name="Parede")
        self.assertEqual(
            building(model.to_string().encode())["rows"][0]["Nome"], "Parede"
        )
        feature = {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [-38, -3]},
        }
        result = geo(
            json.dumps(
                {"type": "FeatureCollection", "features": [feature, feature]}
            ).encode()
        )
        self.assertEqual(result["rows"][1]["Interseções anteriores"], "1")
