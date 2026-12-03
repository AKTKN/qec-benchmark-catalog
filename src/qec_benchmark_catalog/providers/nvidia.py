"""NVIDIA Ising-Decoding's pinned superdense memory construction."""
from __future__ import annotations

from importlib.metadata import version

from qec_benchmark_catalog.models import ProviderOutput


def build(parameters: dict, recipe: dict) -> ProviderOutput:
    from qec_benchmark_catalog._vendor.nvidia.memory_circuit import MemoryCircuit

    d, rounds, p = parameters["distance"], parameters["rounds"], parameters["p"]
    basis = parameters["memory_basis"]
    if d < 3 or d % 2 != 1 or rounds < 2 or basis not in ("X", "Z"):
        raise ValueError("NVIDIA memory requires odd distance >= 3, rounds >= 2, and basis X or Z")
    config = recipe["provider_config"]
    if config["schedule"] == "long-range" and basis != "Z":
        raise ValueError("The pinned NVIDIA long-range schedule is supported for Z memory only; X fails source detector validation")
    args = {
        "distance": d, "idle_error": p, "sqgate_error": p,
        "tqgate_error": p, "spam_error": p, "n_rounds": rounds,
        "basis": basis, "get_all_detectors": True, "noisy_init": True,
        "noisy_meas": False, "add_tick": True, "add_detectors": True,
        "noise_model": None, "schedule": config["schedule"],
        "add_physical_coords": False, "flip_triangle": False,
        "gidney_style_noise": False,
        "add_boundary_detectors": config.get("add_boundary_detectors", True),
    }
    built = MemoryCircuit(**args)
    circuit = built.stim_circuit
    detector_bases = []
    for coords in circuit.get_detector_coordinates().values():
        if len(coords) < 4 or coords[3] not in (0, 1, 2, 3, 4, 5):
            raise RuntimeError("Unexpected source detector coordinate convention")
        detector_bases.append("X" if coords[3] < 3 else "Z")
    return ProviderOutput(circuit=circuit, details={
        "code": {"n": len(built.code.data_qubits), "k": 1, "d": d,
                 "distance_status": "nominal_construction_parameter"},
        "structure": {
            "data_qubit_ids": [int(q) for q in built.code.data_qubits],
            "x_ancilla_ids": [int(q) for q in built.code.xcheck_qubits],
            "z_ancilla_ids": [int(q) for q in built.code.zcheck_qubits],
            "detector_bases": detector_bases,
            "detector_semantics": "Source detector coordinate 3 encodes color plus basis: 0..2=X, 3..5=Z; listed in detector ID order.",
            "observable_labels": [f"logical_{basis}"],
        },
        "resolved_generation": {
            "callable": "qec.color_code.memory_circuit.MemoryCircuit",
            "arguments": args,
            "circuit_attribute": "stim_circuit (upstream with_inlined_feedback output)",
            "rounds_conversion": {"catalog_rounds": rounds, "upstream_n_rounds": rounds,
                                  "unit": "full extraction cycles including state-preparation and final logical-measurement cycles",
                                  "bulk_repeat_count": rounds - 2},
            "notes": [
                "The scalar constructor is used with idle/single-gate/two-gate/SPAM rates all equal to p.",
                "The source final extraction and data-readout boundary has different noise placement from bulk cycles; it is preserved.",
                "This is a pinned source snapshot, not a claim of reproducing a specific published numerical figure.",
            ],
        },
        "dependency_versions": {name: version(name) for name in ("stim", "numpy")},
    })
