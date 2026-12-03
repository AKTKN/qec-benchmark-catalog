"""Triangular superdense memory from the pinned color-code-stim builders."""
from __future__ import annotations

from importlib.metadata import version

from qec_benchmark_catalog.models import ProviderOutput


def build(parameters: dict, recipe: dict) -> ProviderOutput:
    from qec_benchmark_catalog._vendor.color_code_stim.circuit_builder import CircuitBuilder
    from qec_benchmark_catalog._vendor.color_code_stim.config import CNOT_SCHEDULES
    from qec_benchmark_catalog._vendor.color_code_stim.graph_builder import TannerGraphBuilder
    from qec_benchmark_catalog._vendor.color_code_stim.noise_model import NoiseModel

    d, rounds, p = parameters["distance"], parameters["rounds"], parameters["p"]
    basis = parameters["memory_basis"]
    if d < 3 or d % 2 != 1 or rounds < 1 or basis not in ("X", "Z"):
        raise ValueError("color-code-stim memory requires odd distance >= 3, rounds >= 1, and basis X or Z")
    graph_args = {"circuit_type": "tri", "d": d, "d2": d}
    graph, groups = TannerGraphBuilder(**graph_args).build()
    noise = NoiseModel.uniform_circuit_noise(p)
    args = {
        "d": d, "d2": d, "rounds": rounds, "circuit_type": "tri",
        "cnot_schedule": list(CNOT_SCHEDULES["superdense_default"]),
        "superdense_circuit": True, "temp_bdry_type": basis,
        "perfect_init_final": False, "perfect_logical_initialization": False,
        "perfect_logical_measurement": False, "perfect_first_syndrome_extraction": False,
        "exclude_non_essential_pauli_detectors": False,
        "cultivation_circuit": None, "comparative_decoding": False,
    }
    built = CircuitBuilder(noise_model=noise, tanner_graph=graph, qubit_groups=groups, **args)
    circuit = built.build()
    detector_bases = []
    for coords in circuit.get_detector_coordinates().values():
        if len(coords) < 4 or coords[3] not in (0, 1, 2):
            raise RuntimeError("Unexpected source detector coordinate convention")
        detector_bases.append("XYZ"[int(coords[3])])
    return ProviderOutput(circuit=circuit, details={
        "code": {"n": len(groups["data"]), "k": 1, "d": d,
                 "distance_status": "nominal_construction_parameter"},
        "structure": {
            "data_qubit_ids": list(groups["data"]["qid"]),
            "x_ancilla_ids": list(groups["anc_X"]["qid"]),
            "z_ancilla_ids": list(groups["anc_Z"]["qid"]),
            "detector_bases": detector_bases,
            "detector_semantics": "Source detector coordinate 3 encodes Pauli basis (0=X,1=Y,2=Z); coordinate 4 is color. Listed in detector ID order.",
            "observable_labels": [f"logical_{basis}"],
        },
        "resolved_generation": {
            "graph_callable": "color_code_stim.graph_builder.TannerGraphBuilder",
            "graph_arguments": graph_args,
            "circuit_callable": "color_code_stim.circuit_builder.CircuitBuilder.build",
            "constructor_arguments": args,
            "noise_model": {"callable": "color_code_stim.noise_model.NoiseModel.uniform_circuit_noise",
                            "p_circuit": p, "resolved_probabilities": dict(noise)},
            "rounds_conversion": {"catalog_rounds": rounds, "upstream_rounds": rounds,
                                  "unit": "full syndrome extraction cycle"},
            "notes": ["The source facade's graph/noise/builder sequence is used without its unrelated decoder and plotting imports."],
        },
        "dependency_versions": {name: version(name) for name in ("stim", "numpy", "igraph")},
    })
