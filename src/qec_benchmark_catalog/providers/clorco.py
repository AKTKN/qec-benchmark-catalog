"""Pinned quantumlib/chromobius circuit constructors in a private namespace."""
from __future__ import annotations

from importlib.metadata import version

from qec_benchmark_catalog.models import ProviderOutput


def _detector_bases(circuit):
    result = []
    for coords in circuit.get_detector_coordinates().values():
        if len(coords) < 4 or coords[3] not in (0, 1, 2, 3, 4, 5):
            raise RuntimeError("Unexpected source detector coordinate convention")
        result.append("X" if coords[3] < 3 else "Z")
    return result


def build(parameters: dict, recipe: dict) -> ProviderOutput:
    from qec_benchmark_catalog._vendor.chromobius import gen
    from qec_benchmark_catalog._vendor.chromobius.clorco._make_circuit import make_circuit
    from qec_benchmark_catalog._vendor.chromobius.clorco.color_code._color_code_layouts import make_color_code_layout
    from qec_benchmark_catalog._vendor.chromobius.clorco.color_code._superdense_planar_color_code_circuits import make_color_code_layout_for_superdense
    from qec_benchmark_catalog._vendor.chromobius.clorco.surface_code._surface_code_patches import make_xtop_qubit_patch

    config = recipe["provider_config"]
    family_style = config["style"]
    distance = parameters["distance"]
    rounds = parameters["rounds"]
    basis = parameters["memory_basis"]
    p = parameters["p"]
    if distance < 3 or distance % 2 != 1 or rounds < 1 or basis not in ("X", "Z"):
        raise ValueError("Catalog clorco recipes require odd distance >= 3, rounds >= 1, and basis X or Z")
    if family_style in ("surface_code", "superdense_color_code") and rounds < 2:
        raise ValueError("The pinned clorco surface and superdense factories require rounds >= 2")
    multiplier = 2 if family_style == "midout_color_code" else 1
    if config.get("rounds_multiplier", multiplier) != multiplier:
        raise ValueError("Incorrect source rounds conversion")
    noise_name = config["noise_model"]
    if noise_name == "uniform":
        noise_model = gen.NoiseModel.uniform_depolarizing(p)
        noise_callable = "gen.NoiseModel.uniform_depolarizing"
    elif noise_name == "si1000":
        noise_model = gen.NoiseModel.si1000(p)
        noise_callable = "gen.NoiseModel.si1000"
    else:
        raise ValueError(f"Unsupported pinned noise model: {noise_name}")
    args = {"style": f"{family_style}_{basis}", "noise_strength": p,
            "rounds": rounds * multiplier, "diameter": distance,
            "debug_out_dir": None, "convert_to_cz": config["convert_to_cz"],
            "editable_extras": {}}
    circuit = make_circuit(noise_model=noise_model, **args)
    notes = []
    if family_style == "surface_code":
        patch = make_xtop_qubit_patch(diameter=distance)
    elif family_style == "superdense_color_code":
        patch = make_color_code_layout_for_superdense(base_data_width=distance).patch
    elif family_style == "midout_color_code":
        patch = make_color_code_layout(base_width=distance, spurs="midout", coord_style="rect",
                                       single_rgb_layer_instead_of_actual_code=True).patch
        notes += [
            "n counts qubits in the source expanded color-code geometry including midout boundary spurs.",
            "data_qubit_ids refer to the expanded-code checkpoint; these qubits also carry time-dependent measurement roles.",
            "A static X/Z ancilla partition is omitted because measurement roles alternate between half cycles.",
        ]
    else:
        raise ValueError(f"Unsupported clorco style: {family_style}")
    coord_to_id = {complex(coords[0], coords[1]): q for q, coords in circuit.get_final_qubit_coordinates().items()}
    structure = {
        "data_qubit_ids": sorted(coord_to_id[q] for q in patch.data_set),
        "detector_bases": _detector_bases(circuit),
        "detector_semantics": "Source flow coordinate 3 encodes color plus basis: 0..2=X, 3..5=Z; listed in detector ID order.",
        "observable_labels": [f"logical_{basis}"],
    }
    if family_style != "midout_color_code":
        structure["x_ancilla_ids"] = sorted(coord_to_id[t.measurement_qubit] for t in patch.tiles if t.basis == "X")
        structure["z_ancilla_ids"] = sorted(coord_to_id[t.measurement_qubit] for t in patch.tiles if t.basis == "Z")
    return ProviderOutput(circuit=circuit, details={
        "code": {"n": len(patch.data_set), "k": 1, "d": distance,
                 "distance_status": "nominal_construction_parameter"},
        "structure": structure,
        "resolved_generation": {
            "callable": "clorco._make_circuit.make_circuit",
            "arguments": args,
            "noise_model": {"callable": noise_callable, "p": p},
            "rounds_conversion": {"catalog_rounds": rounds, "upstream_rounds": rounds * multiplier,
                                  "multiplier": multiplier,
                                  "upstream_unit": "alternating half cycle" if multiplier == 2 else "full syndrome extraction cycle"},
            "notes": notes,
        },
        "dependency_versions": {name: version(name) for name in ("stim", "numpy", "sinter", "pygltflib")},
    })
