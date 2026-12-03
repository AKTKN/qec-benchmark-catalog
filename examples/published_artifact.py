"""Load an available fixed-artifact selection without knowing its upstream path."""

import argparse
import json
from pathlib import Path

import qec_benchmark_catalog as qbc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--recipe", default="surface/rotated/pymatching-uniform",
        help="An artifact recipe ID; defaults to the bundled PyMatching collection.",
    )
    parser.add_argument("--index", type=int, default=0, help="Index into the exact available selections.")
    parser.add_argument("--output", type=Path, default=Path("prepared/published-artifact"))
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    catalog = qbc.Catalog.open(offline=args.offline)
    recipe_id = args.recipe
    selections = catalog.available(recipe_id)
    if args.index < 0 or args.index >= len(selections):
        parser.error(f"--index must be between 0 and {len(selections) - 1}")
    parameters = selections[args.index]
    bundle = catalog.load(recipe_id, **parameters)
    bundle.export(args.output)
    print(json.dumps({
        "recipe_id": recipe_id,
        "parameters": parameters,
        "output": str(args.output.resolve()),
        "provenance": bundle.metadata.to_dict()["provenance"],
    }, indent=2))


if __name__ == "__main__":
    main()
