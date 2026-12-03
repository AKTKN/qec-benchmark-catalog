"""Generate the surface-memory baseline and export its resolved bundle."""

import argparse
import json
from pathlib import Path

import qec_benchmark_catalog as qbc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("prepared/surface-d7"))
    args = parser.parse_args()
    catalog = qbc.Catalog.open()
    bundle = catalog.load(
        "surface/rotated/stim-uniform",
        distance=7,
        rounds=7,
        memory_basis="Z",
        p=0.001,
    )
    bundle.export(args.output)
    print(json.dumps({
        "output": str(args.output.resolve()),
        "detectors": bundle.circuit.num_detectors,
        "observables": bundle.circuit.num_observables,
        "identity": bundle.metadata.to_dict()["identity"],
    }, indent=2))


if __name__ == "__main__":
    main()
