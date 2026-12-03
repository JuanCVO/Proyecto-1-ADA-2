"""Branch and Bound didáctico sobre la etapa de cobertura.

Este módulo no reemplaza al solver de producción (HiGHS mediante
``scipy.optimize.milp``). Sirve para reconstruir, nodo por nodo, el árbol que
se analiza a mano en el informe: cada nodo resuelve la relajación lineal con
las cotas acumuladas por las ramificaciones y se decide si se ramifica o se poda.

Reglas usadas:
- Selección de nodo: búsqueda en profundidad, explorando primero la rama "<=".
- Variable de ramificación: la variable entera más fraccionaria; en caso de
  empate, la de mayor coeficiente en la función objetivo y luego la de menor índice.
- Poda por infactibilidad, por cota (cota del nodo <= incumbente) y por
  integralidad (la relajación ya es entera).
"""
import argparse
import json
import sys
from dataclasses import dataclass, field
from math import floor, isclose
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, milp

from .model import Model, build_model
from .optimizer import optimize
from .scenario import Scenario


INTEGRALITY_TOLERANCE = 1e-6
BOUND_TOLERANCE = 1e-9


@dataclass
class Node:
    id: int
    parent: int | None
    depth: int
    branch: str | None
    lower: np.ndarray = field(repr=False)
    upper: np.ndarray = field(repr=False)
    status: str = "pending"
    objective: float | None = None
    values: dict[str, float] = field(default_factory=dict)
    fractional: list[str] = field(default_factory=list)
    branch_variable: str | None = None
    note: str = ""


def variable_names(model: Model) -> list[str]:
    names = [""] * len(model.cost)
    for (route_id, aid_id), column in model.shipments.items():
        names[column] = f"x[{route_id},{aid_id}]"
    for (zone_id, aid_id), column in model.unmet.items():
        names[column] = f"u[{zone_id},{aid_id}]"
    return names


def solve_relaxation(model: Model, lower: np.ndarray, upper: np.ndarray):
    if np.any(lower > upper):
        return None
    result = milp(
        -model.coverage, constraints=model.constraints, bounds=Bounds(lower, upper),
    )
    if result.status != 0 or result.x is None:
        return None
    return float(-result.fun), result.x


def choose_branch_variable(model: Model, values: np.ndarray) -> int | None:
    best = None
    for column, (value, integer) in enumerate(zip(values, model.integrality)):
        if not integer:
            continue
        fraction = value - floor(value)
        distance = min(fraction, 1 - fraction)
        if distance <= INTEGRALITY_TOLERANCE:
            continue
        key = (distance, abs(model.coverage[column]), -column)
        if best is None or key > best[0]:
            best = (key, column)
    return None if best is None else best[1]


def branch_and_bound(scenario: Scenario, *, max_nodes: int = 100) -> dict:
    model = build_model(scenario)
    names = variable_names(model)
    columns = len(model.cost)
    root = Node(0, None, 0, None, np.zeros(columns), np.full(columns, np.inf))
    nodes = [root]
    stack = [root]
    incumbent_value = -np.inf
    incumbent = None
    incumbent_node = None

    while stack:
        node = stack.pop()
        if len(nodes) > max_nodes:
            node.status = "not_explored"
            node.note = "Se alcanzó el límite de nodos"
            continue
        relaxation = solve_relaxation(model, node.lower, node.upper)
        if relaxation is None:
            node.status = "pruned_infeasible"
            node.note = "La relajación no tiene solución factible"
            continue
        node.objective, values = relaxation
        node.values = {
            names[column]: float(value)
            for column, value in enumerate(values) if abs(value) > INTEGRALITY_TOLERANCE
        }
        node.fractional = [
            names[column] for column, value in enumerate(values)
            if model.integrality[column]
            and abs(value - round(value)) > INTEGRALITY_TOLERANCE
        ]
        if node.objective <= incumbent_value + BOUND_TOLERANCE:
            node.status = "pruned_bound"
            node.note = (
                f"Cota {node.objective:.6f} no supera la incumbente {incumbent_value:.6f}"
            )
            continue
        column = choose_branch_variable(model, values)
        if column is None:
            node.status = "integer"
            node.note = "Solución entera: nueva incumbente"
            incumbent_value = node.objective
            incumbent = values
            incumbent_node = node.id
            continue

        node.status = "branched"
        node.branch_variable = names[column]
        value = values[column]
        down_upper = node.upper.copy()
        down_upper[column] = floor(value)
        up_lower = node.lower.copy()
        up_lower[column] = floor(value) + 1
        down = Node(len(nodes), node.id, node.depth + 1,
                    f"{names[column]} <= {floor(value)}", node.lower, down_upper)
        up = Node(len(nodes) + 1, node.id, node.depth + 1,
                  f"{names[column]} >= {floor(value) + 1}", up_lower, node.upper)
        nodes.extend((down, up))
        # Pila: se apila primero la rama ">=" para explorar antes la rama "<=".
        stack.extend((up, down))

    return {
        "variables": names,
        "integer_variables": [n for n, i in zip(names, model.integrality) if i],
        "root_bound": root.objective,
        "incumbent_value": None if incumbent is None else incumbent_value,
        "incumbent_node": incumbent_node,
        "incumbent": None if incumbent is None else {
            names[c]: float(round(v) if model.integrality[c] else v)
            for c, v in enumerate(incumbent) if abs(v) > INTEGRALITY_TOLERANCE
        },
        "nodes": [
            {
                "id": n.id, "parent": n.parent, "depth": n.depth, "branch": n.branch,
                "status": n.status, "objective": n.objective, "values": n.values,
                "fractional": n.fractional, "branch_variable": n.branch_variable,
                "note": n.note,
            }
            for n in nodes
        ],
    }


STATUS_TEXT = {
    "branched": "Ramificado",
    "integer": "Entero (incumbente)",
    "pruned_bound": "Podado por cota",
    "pruned_infeasible": "Podado por infactibilidad",
    "not_explored": "Sin explorar",
    "pending": "Pendiente",
}


def fmt(value: float | None) -> str:
    return "—" if value is None else f"{value:.6f}"


def to_markdown(tree: dict) -> str:
    rows = [
        "| Nodo | Padre | Restricción añadida | Cota $F$ | Solución de la relajación | Decisión |",
        "|---:|---:|---|---:|---|---|",
    ]
    for node in tree["nodes"]:
        values = ", ".join(f"{k} = {v:g}" for k, v in node["values"].items()) or "—"
        decision = STATUS_TEXT[node["status"]]
        if node["branch_variable"]:
            decision += f" en {node['branch_variable']}"
        rows.append(
            f"| {node['id']} | {node['parent'] if node['parent'] is not None else '—'} "
            f"| {node['branch'] or 'raíz'} | {fmt(node['objective'])} | {values} | {decision} |"
        )
    return "\n".join(rows)


def to_mermaid(tree: dict) -> str:
    lines = ["graph TD"]
    for node in tree["nodes"]:
        label = f"N{node['id']}<br/>F = {fmt(node['objective'])}<br/>{STATUS_TEXT[node['status']]}"
        lines.append(f'  N{node["id"]}["{label}"]')
        if node["parent"] is not None:
            lines.append(f'  N{node["parent"]} -- "{node["branch"]}" --> N{node["id"]}')
    return "\n".join(lines)


def to_text(tree: dict, solver: dict | None) -> str:
    lines = []
    children = {}
    for node in tree["nodes"]:
        children.setdefault(node["parent"], []).append(node)

    def walk(node, prefix):
        head = node["branch"] or "raíz"
        lines.append(f"{prefix}N{node['id']} [{head}] F={fmt(node['objective'])} -> "
                     f"{STATUS_TEXT[node['status']]}"
                     + (f" en {node['branch_variable']}" if node["branch_variable"] else ""))
        if node["values"]:
            lines.append(prefix + "    " + ", ".join(
                f"{k}={v:g}" for k, v in node["values"].items()))
        for child in children.get(node["id"], []):
            walk(child, prefix + "    ")

    walk(tree["nodes"][0], "")
    lines.append("")
    lines.append(f"Cota de la relajación en la raíz: {fmt(tree['root_bound'])}")
    lines.append(f"Mejor solución entera: {fmt(tree['incumbent_value'])} "
                 f"(nodo {tree['incumbent_node']})")
    if tree["incumbent"]:
        lines.append("  " + ", ".join(f"{k}={v:g}" for k, v in tree["incumbent"].items()))
    if tree["root_bound"] and tree["incumbent_value"] is not None:
        gap = (tree["root_bound"] - tree["incumbent_value"]) / tree["root_bound"]
        lines.append(f"Brecha entre la raíz y el óptimo entero: {gap:.2%}")
    lines.append(f"Nodos generados: {len(tree['nodes'])}")
    if solver is not None:
        lines.append("")
        lines.append(f"Solver (HiGHS): estado {solver['status']}, F = {fmt(solver['objective_value'])}")
        lines.append("  " + ", ".join(
            f"x[{s['route_id']},{s['aid_id']}]={s['quantity']:g}" for s in solver["shipments"]))
        if tree["incumbent_value"] is not None:
            same = isclose(tree["incumbent_value"], solver["objective_value"],
                           rel_tol=1e-9, abs_tol=1e-7)
            lines.append("  Coincide con el Branch and Bound: " + ("sí" if same else "no"))
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reconstruye el árbol de Branch and Bound de la etapa de cobertura.")
    parser.add_argument("scenario", type=Path, help="Archivo JSON del escenario")
    parser.add_argument("--format", choices=("text", "markdown", "mermaid", "json"),
                        default="text")
    parser.add_argument("--max-nodes", type=int, default=100)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        scenario = Scenario.model_validate_json(args.scenario.read_text(encoding="utf-8-sig"))
        tree = branch_and_bound(scenario, max_nodes=args.max_nodes)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    if args.format == "markdown":
        print(to_markdown(tree))
    elif args.format == "mermaid":
        print(to_mermaid(tree))
    elif args.format == "json":
        print(json.dumps(tree, ensure_ascii=False, indent=2))
    else:
        print(to_text(tree, optimize(scenario)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
