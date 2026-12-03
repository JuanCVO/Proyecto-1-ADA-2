"""Experimentos computacionales para el informe.

Ejecuta las instancias de prueba y una serie de escalamiento generada, y
reporta en Markdown las métricas exigidas por el enunciado: variables,
restricciones, tiempo, valor objetivo, cobertura y demanda no satisfecha.

Uso:
    python -m ayudas_humanitarias_backend.benchmark --repeats 5 --scaling --json resultados.json
"""
import argparse
import json
import platform
import sys
from collections import defaultdict
from math import fsum
from pathlib import Path
from statistics import median
from time import perf_counter

import scipy

from .generador import generate_scenario
from .model import build_model
from .optimizer import optimize
from .scenario import Scenario


SCENARIOS = Path(__file__).resolve().parent / "escenarios"
INSTANCES = [
    ("Reducida (B&B)", "reducida_branch_and_bound.json"),
    ("Pequeña", "pequena.json"),
    ("Mediana", "mediana.json"),
    ("Grande", "grande.json"),
]
# (centros, zonas, tipos de ayuda); semilla fija para que la serie sea reproducible.
SCALING = [(5, 12, 5), (10, 25, 7), (15, 50, 8), (20, 100, 8), (30, 200, 8)]
SCALING_SEED = 2026


def dec(value, digits=3):
    """Número con coma decimal, como en el resto del informe."""
    if value is None:
        return "—"
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def pct(value, digits=2):
    return "—" if value is None else dec(100 * value, digits) + " %"


def size(scenario: Scenario) -> dict:
    active = {c.id for c in scenario.centers if c.active}
    return {
        "centers": len(scenario.centers),
        "active_centers": len(active),
        "zones": len(scenario.zones),
        "aid_types": len(scenario.aidTypes),
        "routes": len(scenario.routes),
        "usable_routes": sum(r.available and r.centerId in active for r in scenario.routes),
    }


def demand_summary(scenario: Scenario, result: dict) -> dict:
    """Demanda atendida y pendiente, por ayuda (en su unidad) y en unidades de carga."""
    load = {aid.id: aid.loadPerUnit for aid in scenario.aidTypes}
    demand = defaultdict(float)
    delivered = defaultdict(float)
    for row in result["receipts"]:
        demand[row["aid_id"]] += row["demand"]
        delivered[row["aid_id"]] += row["quantity"]
    unmet = {aid: demand[aid] - delivered[aid] for aid in demand}
    demand_load = fsum(demand[a] * load[a] for a in demand)
    unmet_load = fsum(unmet[a] * load[a] for a in unmet)
    return {
        "demand_by_aid": dict(demand),
        "delivered_by_aid": dict(delivered),
        "unmet_by_aid": unmet,
        "demand_load": demand_load,
        "unmet_load": unmet_load,
        "load_coverage": 1 - unmet_load / demand_load if demand_load else None,
        "unmet_pairs": len(result["unmet_demand"]),
    }


def run(scenario: Scenario, repeats: int, **options) -> dict:
    """Ejecuta el pipeline completo varias veces y conserva las medianas de tiempo."""
    runs = []
    for _ in range(repeats):
        start = perf_counter()
        result = optimize(scenario, **options)
        runs.append((perf_counter() - start, result))
    result = runs[-1][1]
    model = result["model"]
    times = {
        "pipeline": median(t for t, _ in runs),
        "solver": median(r["model"]["solve_time_seconds"] for _, r in runs),
        "coverage": median(r["model"]["coverage_time_seconds"] for _, r in runs),
    }
    cost_times = [r["model"]["cost_time_seconds"] for _, r in runs]
    times["cost"] = median(cost_times) if None not in cost_times else None
    return {"result": result, "model": model, "times": times}


def instance_experiment(label: str, path: Path, repeats: int, time_limit: float) -> dict:
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    scenario = Scenario.model_validate(raw)
    milp_run = run(scenario, repeats, time_limit=time_limit)
    lp_run = run(scenario, repeats, relax=True, time_limit=time_limit)
    result = milp_run["result"]
    entry = {
        "label": label, "file": path.name, "size": size(scenario),
        "load_unit": scenario.loadUnit, "currency": scenario.currency,
        "budget": scenario.transportBudget,
        "status": result["status"], "model": milp_run["model"], "times": milp_run["times"],
        "objective_value": result.get("objective_value"),
        "global_coverage": result.get("global_coverage"),
        "transport_cost": result.get("transport_cost"),
        "routes_used": len(result.get("routes_used", [])),
        "lp": {
            "objective_value": lp_run["result"].get("objective_value"),
            "times": lp_run["times"],
        },
    }
    if result.get("verified"):
        entry["demand"] = demand_summary(scenario, result)
        entry["aid_names"] = {aid["id"]: aid.get("name", aid["id"]) for aid in raw["aidTypes"]}
    return entry


def scaling_experiment(time_limit: float, gaps: tuple[float, ...]) -> list[dict]:
    rows = []
    for centers, zones, aids in SCALING:
        scenario = Scenario.model_validate(
            generate_scenario(centers, zones, aids, seed=SCALING_SEED))
        start = perf_counter()
        model = build_model(scenario)
        build_time = perf_counter() - start
        row = {
            "size": size(scenario), "build_seconds": build_time,
            "variables": len(model.cost),
            "integer_variables": int(model.integrality.sum()),
            "constraints": model.constraints.A.shape[0],
            "nonzeros": int(model.constraints.A.nnz),
            "runs": {},
        }
        lp = run(scenario, 1, relax=True, time_limit=time_limit)
        row["lp"] = {"objective_value": lp["result"].get("objective_value"), "times": lp["times"]}
        for gap in gaps:
            exp = run(scenario, 1, time_limit=time_limit, mip_rel_gap=gap)
            row["runs"][str(gap)] = {
                "status": exp["result"]["status"],
                "coverage_status": exp["result"]["coverage_status"],
                "cost_status": exp["result"]["cost_status"],
                "objective_value": exp["result"].get("objective_value"),
                "transport_cost": exp["result"].get("transport_cost"),
                "model": exp["model"], "times": exp["times"],
            }
            print(f"  serie {centers}x{zones}x{aids} brecha {gap}: "
                  f"{exp['result']['status']} en {exp['times']['pipeline']:.2f} s",
                  file=sys.stderr, flush=True)
        rows.append(row)
    return rows


def markdown(report: dict) -> str:
    out = []
    env = report["environment"]
    out.append(f"Entorno: Python {env['python']}, SciPy {env['scipy']} (HiGHS), "
               f"{env['platform']}. Tiempos: mediana de {report['repeats']} ejecuciones.\n")

    out.append("### Tamaño de las instancias y del modelo\n")
    out.append("| Instancia | Centros (activos) | Zonas | Ayudas | Rutas (utilizables) "
               "| Variables (enteras) | Restricciones cobertura / costo |")
    out.append("|---|---:|---:|---:|---:|---:|---:|")
    for e in report["instances"]:
        s, m = e["size"], e["model"]
        out.append(
            f"| {e['label']} | {s['centers']} ({s['active_centers']}) | {s['zones']} "
            f"| {s['aid_types']} | {s['routes']} ({s['usable_routes']}) "
            f"| {m['variable_count']} ({m['integer_variable_count']}) "
            f"| {m['constraint_count']} / {m['cost_constraint_count'] or '—'} |")

    out.append("\n### Resultados de la optimización\n")
    out.append("| Instancia | Estado | Tiempo solver (s) cobertura + costo | Tiempo total (s) "
               "| $F^*$ | Cobertura global | Cobertura en carga | Demanda no satisfecha (carga) "
               "| Costo | Rutas usadas | Nodos HiGHS |")
    out.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for e in report["instances"]:
        t, m, d = e["times"], e["model"], e.get("demand", {})
        out.append(
            f"| {e['label']} | {e['status']} | {dec(t['coverage'])} + {dec(t['cost'])} "
            f"| {dec(t['pipeline'])} | {dec(e['objective_value'], 6)} "
            f"| {pct(e['global_coverage'])} | {pct(d.get('load_coverage'))} "
            f"| {dec(d.get('unmet_load'), 2)} {e['load_unit']} "
            f"| {dec(e['transport_cost'], 0)} {e['currency']} | {e['routes_used']} "
            f"| {m['coverage_mip_nodes']} / {m['cost_mip_nodes']} |")

    out.append("\n### Demanda no satisfecha por tipo de ayuda\n")
    for e in report["instances"]:
        d = e.get("demand")
        if not d:
            continue
        out.append(f"**{e['label']}**\n")
        out.append("| Ayuda | Demanda | Entregado | No satisfecha | Cobertura |")
        out.append("|---|---:|---:|---:|---:|")
        for aid, demand in d["demand_by_aid"].items():
            delivered = d["delivered_by_aid"][aid]
            out.append(f"| {e['aid_names'].get(aid, aid)} | {dec(demand, 2)} "
                       f"| {dec(delivered, 2)} | {dec(d['unmet_by_aid'][aid], 2)} "
                       f"| {pct(delivered / demand if demand else None)} |")
        out.append("")

    out.append("### Relajación lineal frente al modelo entero\n")
    out.append("| Instancia | $F$ relajación | $F^*$ entero | Brecha relativa | Tiempo LP (s) "
               "| Tiempo MILP (s) |")
    out.append("|---|---:|---:|---:|---:|---:|")
    for e in report["instances"]:
        lp, ip = e["lp"]["objective_value"], e["objective_value"]
        gap = (lp - ip) / lp if lp else None
        out.append(f"| {e['label']} | {dec(lp, 6)} | {dec(ip, 6)} | {pct(gap, 4)} "
                   f"| {dec(e['lp']['times']['solver'])} | {dec(e['times']['solver'])} |")

    if report.get("scaling"):
        gaps = list(report["scaling"][0]["runs"])
        out.append(f"\n### Serie de escalamiento (semilla {SCALING_SEED}, límite de "
                   f"{dec(report['time_limit'], 0)} s por etapa)\n")
        header = ("| Centros × zonas × ayudas | Variables (enteras) | Restricciones | No ceros "
                  "| Tiempo LP (s) ")
        align = "|---|---:|---:|---:|---:"
        for gap in gaps:
            header += f"| Brecha {gap}: estado | tiempo (s) | nodos "
            align += "|---|---:|---:"
        out.append(header + "|")
        out.append(align + "|")
        for row in report["scaling"]:
            s = row["size"]
            line = (f"| {s['centers']} × {s['zones']} × {s['aid_types']} "
                    f"| {row['variables']} ({row['integer_variables']}) | {row['constraints']} "
                    f"| {row['nonzeros']} | {dec(row['lp']['times']['solver'])} ")
            for gap in gaps:
                r = row["runs"][gap]
                nodes = f"{r['model']['coverage_mip_nodes']} / {r['model']['cost_mip_nodes']}"
                line += f"| {r['status']} | {dec(r['times']['solver'])} | {nodes} "
            out.append(line + "|")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Ejecuta los experimentos computacionales.")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--time-limit", type=float, default=120)
    parser.add_argument("--scaling", action="store_true", help="Incluye la serie de escalamiento")
    parser.add_argument("--json", type=Path, help="Guarda los datos completos en JSON")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    report = {
        "environment": {
            "python": platform.python_version(), "scipy": scipy.__version__,
            "platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "processor": platform.processor(),
        },
        "repeats": args.repeats, "time_limit": args.time_limit,
        "instances": [],
    }
    for label, file in INSTANCES:
        print(f"  {label}…", file=sys.stderr, flush=True)
        report["instances"].append(
            instance_experiment(label, SCENARIOS / file, args.repeats, args.time_limit))
    if args.scaling:
        report["scaling"] = scaling_experiment(args.time_limit, gaps=(0.0, 1e-4))
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
