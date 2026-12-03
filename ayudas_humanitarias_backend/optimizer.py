from collections import defaultdict
from math import fsum, isclose, isfinite
from time import perf_counter

import numpy as np
from scipy.optimize import LinearConstraint, milp
from scipy.sparse import csc_array

from .model import Model, build_model, coverage_weights
from .scenario import Scenario


ABS_TOLERANCE = 1e-7
STATUSES = {
    0: "Optimal", 1: "LimitReached", 2: "Infeasible",
    3: "Unbounded", 4: "SolverError",
}


def close(left: float, right: float) -> bool:
    return isclose(left, right, rel_tol=1e-9, abs_tol=ABS_TOLERANCE)


def check_maximum(actual: float, maximum: float, label: str):
    if actual > maximum and not close(actual, maximum):
        raise RuntimeError(f"La solución supera el límite de {label}")


def node_count(solution, relax: bool) -> int | None:
    """Nodos de Branch and Bound que HiGHS exploró en una etapa entera."""
    nodes = getattr(solution, "mip_node_count", None)
    return None if relax or nodes is None else int(nodes)


def mean(values: list[float]) -> float | None:
    return fsum(values) / len(values) if values else None


def interpret_solution(scenario: Scenario, model: Model, values, relax: bool) -> dict:
    """Comprueba la solución con los datos originales y reúne los resultados."""
    quantities = []
    for value, integer in zip(values, model.integrality):
        value = float(value)
        if not isfinite(value) or value < -ABS_TOLERANCE:
            raise RuntimeError("La solución contiene una cantidad inválida")
        if integer and not relax:
            if not isclose(value, round(value), rel_tol=0, abs_tol=ABS_TOLERANCE):
                raise RuntimeError("La solución fracciona una ayuda indivisible")
            value = round(value)
        quantities.append(max(0, value))

    aids = {aid.id: aid for aid in scenario.aidTypes}
    centers = {center.id: center for center in scenario.centers}
    routes = {route.id: route for route in scenario.routes}
    sent = defaultdict(float)
    received = defaultdict(float)
    load_by_route = defaultdict(float)
    load_by_center = defaultdict(float)
    shipments = []
    for (route_id, aid_id), column in model.shipments.items():
        quantity = quantities[column]
        if not quantity:
            continue
        route = routes[route_id]
        if not route.available or not centers[route.centerId].active:
            raise RuntimeError(f"La solución utiliza una ruta inhabilitada ({route_id})")
        load = quantity * aids[aid_id].loadPerUnit
        sent[route.centerId, aid_id] += quantity
        received[route.zoneId, aid_id] += quantity
        load_by_route[route_id] += load
        load_by_center[route.centerId] += load
        shipments.append({
            "route_id": route_id, "aid_id": aid_id, "quantity": quantity,
            "center_id": route.centerId, "zone_id": route.zoneId,
        })

    routes_used = []
    for route_id, load in load_by_route.items():
        route = routes[route_id]
        check_maximum(load, route.capacity, f"capacidad de {route_id}")
        routes_used.append({
            "route_id": route_id, "center_id": route.centerId, "zone_id": route.zoneId,
            "load": load, "cost": route.cost * load,
        })
    total_cost = fsum(route["cost"] for route in routes_used)
    if scenario.transportBudget is not None:
        check_maximum(total_cost, scenario.transportBudget, "presupuesto de transporte")

    remaining = []
    for center in scenario.centers:
        check_maximum(load_by_center[center.id], center.dispatchCapacity, f"despacho de {center.id}")
        for aid_id in aids:
            stock = center.inventory.get(aid_id, 0)
            dispatched = sent[center.id, aid_id]
            reserve = center.reserve.get(aid_id, 0)
            check_maximum(dispatched, stock, f"inventario de {center.id}/{aid_id}")
            check_maximum(dispatched, stock - reserve, f"reserva de {center.id}/{aid_id}")
            remaining.append({
                "center_id": center.id, "aid_id": aid_id,
                "quantity": max(0, stock - dispatched),
            })

    receipts = []
    shortages = []
    zone_coverage = []
    total_demand = defaultdict(float)
    total_received = defaultdict(float)
    for zone in scenario.zones:
        ratios = []
        for aid_id in aids:
            key = (zone.id, aid_id)
            demand = zone.demand.get(aid_id, 0)
            delivered = received[key]
            shortage = quantities[model.unmet[key]]
            check_maximum(delivered, demand, f"demanda de {zone.id}/{aid_id}")
            if not close(delivered + shortage, demand):
                raise RuntimeError(f"El balance de demanda de {zone.id}/{aid_id} es inválido")
            receipts.append({
                "zone_id": zone.id, "aid_id": aid_id, "quantity": delivered,
                "demand": demand,
            })
            if shortage:
                shortages.append({"zone_id": zone.id, "aid_id": aid_id, "quantity": shortage})
            if demand > 0:
                ratios.append(min(1, delivered / demand))
            total_demand[aid_id] += demand
            total_received[aid_id] += delivered
        zone_coverage.append({"zone_id": zone.id, "coverage": mean(ratios)})

    aid_coverage = [
        {
            "aid_id": aid_id,
            "coverage": min(1, total_received[aid_id] / total_demand[aid_id])
            if total_demand[aid_id] else None,
        }
        for aid_id in aids
    ]
    score = fsum(weight * received[key] for key, weight in coverage_weights(scenario).items())
    global_ratios = [item["coverage"] for item in aid_coverage if item["coverage"] is not None]
    return {
        "objective_value": score,
        "global_coverage": mean(global_ratios),
        "coverage_by_zone": zone_coverage,
        "coverage_by_aid": aid_coverage,
        "shipments": shipments,
        "receipts": receipts,
        "unmet_demand": shortages,
        "routes_used": routes_used,
        "transport_cost": total_cost,
        "remaining_inventory": remaining,
        "verified": True,
    }


def optimize(
    scenario: Scenario, *, relax: bool = False, time_limit: float = 30, mip_rel_gap: float = 0,
) -> dict:
    """Resuelve las dos etapas. Con mip_rel_gap > 0, "Optimal" significa óptimo
    dentro de esa brecha relativa; el valor por defecto exige el óptimo exacto."""
    if not isfinite(time_limit) or time_limit <= 0:
        raise ValueError("El límite de tiempo por etapa debe ser positivo y finito")
    if not isfinite(mip_rel_gap) or not 0 <= mip_rel_gap < 1:
        raise ValueError("La brecha relativa debe estar en el intervalo [0, 1)")

    model = build_model(scenario)
    options = {"time_limit": time_limit, "mip_rel_gap": mip_rel_gap}
    integrality = None if relax else model.integrality
    stats = {
        "variable_count": len(model.cost),
        "integer_variable_count": 0 if relax else int(np.count_nonzero(model.integrality)),
        "constraint_count": model.constraints.A.shape[0],
        "cost_constraint_count": None,
        "solve_time_seconds": 0.0,
        "coverage_time_seconds": 0.0,
        "cost_time_seconds": None,
        "mip_rel_gap": None if relax else mip_rel_gap,
        "coverage_mip_nodes": None,
        "cost_mip_nodes": None,
    }
    result = {
        "currency": scenario.currency, "load_unit": scenario.loadUnit,
        "relaxation": relax, "model": stats,
        "coverage_status": "Optimal", "cost_status": None,
    }
    if model.cost.size == 0:
        return {**result, "status": "Optimal", **interpret_solution(scenario, model, [], relax)}

    start = perf_counter()
    coverage = milp(
        -model.coverage, integrality=integrality, constraints=model.constraints, options=options,
    )
    stats["solve_time_seconds"] = stats["coverage_time_seconds"] = perf_counter() - start
    stats["coverage_mip_nodes"] = node_count(coverage, relax)
    result["coverage_status"] = STATUSES[coverage.status]
    if coverage.x is None:
        return {**result, "status": result["coverage_status"], "verified": False}

    chosen = interpret_solution(scenario, model, coverage.x, relax)
    status = "Feasible"
    if coverage.status == 0:
        status = "Optimal"
        if np.any(model.coverage) and np.any(model.cost):
            best_score = chosen["objective_value"]
            coverage_floor = LinearConstraint(csc_array(model.coverage.reshape(1, -1)), best_score, np.inf)
            stats["cost_constraint_count"] = stats["constraint_count"] + 1
            start = perf_counter()
            cost = milp(
                model.cost, integrality=integrality,
                constraints=(model.constraints, coverage_floor), options=options,
            )
            stats["cost_time_seconds"] = perf_counter() - start
            stats["solve_time_seconds"] += stats["cost_time_seconds"]
            stats["cost_mip_nodes"] = node_count(cost, relax)
            result["cost_status"] = STATUSES[cost.status]
            if cost.x is not None:
                candidate = interpret_solution(scenario, model, cost.x, relax)
                if candidate["objective_value"] < best_score and not close(
                    candidate["objective_value"], best_score
                ):
                    raise RuntimeError("La etapa de costo redujo la cobertura óptima")
                if candidate["transport_cost"] <= chosen["transport_cost"]:
                    chosen = candidate
            if cost.status != 0:
                status = "Feasible"

    return {**result, "status": status, **chosen}
