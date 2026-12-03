"""The exact Stim four-channel rotated-memory baseline (N/Z CNOT order)."""
from __future__ import annotations

import stim

from ..models import ProviderOutput


def build(parameters: dict, recipe: dict) -> ProviderOutput:
    d = parameters["distance"]
    rounds = parameters["rounds"]
    basis = parameters["memory_basis"]
    p = parameters["p"]
    kwargs = {
        "distance": d, "rounds": rounds,
        "after_clifford_depolarization": p,
        "before_round_data_depolarization": p,
        "before_measure_flip_probability": p,
        "after_reset_flip_probability": p,
    }
    task = f"surface_code:rotated_memory_{basis.lower()}"
    circuit = stim.Circuit.generated(task, **kwargs)
    # This classifier is specific to the pinned Stim generator. X ancillas are
    # precisely the ancillas receiving H in its repeated extraction cycle.
    data: set[int] = set()
    ancillas: set[int] = set()
    x_ancillas: set[int] = set()
    record_basis: list[str | None] = []
    detector_bases: list[str | None] = []
    for op in circuit.flattened():
        targets = [t.value for t in op.targets_copy() if t.is_qubit_target]
        if op.name == "H":
            x_ancillas.update(targets)
        if op.name in ("MR", "MRX", "MRY"):
            ancillas.update(targets)
        if op.name in ("M", "MX", "MY"):
            data.update(targets)
    for op in circuit.flattened():
        if op.name in ("MR", "MRX", "MRY", "M", "MX", "MY"):
            for target in op.targets_copy():
                q = target.value
                record_basis.append(("X" if q in x_ancillas else "Z")
                                    if q in ancillas else basis)
        elif op.name == "DETECTOR":
            labels = {record_basis[len(record_basis) + t.value]
                      for t in op.targets_copy() if t.is_measurement_record_target}
            detector_bases.append(next(iter(labels)) if len(labels) == 1 else None)
    return ProviderOutput(circuit, {
        "code": {"n": d * d, "k": 1, "d": d, "distance_status": "construction"},
        "structure": {
            "data_qubit_ids": sorted(data), "x_ancilla_ids": sorted(x_ancillas),
            "z_ancilla_ids": sorted(ancillas - x_ancillas),
            "detector_bases": detector_bases,
            "observable_labels": [f"logical_{basis}_0"],
            "detector_semantics": "derived from measurement-record supports of pinned Stim generator",
        },
        "resolved_generation": {"callable": "stim.Circuit.generated", "task": task,
                                "arguments": kwargs, "round_unit": "full_xz_cycle"},
        "dependency_versions": {"stim": stim.__version__},
    })
