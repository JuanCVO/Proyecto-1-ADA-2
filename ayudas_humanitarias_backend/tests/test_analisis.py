import json
import unittest
from pathlib import Path

from ayudas_humanitarias_backend.branch_and_bound import branch_and_bound
from ayudas_humanitarias_backend.generador import generate_scenario
from ayudas_humanitarias_backend.optimizer import optimize
from ayudas_humanitarias_backend.scenario import Scenario


SCENARIOS = Path(__file__).resolve().parents[1] / "escenarios"


def load(name: str) -> Scenario:
    return Scenario.model_validate_json((SCENARIOS / name).read_text(encoding="utf-8"))


class BranchAndBoundTests(unittest.TestCase):
    def test_reduced_tree_matches_the_manual_analysis(self):
        tree = branch_and_bound(load("reducida_branch_and_bound.json"))
        nodes = {node["id"]: node for node in tree["nodes"]}

        self.assertAlmostEqual(tree["root_bound"], 5.75 / 12)
        self.assertEqual(nodes[0]["branch_variable"], "x[R1,A1]")
        self.assertEqual(nodes[1]["branch"], "x[R1,A1] <= 2")
        self.assertAlmostEqual(nodes[1]["objective"], 5.5 / 12)
        self.assertEqual(nodes[1]["branch_variable"], "x[R2,A1]")
        self.assertEqual(nodes[2]["status"], "pruned_infeasible")
        self.assertEqual(nodes[3]["status"], "integer")
        self.assertEqual(nodes[4]["status"], "pruned_bound")
        self.assertAlmostEqual(tree["incumbent_value"], 5 / 12)
        self.assertEqual(tree["incumbent"]["x[R1,A1]"], 2)
        self.assertEqual(tree["incumbent"]["x[R2,A1]"], 1)

    def test_manual_tree_agrees_with_the_solver_on_the_small_instance(self):
        scenario = load("pequena.json")
        tree = branch_and_bound(scenario, max_nodes=500)
        solver = optimize(scenario)
        self.assertAlmostEqual(tree["incumbent_value"], solver["objective_value"], places=7)


class GeneratorAndInstanceTests(unittest.TestCase):
    def test_generator_is_reproducible_and_valid(self):
        first = generate_scenario(8, 20, 6, seed=7)
        self.assertEqual(first, generate_scenario(8, 20, 6, seed=7))
        scenario = Scenario.model_validate(first)
        self.assertEqual((len(scenario.centers), len(scenario.zones), len(scenario.aidTypes)),
                         (8, 20, 6))
        self.assertTrue(any(not route.available for route in scenario.routes))
        self.assertTrue(any(not center.active for center in scenario.centers))

    def test_large_instance_meets_the_required_size_and_uses_the_budget(self):
        data = json.loads((SCENARIOS / "grande.json").read_text(encoding="utf-8"))
        scenario = Scenario.model_validate(data)
        self.assertGreaterEqual(len(scenario.centers), 8)
        self.assertGreaterEqual(len(scenario.zones), 20)
        self.assertGreaterEqual(len(scenario.aidTypes), 6)

        result = optimize(scenario)
        self.assertEqual(result["status"], "Optimal")
        self.assertTrue(result["verified"])
        self.assertAlmostEqual(result["transport_cost"], data["transportBudget"], places=4)
        self.assertLess(result["global_coverage"], 1)

        del data["transportBudget"]
        unlimited = optimize(Scenario.model_validate(data))
        self.assertGreater(unlimited["objective_value"], result["objective_value"])

    def test_relative_gap_option(self):
        scenario = load("mediana.json")
        exact = optimize(scenario)
        loose = optimize(scenario, mip_rel_gap=1e-4)
        self.assertEqual(exact["model"]["mip_rel_gap"], 0)
        self.assertGreaterEqual(loose["objective_value"], exact["objective_value"] * (1 - 1e-4))
        with self.assertRaises(ValueError):
            optimize(scenario, mip_rel_gap=1)


if __name__ == "__main__":
    unittest.main()
