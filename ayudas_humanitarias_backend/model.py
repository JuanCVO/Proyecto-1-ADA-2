from collections import defaultdict
from dataclasses import dataclass
from math import fsum

import numpy as np
from scipy.optimize import LinearConstraint
from scipy.sparse import coo_array

from .scenario import Scenario


@dataclass
class Model:
    shipments: dict[tuple[str, str], int]
    unmet: dict[tuple[str, str], int]
    integrality: np.ndarray
    coverage: np.ndarray
    cost: np.ndarray
    constraints: LinearConstraint


def coverage_weights(scenario: Scenario) -> dict[tuple[str, str], float]:
    weights = {priority.id: priority.weight for priority in scenario.priorities}
    totals = {
        aid.id: fsum(
            weights[zone.priorityId] * zone.demand.get(aid.id, 0)
            for zone in scenario.zones
        )
        for aid in scenario.aidTypes
    }
    demanded_aids = sum(total > 0 for total in totals.values())
    return {
        (zone.id, aid_id): (weights[zone.priorityId] / totals[aid_id]) / demanded_aids
        for zone in scenario.zones
        for aid_id, demand in zone.demand.items()
        if demand > 0
    }


def build_model(scenario: Scenario) -> Model:
    aids = {aid.id: aid for aid in scenario.aidTypes}
    active_centers = {center.id for center in scenario.centers if center.active}
    routes = [
        route for route in scenario.routes
        if route.available and route.centerId in active_centers
    ]
    routes_from = defaultdict(list)
    routes_to = defaultdict(list)
    for route in routes:
        routes_from[route.centerId].append(route)
        routes_to[route.zoneId].append(route)

    shipments = {
        (route.id, aid_id): column
        for column, (route, aid_id) in enumerate(
            (route, aid_id) for route in routes for aid_id in aids
        )
    }
    unmet = {
        (zone.id, aid_id): column
        for column, (zone, aid_id) in enumerate(
            ((zone, aid_id) for zone in scenario.zones for aid_id in aids),
            start=len(shipments),
        )
    }
    columns = len(shipments) + len(unmet)
    integrality = np.zeros(columns, dtype=np.uint8)
    coverage = np.zeros(columns)
    cost = np.zeros(columns)
    weights = coverage_weights(scenario)
    for route in routes:
        for aid_id, aid in aids.items():
            column = shipments[route.id, aid_id]
            integrality[column] = aid.indivisible
            coverage[column] = weights.get((route.zoneId, aid_id), 0)
            cost[column] = route.cost * aid.loadPerUnit
    for (_, aid_id), column in unmet.items():
        integrality[column] = aids[aid_id].indivisible

    row_indices = []
    col_indices = []
    values = []
    lower = []
    upper = []

    def add_row(terms, maximum, minimum=-np.inf):
        row = len(upper)
        for column, coefficient in terms:
            if coefficient:
                row_indices.append(row)
                col_indices.append(column)
                values.append(coefficient)
        lower.append(minimum)
        upper.append(maximum)

    # Inventario, despacho y reserva de los centros activos.
    for center in scenario.centers:
        if not center.active:
            continue
        outgoing = routes_from[center.id]
        for aid_id in aids:
            inventory = center.inventory.get(aid_id, 0)
            add_row(((shipments[route.id, aid_id], 1) for route in outgoing), inventory)
            reserve = center.reserve.get(aid_id, 0)
            if reserve:
                add_row(
                    ((shipments[route.id, aid_id], 1) for route in outgoing),
                    inventory - reserve,
                )
        add_row(
            (
                (shipments[route.id, aid_id], aid.loadPerUnit)
                for route in outgoing for aid_id, aid in aids.items()
            ),
            center.dispatchCapacity,
        )

    for route in routes:
        add_row(
            ((shipments[route.id, aid_id], aid.loadPerUnit) for aid_id, aid in aids.items()),
            route.capacity,
        )

    # La no negatividad del faltante impide exceder la demanda.
    for zone in scenario.zones:
        for aid_id in aids:
            demand = zone.demand.get(aid_id, 0)
            terms = [(shipments[route.id, aid_id], 1) for route in routes_to[zone.id]]
            terms.append((unmet[zone.id, aid_id], 1))
            add_row(terms, demand, demand)

    if scenario.transportBudget is not None:
        add_row(enumerate(cost), scenario.transportBudget)

    matrix = coo_array(
        (values, (row_indices, col_indices)),
        shape=(len(upper), columns),
        dtype=float,
    ).tocsc()
    return Model(
        shipments, unmet, integrality, coverage, cost,
        LinearConstraint(matrix, lower, upper),
    )
