"""Command-line discovery, materialization, export, and validation."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .catalog import Catalog
from .errors import CatalogError
from .models import DemBundle
from .validation import validate_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="qec-catalog", description=__doc__)
    parser.add_argument("--snapshot", help="Bundled snapshot ID or external JSON path")
    parser.add_argument("--cache-dir")
    parser.add_argument("--offline", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="List recipes without downloads")
    for key in ("family", "source", "extraction", "kind"):
        listing.add_argument(f"--{key}")
    listing.add_argument("--include-reference", action="store_true")
    for name in ("describe", "available"):
        commands.add_parser(name).add_argument("recipe")
    fetch = commands.add_parser("fetch", help="Generate or fetch and export a circuit or DEM bundle")
    fetch.add_argument("recipe")
    group = fetch.add_mutually_exclusive_group()
    group.add_argument("--params", default=None, help="JSON object of exact parameters")
    group.add_argument("--params-file", type=Path)
    fetch.add_argument("--output", required=True, type=Path)
    fetch.add_argument("--offline", dest="fetch_offline", action="store_true")
    prefetch = commands.add_parser("prefetch", help="Retrieve and verify all selected source bytes")
    prefetch.add_argument("--source")
    prefetch.add_argument("--recipe")
    prefetch.add_argument("--no-paper-data", action="store_true")
    paper = commands.add_parser("paper-data", help="List or download companion paper datasets")
    paper.add_argument("--source")
    paper.add_argument("--id")
    paper.add_argument("--output", type=Path)
    validate = commands.add_parser("validate", help="Validate the snapshot or an exported bundle")
    validate.add_argument("lock", nargs="?", help="Exported lock.json")
    validate.add_argument("--strict-dem", action="store_true")
    args = parser.parse_args(argv)
    try:
        catalog = Catalog.open(args.snapshot, cache_dir=args.cache_dir,
                               offline=args.offline or getattr(args, "fetch_offline", False))
        if args.command == "list":
            result = [{"id": r.id, "family": r.family, "source_id": r.source_id,
                       "kind": r.kind, "extraction": r.extraction}
                      for r in catalog.search(family=args.family, source=args.source,
                          extraction=args.extraction, kind=args.kind,
                          include_reference=args.include_reference)]
        elif args.command == "describe":
            result = catalog.describe(args.recipe).to_dict()
        elif args.command == "available":
            result = catalog.available(args.recipe)
        elif args.command == "fetch":
            params = json.loads(args.params_file.read_text() if args.params_file
                                else args.params or "{}")
            if not isinstance(params, dict):
                raise ValueError("--params must be a JSON object")
            bundle = catalog.load(args.recipe, **params)
            lock_path = bundle.export(args.output)
            provenance = bundle.metadata.provenance
            kind = "dem" if isinstance(bundle, DemBundle) else "circuit"
            result = {"lock": str(lock_path), "identity": bundle.metadata.identity,
                      "payload_kind": kind, "payload_sha256": provenance[f"{kind}_sha256"],
                      "circuit_sha256": provenance["circuit_sha256"]}
            if kind == "dem":
                result["dem_sha256"] = provenance["dem_sha256"]
        elif args.command == "prefetch":
            result = catalog.prefetch(source=args.source, recipe_id=args.recipe, include_paper_data=not args.no_paper_data)
        elif args.command == "paper-data":
            if args.id:
                if args.output is None:
                    raise ValueError("--id requires --output")
                result = {"path": str(catalog.fetch_paper_data(args.id, args.output))}
            else:
                result = catalog.paper_data(source=args.source)
        else:
            if args.lock:
                result = catalog.validate(catalog.load_lock(args.lock), strict_dem=args.strict_dem)
            else:
                validate_catalog(catalog.snapshot())
                result = {"status": "passed", "snapshot_id": catalog.snapshot_id,
                          "snapshot_sha256": catalog.snapshot_sha256}
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (CatalogError, ValueError, OSError) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
