import argparse
import json
from pathlib import Path

from .optimizer import optimize
from .scenario import Scenario


def main() -> int:
    parser = argparse.ArgumentParser(description="Optimiza un escenario de ayudas en JSON.")
    parser.add_argument("scenario", type=Path, help="Archivo JSON del escenario")
    parser.add_argument("--relax", action="store_true", help="Resuelve la relajación lineal")
    parser.add_argument("--time-limit", type=float, default=30, help="Segundos por etapa (30 por defecto)")
    args = parser.parse_args()
    try:
        data = Scenario.model_validate_json(args.scenario.read_text(encoding="utf-8-sig"))
        result = optimize(data, relax=args.relax, time_limit=args.time_limit)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
