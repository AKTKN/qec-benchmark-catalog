"""Pinned SlidingWindowDecoder BB circuits with the upstream noise locations."""
from __future__ import annotations

from importlib.metadata import version

from qec_benchmark_catalog.models import ProviderOutput


# IBM.ipynb at 05d6b1f478f2b044effdc7477278647dfb99db07.
_INSTANCES = {
    "bb72": (6, 6, [3], [1, 2], [1, 2], [3], 6),
    "bb144": (12, 6, [3], [1, 2], [1, 2], [3], 12),
    "bb288": (12, 12, [3], [2, 7], [1, 2], [3], 18),
}


def build(parameters: dict, recipe: dict) -> ProviderOutput:
    from qec_benchmark_catalog._vendor.gong.build_circuit import build_circuit
    from qec_benchmark_catalog._vendor.gong.codes_q import create_bivariate_bicycle_codes

    ell, m, ax, ay, bx, by, distance = _INSTANCES[parameters["code_instance"]]
    rounds = parameters["rounds"]
    basis = parameters["memory_basis"]
    config = recipe.get("provider_config", {})
    both = config.get("use_both", False)
    hzh = config.get("hzh", False)
    if rounds < 1 or basis not in ("X", "Z"):
        raise ValueError("Gong memory requires rounds >= 1 and memory_basis X or Z")
    args = {"l": ell, "m": m, "A_x_pows": ax, "A_y_pows": ay,
            "B_x_pows": bx, "B_y_pows": by}
    code, a_list, b_list = create_bivariate_bicycle_codes(**args)
    circuit_args = {"p": parameters["p"], "num_repeat": rounds,
                    "z_basis": basis == "Z", "use_both": both, "HZH": hzh}
    circuit = build_circuit(code, a_list, b_list, **circuit_args)
    n = int(code.N)
    detector_bases = [basis] * (n // 2)
    for _ in range(rounds - 1):
        if basis == "Z" or both:
            detector_bases += ["Z"] * (n // 2)
        if basis == "X" or both:
            detector_bases += ["X"] * (n // 2)
    detector_bases += [basis] * (n // 2)
    if len(detector_bases) != circuit.num_detectors:
        raise RuntimeError("Upstream detector order changed")
    logicals = code.lz if basis == "Z" else code.lx
    return ProviderOutput(circuit=circuit, details={
        "code": {"n": n, "k": int(code.K), "d": distance,
                 "distance_status": "reported_named_construction"},
        "structure": {
            "data_qubit_ids": list(range(n // 2, 3 * n // 2)),
            "x_ancilla_ids": list(range(n // 2)),
            "z_ancilla_ids": list(range(3 * n // 2, 2 * n)),
            "detector_bases": detector_bases,
            "detector_semantics": "Source append order: memory-basis initial checks; each repeated cycle adds Z then X when selected; memory-basis final data checks.",
            "observable_labels": [f"{basis}_logical_row_{j}" for j in range(len(logicals))],
            "observable_supports": [
                [n // 2 + i for i, bit in enumerate(row) if bit]
                for row in logicals
            ],
        },
        "resolved_generation": {
            "construction_callable": "src.codes_q.create_bivariate_bicycle_codes",
            "construction_arguments": args,
            "circuit_callable": "src.build_circuit.build_circuit",
            "circuit_arguments": circuit_args,
            "rounds_conversion": {"catalog_rounds": rounds, "upstream_num_repeat": rounds,
                                  "unit": "full X/Z syndrome extraction cycle"},
            "notes": [
                "Code dimension is computed from the source GF(2) parity-check ranks.",
                "Distance is the named published construction label; upstream code.D is not used.",
                "Final data readout is noiseless in this source snapshot.",
                "Observable order is the source logical-matrix row order; it is not canonical across providers.",
            ],
        },
        "dependency_versions": {name: version(name) for name in ("stim", "numpy", "scipy")},
    })
