"""Use the catalog's common output in a small Stim consumer."""

import json

import qec_benchmark_catalog as qbc


def main() -> None:
    bundle = qbc.Catalog.open(offline=True).load(
        "surface/rotated/stim-uniform",
        distance=5,
        rounds=5,
        memory_basis="Z",
        p=0.001,
    )
    circuit = bundle.circuit
    dem_options = {
        "decompose_errors": False,
        "approximate_disjoint_errors": False,
        "allow_gauge_detectors": False,
    }
    dem = circuit.detector_error_model(**dem_options)
    detectors, observables = circuit.compile_detector_sampler(seed=7).sample(
        32, separate_observables=True
    )
    print(json.dumps({
        "circuit_identity": bundle.metadata.to_dict()["identity"],
        "dem_options": dem_options,
        "dem_detectors": dem.num_detectors,
        "sample_shape": list(detectors.shape),
        "observable_shape": list(observables.shape),
        "shots": 32,
    }, indent=2))


if __name__ == "__main__":
    main()
