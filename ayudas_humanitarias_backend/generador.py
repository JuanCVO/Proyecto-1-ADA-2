"""Generador reproducible de escenarios sintéticos.

Se usa para construir la instancia grande y la serie de escalamiento del
análisis computacional. Con la misma semilla produce siempre el mismo escenario.
"""
import argparse
import json
import random
from pathlib import Path


# (nombre, unidad, indivisible, carga por unidad en kg, unidades por cada 100 personas)
AID_CATALOG = [
    ("Agua", "litros", False, 1, 18),
    ("Kit de mercado", "kits", True, 4, 2.4),
    ("Kit de aseo", "kits", True, 2, 2.6),
    ("Kit de cocina", "kits", True, 3, 1.2),
    ("Kit de descanso", "kits", True, 3, 1.8),
    ("Kit para primera infancia", "kits", True, 2, 1.1),
    ("Botiquín básico", "kits", True, 1.5, 0.9),
    ("Kit de abrigo", "kits", True, 2.5, 1.4),
]
PRIORITIES = [("P1", "Crítica", 4), ("P2", "Alta", 3), ("P3", "Media", 2), ("P4", "Baja", 1)]
PRIORITY_SHARE = (0.15, 0.30, 0.35, 0.20)


def aid_catalog(count: int):
    for index in range(count):
        if index < len(AID_CATALOG):
            yield AID_CATALOG[index]
        else:
            yield (f"Ayuda {index + 1}", "kits", True, 1 + index % 4, 1.0)


def generate_scenario(
    centers: int,
    zones: int,
    aids: int,
    *,
    seed: int,
    name: str | None = None,
    supply_ratio: float = 0.8,
    route_density: float = 0.4,
    blocked_share: float = 0.1,
    inactive_centers: int = 1,
    reserve_centers: int = 2,
    transport_budget: float | None = None,
) -> dict:
    """Construye un escenario con escasez, rutas bloqueadas y centros inactivos.

    supply_ratio es la proporción promedio entre inventario activo y demanda.
    Cada tipo de ayuda recibe una variación para que unas ayudas sean escasas
    y otras tengan excedente.
    """
    if centers < 2 or zones < 1 or aids < 1:
        raise ValueError("Se requieren al menos 2 centros, 1 zona y 1 tipo de ayuda")
    rng = random.Random(seed)
    aid_types = [
        {
            "id": f"A{k + 1}", "name": aid_name, "unit": unit,
            "indivisible": indivisible, "loadPerUnit": load,
        }
        for k, (aid_name, unit, indivisible, load, _) in enumerate(aid_catalog(aids))
    ]
    rates = [rate for *_, rate in aid_catalog(aids)]

    zone_list = []
    for j in range(zones):
        population = rng.randint(150, 950)
        priority = rng.choices(PRIORITIES, weights=PRIORITY_SHARE)[0][0]
        demand = {}
        for aid, rate in zip(aid_types, rates):
            # Se omiten algunas demandas para representar necesidades heterogéneas.
            if aid["id"] != "A1" and rng.random() < 0.12:
                continue
            demand[aid["id"]] = max(1, round(population * rate / 100 * rng.uniform(0.7, 1.3)))
        zone_list.append({
            "id": f"Z{j + 1}", "name": f"Zona {j + 1}", "priorityId": priority,
            "population": population, "demand": demand,
        })

    total_demand = {
        aid["id"]: sum(zone["demand"].get(aid["id"], 0) for zone in zone_list)
        for aid in aid_types
    }
    inactive = set(rng.sample(range(centers), min(inactive_centers, centers - 1)))
    active = [i for i in range(centers) if i not in inactive]
    shares = {i: rng.uniform(0.6, 1.4) for i in range(centers)}
    active_weight = sum(shares[i] for i in active)
    # Un factor por ayuda: unas quedan con déficit y otras con excedente.
    aid_ratio = {aid["id"]: supply_ratio * rng.uniform(0.6, 1.45) for aid in aid_types}

    center_list = []
    for i in range(centers):
        inventory = {}
        for aid in aid_types:
            ratio = aid_ratio[aid["id"]] * rng.uniform(0.85, 1.15)
            amount = total_demand[aid["id"]] * ratio * shares[i] / active_weight
            inventory[aid["id"]] = round(amount)
        load = sum(inventory[aid["id"]] * aid["loadPerUnit"] for aid in aid_types)
        center_list.append({
            "id": f"C{i + 1}", "name": f"Centro {i + 1}", "active": i not in inactive,
            "dispatchCapacity": round(load * rng.uniform(0.7, 0.95)), "inventory": inventory,
        })
    for i in rng.sample(active, min(reserve_centers, len(active))):
        center = center_list[i]
        aid_id = rng.choice([aid["id"] for aid in aid_types])
        center["reserve"] = {aid_id: round(center["inventory"][aid_id] * 0.15)}

    zone_load = [
        sum(zone["demand"].get(aid["id"], 0) * aid["loadPerUnit"] for aid in aid_types)
        for zone in zone_list
    ]
    route_list = []
    for j, zone in enumerate(zone_list):
        # Cada zona queda conectada con al menos dos centros, uno de ellos activo.
        linked = {rng.choice(active)}
        linked.update(rng.sample(range(centers), 1))
        linked.update(i for i in range(centers) if rng.random() < route_density)
        for i in sorted(linked):
            route_list.append({
                "id": f"R{len(route_list) + 1:03d}", "centerId": f"C{i + 1}",
                "zoneId": zone["id"], "available": True,
                "cost": rng.randrange(60, 205, 5),
                "capacity": round(zone_load[j] * rng.uniform(0.35, 0.9)),
            })
    for route in rng.sample(route_list, round(len(route_list) * blocked_share)):
        route["available"] = False

    scenario = {
        "scenarioName": name or f"Instancia sintética {centers}x{zones}x{aids} (semilla {seed})",
        "currency": "COP",
        "loadUnit": "kg",
        "aidTypes": aid_types,
        "priorities": [{"id": p, "name": n, "weight": w} for p, n, w in PRIORITIES],
        "centers": center_list,
        "zones": zone_list,
        "routes": route_list,
    }
    if transport_budget is not None:
        scenario["transportBudget"] = transport_budget
    return scenario


def dump_scenario(scenario: dict) -> str:
    """Serializa el escenario con una entidad por línea, como los demás escenarios."""
    lines = []
    for key, value in scenario.items():
        if isinstance(value, list):
            items = ",\n".join(f"    {json.dumps(item, ensure_ascii=False)}" for item in value)
            lines.append(f'  "{key}": [\n{items}\n  ]')
        else:
            lines.append(f'  "{key}": {json.dumps(value, ensure_ascii=False)}')
    return "{\n" + ",\n".join(lines) + "\n}\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Genera un escenario sintético en JSON.")
    parser.add_argument("centers", type=int)
    parser.add_argument("zones", type=int)
    parser.add_argument("aids", type=int)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--name")
    parser.add_argument("--budget", type=float, help="Presupuesto global de transporte")
    parser.add_argument("--output", type=Path, help="Archivo de salida (por defecto, la consola)")
    args = parser.parse_args()
    scenario = generate_scenario(
        args.centers, args.zones, args.aids, seed=args.seed, name=args.name,
        transport_budget=args.budget,
    )
    text = dump_scenario(scenario)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
