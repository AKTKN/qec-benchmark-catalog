"""Exercise every installed provider and bundled artifact outside a checkout.

Run this with the Python interpreter of a fresh wheel installation. The default
is offline. --network additionally verifies the two indexed remote artifacts.
No decoder benchmark or large Monte Carlo workload is performed.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import platform
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import qec_benchmark_catalog as qbc


def example_parameters(recipe: dict) -> dict:
    parameters = {}
    for key, spec in recipe["parameter_schema"]["properties"].items():
        if "default" in spec:
            parameters[key] = spec["default"]
        elif "enum" in spec:
            parameters[key] = "Z" if key == "memory_basis" and "Z" in spec["enum"] else spec["enum"][0]
        elif key == "p":
            parameters[key] = 0.001
        elif "minimum" in spec:
            parameters[key] = spec["minimum"]
        else:
            raise ValueError(f"No release-check example for parameter {key}")
    return parameters


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--network", action="store_true")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    results, skipped = [], []
    with TemporaryDirectory(prefix="qec-installed-check-") as temporary:
        root = Path(temporary)
        catalog = qbc.Catalog.open(cache_dir=root / "cache", offline=not args.network)
        snapshot = catalog.snapshot()
        for info in catalog.search():
            recipe = info.to_dict()
            if info.kind == "generator":
                if not args.network and any(not x.get("bundled_path") for x in recipe.get("provider_config", {}).get("inputs", {}).values()):
                    skipped.append({"recipe_id":info.id,"reason":"remote generator inputs"})
                    continue
                if recipe.get("provider") == "quits_preset":
                    try:
                        importlib.metadata.version("quits")
                    except importlib.metadata.PackageNotFoundError:
                        if args.network: raise
                        skipped.append({"recipe_id":info.id,"reason":"optional QUITS dependency absent"})
                        continue
                selections = [(example_parameters(recipe), "generated")]
            else:
                selections = []
                for artifact in recipe["artifacts"]:
                    mode = "bundled" if artifact.get("bundled_path") else "remote"
                    if mode == "remote" and not args.network:
                        skipped.append({"recipe_id": info.id, "artifact_id": artifact["id"]})
                    else:
                        selections.append((artifact["parameters"], mode))
            for parameters, mode in selections:
                bundle = catalog.load(info.id, **parameters)
                export_path = bundle.export(root / "exports" / str(len(results)))
                replay = qbc.Catalog.open(offline=True).load_lock(export_path)
                payload = "dem" if isinstance(bundle, qbc.DemBundle) else "circuit"
                if getattr(replay,payload) != getattr(bundle,payload) or replay.metadata.to_dict() != bundle.metadata.to_dict():
                    raise AssertionError("Portable replay changed the installed result")
                if payload == "circuit" and not bundle.metadata.capabilities["strict_raw_dem"]:
                    raise AssertionError("Release circuit did not pass strict raw DEM conversion")
                results.append({"recipe_id": info.id, "parameters": parameters, "mode": mode,
                    "circuit_sha256": bundle.metadata.provenance["circuit_sha256"],
                    "source_sha256": bundle.metadata.provenance["source_sha256"],
                    "provider_version": bundle.metadata.provenance["provider_version"],
                    "status": "passed", "portable_replay": "passed"})
        report = {"package_version": qbc.__version__, "python": platform.python_version(),
            "snapshot_id": catalog.snapshot_id, "snapshot_sha256": catalog.snapshot_sha256,
            "installation": "distribution installed into an independent environment",
            "network_enabled": args.network,
            "recipe_counts": dict(Counter(r["kind"] for r in snapshot["recipes"])),
            "passed_by_mode": dict(Counter(r["mode"] for r in results)),
            "results": results, "skipped_remote": skipped}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"passed": len(results), "modes": report["passed_by_mode"],
                          "skipped_remote": len(skipped), "import_path": qbc.__file__}))


if __name__ == "__main__":
    main()
