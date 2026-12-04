"""Triangular space-multiplexed memory from the pinned color-code-stim builders."""

from __future__ import annotations

from importlib.metadata import version
from math import isfinite

import stim

from qec_benchmark_catalog.models import ProviderOutput

_SOURCE_COORDINATES = "color-code-stim-pauli-color-coordinates-3-4/v1"
_COORDINATES = "chromobius-color-basis-coordinate-3/v1"
_TRANSFORMATION = "color-code-stim-to-chromobius/v1"


def normalize_detector_coordinates(circuit: stim.Circuit) -> stim.Circuit:
    """Encode Lee's CSS detector basis and color in one Chromobius coordinate."""
    normalized = stim.Circuit()
    for instruction in circuit:
        if isinstance(instruction, stim.CircuitRepeatBlock):
            body = normalize_detector_coordinates(instruction.body_copy())
            normalized.append(stim.CircuitRepeatBlock(instruction.repeat_count, body,
                                                      tag=instruction.tag))
        elif instruction.name == "DETECTOR":
            coords = instruction.gate_args_copy()
            if len(coords) != 5 or not all(map(isfinite, coords)):
                raise ValueError("Expected five finite color-code-stim detector coordinates")
            x, y, time, pauli, color = coords
            if pauli not in (0, 2) or color not in (0, 1, 2):
                raise ValueError("Expected an X or Z basis and red, green or blue detector color")
            basis_color = color + (3 if pauli == 2 else 0)
            normalized.append("DETECTOR", instruction.targets_copy(), (x, y, time, basis_color),
                              tag=instruction.tag)
        else:
            if instruction.name == "SHIFT_COORDS" and any(instruction.gate_args_copy()[3:]):
                raise ValueError("SHIFT_COORDS cannot shift detector basis or color coordinates")
            normalized.append(instruction)
    return normalized


def build(parameters: dict, recipe: dict) -> ProviderOutput:
    from qec_benchmark_catalog._vendor.color_code_stim.circuit_builder import CircuitBuilder
    from qec_benchmark_catalog._vendor.color_code_stim.config import CNOT_SCHEDULES
    from qec_benchmark_catalog._vendor.color_code_stim.graph_builder import TannerGraphBuilder
    from qec_benchmark_catalog._vendor.color_code_stim.noise_model import NoiseModel

    distance, rounds, p = parameters["distance"], parameters["rounds"], parameters["p"]
    basis = parameters["memory_basis"]
    graph_args = {"circuit_type": "tri", "d": distance, "d2": distance}
    graph, groups = TannerGraphBuilder(**graph_args).build()
    noise = NoiseModel.uniform_circuit_noise(p)
    args = {
        **graph_args,
        "rounds": rounds,
        "cnot_schedule": list(CNOT_SCHEDULES["tri_optimal"]),
        "superdense_circuit": False,
        "temp_bdry_type": basis,
        "perfect_init_final": False,
        "perfect_logical_initialization": False,
        "perfect_logical_measurement": False,
        "perfect_first_syndrome_extraction": False,
        "exclude_non_essential_pauli_detectors": False,
        "cultivation_circuit": None,
        "comparative_decoding": False,
    }
    built = CircuitBuilder(noise_model=noise, tanner_graph=graph, qubit_groups=groups, **args)
    circuit = normalize_detector_coordinates(built.build())
    coordinates = circuit.get_detector_coordinates()
    detector_bases = [
        "X" if coordinates[detector][3] < 3 else "Z" for detector in range(circuit.num_detectors)
    ]
    return ProviderOutput(circuit=circuit, details={
        "code": {"n": len(groups["data"]), "k": 1, "d": distance,
                 "distance_status": "nominal_construction_parameter"},
        "structure": {
            "data_qubit_ids": list(groups["data"]["qid"]),
            "x_ancilla_ids": list(groups["anc_X"]["qid"]),
            "z_ancilla_ids": list(groups["anc_Z"]["qid"]),
            "detector_bases": detector_bases,
            "detector_coordinate_convention": _COORDINATES,
            "source_detector_coordinate_convention": _SOURCE_COORDINATES,
            "detector_semantics": (
                "The source coordinates 3 and 4 encode Pauli and color. The returned coordinate 3 "
                "encodes red, green, blue X as 0, 1, 2 and red, green, blue Z as 3, 4, 5. "
                "Basis labels follow detector ID order."
            ),
            "observable_labels": [f"logical_{basis}"],
        },
        "resolved_generation": {
            "graph_callable": "color_code_stim.graph_builder.TannerGraphBuilder",
            "graph_arguments": graph_args,
            "circuit_callable": "color_code_stim.circuit_builder.CircuitBuilder.build",
            "constructor_arguments": args,
            "noise_model": {
                "callable": "color_code_stim.noise_model.NoiseModel.uniform_circuit_noise",
                "p_circuit": p,
                "resolved_probabilities": dict(noise),
            },
            "rounds_conversion": {
                "catalog_rounds": rounds,
                "upstream_rounds": rounds,
                "unit": "full syndrome extraction cycle",
            },
            "detector_coordinate_transformation": _TRANSFORMATION,
        },
        "dependency_versions": {name: version(name) for name in ("stim", "numpy", "igraph")},
    })
