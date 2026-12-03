import json
import unittest
from copy import deepcopy
from pathlib import Path

from pydantic import ValidationError

from ayudas_humanitarias_backend.model import build_model
from ayudas_humanitarias_backend.optimizer import interpret_solution, optimize
from ayudas_humanitarias_backend.scenario import Scenario


SCENARIOS = Path(__file__).resolve().parents[1] / "escenarios"


class OptimizationTests(unittest.TestCase):
    def setUp(self):
        path = SCENARIOS / "reducida_branch_and_bound.json"
        self.reduced = json.loads(path.read_text(encoding="utf-8"))

    def test_integer_and_relaxed_solutions_match_the_hand_example(self):
        scenario = Scenario.model_validate(self.reduced)
        integer = optimize(scenario)
        relaxed = optimize(scenario, relax=True)

        self.assertEqual(integer["status"], "Optimal")
        self.assertEqual(relaxed["status"], "Optimal")
        self.assertEqual([item["quantity"] for item in integer["shipments"]], [2, 1])
        self.assertAlmostEqual(integer["objective_value"], 5 / 12)
        self.assertAlmostEqual(relaxed["objective_value"], 5.75 / 12)
        for shipment, quantity in zip(relaxed["shipments"], (2.25, 1.25), strict=True):
            self.assertAlmostEqual(shipment["quantity"], quantity)

    def test_positive_capacity_on_disabled_routes_does_not_allow_shipments(self):
        self.reduced["routes"][0]["available"] = False
        self.reduced["centers"].append({
            "id": "C2", "active": False, "dispatchCapacity": 20, "inventory": {"A1": 20},
        })
        self.reduced["routes"].append({
            "id": "R3", "centerId": "C2", "zoneId": "Z1",
            "available": True, "capacity": 20, "cost": 0,
        })
        result = optimize(Scenario.model_validate(self.reduced))
        self.assertEqual([item["route_id"] for item in result["shipments"]], ["R2"])
        self.assertAlmostEqual(result["global_coverage"], 3 / 8)
        self.assertEqual(result["unmet_demand"][0]["quantity"], 4)

    def test_priority_precedes_cost_and_cost_breaks_coverage_ties(self):
        self.reduced["centers"][0]["dispatchCapacity"] = 2
        self.reduced["routes"][0]["cost"] = 100
        only_center = optimize(Scenario.model_validate(self.reduced))
        self.assertEqual(only_center["shipments"][0]["route_id"], "R1")

        self.reduced["centers"].append({
            "id": "C2", "active": True, "dispatchCapacity": 2, "inventory": {"A1": 1},
        })
        self.reduced["routes"].append({
            "id": "R3", "centerId": "C2", "zoneId": "Z1",
            "available": True, "capacity": 2, "cost": 1,
        })
        self.reduced["zones"][0]["demand"]["A1"] = 1
        self.reduced["zones"][1]["demand"] = {}
        result = optimize(Scenario.model_validate(self.reduced))
        self.assertEqual([item["route_id"] for item in result["shipments"]], ["R3"])
        self.assertEqual(result["transport_cost"], 2)

    def test_medium_budget_and_reserves_change_the_solution(self):
        data = json.loads((SCENARIOS / "mediana.json").read_text(encoding="utf-8"))
        limited = optimize(Scenario.model_validate(data))
        base_data = deepcopy(data)
        del base_data["transportBudget"]
        for center in base_data["centers"]:
            center.pop("reserve", None)
        base = optimize(Scenario.model_validate(base_data))

        self.assertEqual(limited["status"], "Optimal")
        self.assertEqual(base["status"], "Optimal")
        self.assertAlmostEqual(limited["transport_cost"], 90000)
        self.assertLess(limited["objective_value"], base["objective_value"])
        self.assertEqual(limited["model"]["variable_count"], 155)
        self.assertEqual(limited["model"]["integer_variable_count"], 124)
        self.assertEqual(limited["model"]["constraint_count"] - base["model"]["constraint_count"], 5)
        remaining = {
            (row["center_id"], row["aid_id"]): row["quantity"]
            for row in limited["remaining_inventory"]
        }
        for center in data["centers"]:
            for aid_id, reserve in center.get("reserve", {}).items():
                self.assertGreaterEqual(remaining[center["id"], aid_id] + 1e-7, reserve)

    def test_legacy_scenario_and_zero_demand(self):
        self.reduced.pop("loadUnit")
        self.reduced["aidTypes"][0].pop("loadPerUnit")
        for zone in self.reduced["zones"]:
            zone["demand"] = {}
        result = optimize(Scenario.model_validate(self.reduced))
        self.assertEqual(result["load_unit"], "UCE")
        self.assertEqual(result["shipments"], [])
        self.assertIsNone(result["global_coverage"])

    def test_invalid_fractional_stock_and_overloaded_route_are_detected(self):
        corrupted = deepcopy(self.reduced)
        corrupted["centers"][0]["inventory"]["A1"] = 7.5
        with self.assertRaises(ValidationError):
            Scenario.model_validate(corrupted)

        scenario = Scenario.model_validate(self.reduced)
        model = build_model(scenario)
        with self.assertRaisesRegex(RuntimeError, "capacidad de R1"):
            interpret_solution(scenario, model, [3, 0, 1, 4], relax=False)


if __name__ == "__main__":
    unittest.main()
