"""Register a provider and load its recipe from a separate local JSON snapshot."""

import json
import tempfile
from pathlib import Path

import stim

import qec_benchmark_catalog as qbc


def build(parameters: dict, recipe: dict) -> qbc.ProviderOutput:
    """An explicit wrapper around the same Stim surface-memory convention."""
    distance = parameters["distance"]
    arguments = {
        "distance": distance,
        "rounds": parameters["rounds"],
        "after_clifford_depolarization": parameters["p"],
        "before_round_data_depolarization": parameters["p"],
        "before_measure_flip_probability": parameters["p"],
        "after_reset_flip_probability": parameters["p"],
    }
    task = f"surface_code:rotated_memory_{parameters['memory_basis'].lower()}"
    circuit = stim.Circuit.generated(task, **arguments)
    return qbc.ProviderOutput(circuit, {
        "code": {"n": distance**2, "k": 1, "d": distance},
        "resolved_generation": {
            "entrypoint": "stim.Circuit.generated",
            "task": task,
            "arguments": arguments,
        },
    })


def main() -> None:
    snapshot = qbc.Catalog.open(offline=True).snapshot()
    recipe = next(r for r in snapshot["recipes"] if r["id"] == "surface/rotated/stim-uniform")
    recipe.update(
        id="surface/rotated/custom-stim-example",
        revision="example-v1",
        title="Example registered Stim wrapper",
        description="An external provider using the documented four-parameter Stim noise mapping.",
        provider="example_stim_wrapper",
    )
    snapshot.update(
        snapshot_id="custom-provider-example-v1",
        description="Local example snapshot with one explicitly registered provider.",
        recipes=[recipe],
        sources=[s for s in snapshot["sources"] if s["id"] == recipe["source_id"]],
    )
    qbc.register_provider("example_stim_wrapper", build, version="example-v1")
    with tempfile.TemporaryDirectory(prefix="qec-provider-example-") as tmp:
        root = Path(tmp)
        snapshot_path = root / "catalog.json"
        snapshot_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        catalog = qbc.Catalog.open(snapshot_path, cache_dir=root / "cache", offline=True)
        bundle = catalog.load(
            recipe["id"], distance=3, rounds=3, memory_basis="Z", p=0.001,
        )
        print(json.dumps({
            "recipe": bundle.metadata.identity["recipe_id"],
            "provider": bundle.metadata.provenance["provider_id"],
            "detectors": bundle.circuit.num_detectors,
        }, indent=2))


if __name__ == "__main__":
    main()
