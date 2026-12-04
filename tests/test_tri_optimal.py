"""Check the catalog recipe against the pinned Lee circuit builder."""

import hashlib
import json

import numpy as np
import pytest
import stim

from qec_benchmark_catalog import Catalog
from qec_benchmark_catalog._vendor.color_code_stim.circuit_builder import CircuitBuilder
from qec_benchmark_catalog._vendor.color_code_stim.graph_builder import TannerGraphBuilder
from qec_benchmark_catalog._vendor.color_code_stim.noise_model import NoiseModel
from qec_benchmark_catalog.cli import main as catalog_cli
from qec_benchmark_catalog.errors import ParameterError


_RECIPE = "color/666/color-code-stim-tri-optimal"
_LEE_REVISION = "0eb35935c1e5ff30ba3db9def30a9d35bca2f16d"
_SCHEDULE = [2, 3, 6, 5, 4, 1, 3, 4, 7, 6, 5, 2]
_BASIS = {0: "X", 2: "Z"}
_CODES = {(0, 0): 0, (0, 1): 1, (0, 2): 2, (2, 0): 3, (2, 1): 4, (2, 2): 5}
_SEED = 7083
_SHOTS = 1000


def _lee_reference(distance, rounds, p, basis):
    # These builders are byte-identical to the pinned MIT-licensed source.
    # Use the arguments of Lee's ColorCode facade independently of the adapter.
    graph, groups = TannerGraphBuilder("tri", distance, distance).build()
    noise = NoiseModel.uniform_circuit_noise(p)
    circuit = CircuitBuilder(
        d=distance,
        d2=distance,
        rounds=rounds,
        circuit_type="tri",
        cnot_schedule=_SCHEDULE.copy(),
        superdense_circuit=False,
        temp_bdry_type=basis,
        noise_model=noise,
        perfect_init_final=False,
        perfect_logical_initialization=False,
        perfect_logical_measurement=False,
        perfect_first_syndrome_extraction=False,
        tanner_graph=graph,
        qubit_groups=groups,
        exclude_non_essential_pauli_detectors=False,
        cultivation_circuit=None,
        comparative_decoding=False,
    ).build()
    return circuit, groups, noise


def _instructions_without_detector_arguments(circuit):
    for instruction in circuit:
        if isinstance(instruction, stim.CircuitRepeatBlock):
            yield (
                instruction.name,
                instruction.tag,
                instruction.repeat_count,
                tuple(_instructions_without_detector_arguments(instruction.body_copy())),
            )
        else:
            arguments = () if instruction.name == "DETECTOR" else tuple(instruction.gate_args_copy())
            yield instruction.name, instruction.tag, tuple(instruction.targets_copy()), arguments


def _assert_annotation_change_only(reference, normalized):
    assert tuple(_instructions_without_detector_arguments(reference)) == tuple(
        _instructions_without_detector_arguments(normalized)
    )
    assert reference.get_final_qubit_coordinates() == normalized.get_final_qubit_coordinates()
    reference_coords = reference.get_detector_coordinates()
    expected_coords = {
        index: [x, y, t, _CODES[pauli, color]]
        for index, (x, y, t, pauli, color) in reference_coords.items()
    }
    assert normalized.get_detector_coordinates() == expected_coords
    return [_BASIS[reference_coords[index][3]] for index in range(reference.num_detectors)]


def _raw_dem(circuit):
    return circuit.detector_error_model(
        decompose_errors=False,
        approximate_disjoint_errors=False,
        allow_gauge_detectors=False,
        ignore_decomposition_failures=False,
        flatten_loops=False,
    )


@pytest.mark.parametrize("basis", ["X", "Z"])
@pytest.mark.parametrize(
    ("distance", "rounds", "p"),
    [(3, 1, 0.001), (5, 3, 0.001), (7, 7, 0.001), (3, 3, 0), (5, 1, 0), (7, 4, 0)],
)
def test_tri_optimal_matches_lee_physics_raw_dem_and_samples(tmp_path, distance, rounds, p, basis):
    reference, groups, noise = _lee_reference(distance, rounds, p, basis)
    catalog = Catalog.open(cache_dir=tmp_path / "cache", offline=True)
    request = catalog.resolve(_RECIPE, distance=distance, rounds=rounds, p=p, memory_basis=basis)
    bundle = catalog.materialize(request)

    circuit = bundle.circuit
    assert any(isinstance(op, stim.CircuitRepeatBlock) for op in circuit) == (rounds > 2)
    bases = _assert_annotation_change_only(reference, circuit)
    n = {3: 7, 5: 19, 7: 37}[distance]
    assert circuit.num_qubits == 2 * n - 1
    assert circuit.num_detectors == rounds * (n - 1)
    assert circuit.num_observables == 1
    assert bundle.metadata.code["n"] == n
    assert bundle.metadata.code["d"] == distance
    assert bundle.metadata.code["k"] == 1
    structure = bundle.metadata.structure
    assert structure["data_qubit_ids"] == list(groups["data"]["qid"])
    assert structure["x_ancilla_ids"] == list(groups["anc_X"]["qid"])
    assert structure["z_ancilla_ids"] == list(groups["anc_Z"]["qid"])
    assert len(structure["x_ancilla_ids"]) == len(structure["z_ancilla_ids"]) == (n - 1) // 2
    assert structure["detector_bases"] == bases
    assert structure["observable_labels"] == [f"logical_{basis}"]
    assert structure["detector_coordinate_convention"] == "chromobius-color-basis-coordinate-3/v1"
    assert structure["source_detector_coordinate_convention"] == (
        "color-code-stim-pauli-color-coordinates-3-4/v1"
    )

    provenance = bundle.metadata.provenance
    assert provenance["source"]["revision"] == _LEE_REVISION
    assert provenance["provider_id"] == "color_code_stim_tri_optimal"
    generation = provenance["resolved_generation"]
    assert generation["detector_coordinate_transformation"] == "color-code-stim-to-chromobius/v1"
    assert generation["constructor_arguments"] == {
        "d": distance,
        "d2": distance,
        "rounds": rounds,
        "circuit_type": "tri",
        "cnot_schedule": _SCHEDULE,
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
    assert generation["noise_model"]["resolved_probabilities"] == dict(noise)
    assert generation["rounds_conversion"] == {
        "catalog_rounds": rounds,
        "upstream_rounds": rounds,
        "unit": "full syndrome extraction cycle",
    }

    original_dem = _raw_dem(reference)
    normalized_dem = _raw_dem(circuit)
    # Each retained instruction includes the original Bernoulli probability
    # and whole-event detector/observable targets in the same column order.
    assert [i for i in original_dem.flattened() if i.type != "detector"] == [
        i for i in normalized_dem.flattened() if i.type != "detector"
    ]
    assert normalized_dem.num_detectors == original_dem.num_detectors == circuit.num_detectors
    assert normalized_dem.num_observables == original_dem.num_observables == 1
    assert normalized_dem.get_detector_coordinates() == circuit.get_detector_coordinates()

    original_samples = reference.compile_detector_sampler(seed=_SEED).sample(
        _SHOTS, separate_observables=True
    )
    normalized_samples = circuit.compile_detector_sampler(seed=_SEED).sample(
        _SHOTS, separate_observables=True
    )
    for actual, expected in zip(normalized_samples, original_samples):
        np.testing.assert_array_equal(actual, expected)
        if p == 0:
            assert not actual.any()
    original_dem_samples = original_dem.compile_sampler(seed=_SEED).sample(
        _SHOTS, return_errors=True
    )
    normalized_dem_samples = normalized_dem.compile_sampler(seed=_SEED).sample(
        _SHOTS, return_errors=True
    )
    for actual, expected in zip(normalized_dem_samples, original_dem_samples):
        np.testing.assert_array_equal(actual, expected)


def test_detector_coordinate_normalization_keeps_nested_repeats_shifts_and_tags():
    from qec_benchmark_catalog.providers.color_code_stim_tri_optimal import (
        normalize_detector_coordinates,
    )

    circuit = stim.Circuit("""
        QUBIT_COORDS[q](1, 2, 3, 4, 5) 0
        R 0
        M 0
        DETECTOR[initial](1, 2, 3, 0, 2) rec[-1]
        SHIFT_COORDS[initial](4, 5, 6, 0, 0)
        REPEAT[outer] 2 {
            REPEAT[inner] 3 {
                M 0
                DETECTOR[inside](1, 2, 3, 2, 1) rec[-1]
                SHIFT_COORDS[clock](0, 0, 1, 0, 0, 0)
            }
            M 0
            DETECTOR[outside](5, 6, 7, 0, 0) rec[-1]
            SHIFT_COORDS[offset](-1, 1, 1)
        }
        OBSERVABLE_INCLUDE[readout](0) rec[-1]
    """)
    source = circuit.copy()
    normalized = normalize_detector_coordinates(circuit)
    assert circuit == source
    assert _assert_annotation_change_only(source, normalized) == ["X"] + (["Z"] * 3 + ["X"]) * 2


@pytest.mark.parametrize(
    "instruction",
    [
        "DETECTOR rec[-1]",
        "DETECTOR(0,0,0,0) rec[-1]",
        "DETECTOR(0,0,0,0,0,0) rec[-1]",
        "DETECTOR(0,0,0,1,0) rec[-1]",
        "DETECTOR(0,0,0,0.5,0) rec[-1]",
        "DETECTOR(0,0,0,0,3) rec[-1]",
        "DETECTOR(0,0,0,0,0.5) rec[-1]",
        "SHIFT_COORDS(0,0,0,1)",
        "SHIFT_COORDS(0,0,0,0,-1)",
        "SHIFT_COORDS(0,0,0,0,0,1)",
    ],
)
def test_detector_coordinate_normalization_rejects_ambiguous_annotations(instruction):
    from qec_benchmark_catalog.providers.color_code_stim_tri_optimal import (
        normalize_detector_coordinates,
    )

    circuit = stim.Circuit(f"M 0\nREPEAT 2 {{\n    {instruction}\n}}")
    with pytest.raises(ValueError, match="DETECTOR|SHIFT_COORDS|detector|shift"):
        normalize_detector_coordinates(circuit)


@pytest.mark.parametrize("coordinate", [float("nan"), float("inf")])
def test_detector_coordinate_normalization_rejects_nonfinite_coordinates(coordinate):
    from qec_benchmark_catalog.providers.color_code_stim_tri_optimal import (
        normalize_detector_coordinates,
    )

    circuit = stim.Circuit()
    circuit.append("DETECTOR", [], [coordinate, 0, 0, 0, 0])
    with pytest.raises(ValueError, match="DETECTOR|detector"):
        normalize_detector_coordinates(circuit)


def test_tri_optimal_cli_offline_export_and_strict_verify(tmp_path, capsys):
    params = {"distance": 5, "rounds": 3, "memory_basis": "Z", "p": 0.001}
    options = ["--offline", "--cache-dir", str(tmp_path / "cache")]
    assert catalog_cli([*options, "list", "--extraction", "tri_optimal"]) == 0
    assert [entry["id"] for entry in json.loads(capsys.readouterr().out)] == [_RECIPE]

    output = tmp_path / "portable"
    arguments = ["fetch", _RECIPE, "--params", json.dumps(params), "--output", str(output)]
    assert catalog_cli([*options, *arguments]) == 0
    fetch = json.loads(capsys.readouterr().out)
    lock = output / "lock.json"
    assert fetch["lock"] == str(lock)
    assert fetch["identity"]["recipe_id"] == _RECIPE
    assert fetch["payload_kind"] == "circuit"

    catalog = Catalog.open(cache_dir=tmp_path / "empty-cache", offline=True)
    restored = catalog.load_lock(lock)
    assert restored.metadata.parameters == params
    assert fetch["payload_sha256"] == hashlib.sha256(str(restored.circuit).encode()).hexdigest()
    assert not catalog.cache_dir.exists()
    assert catalog_cli([*options, "validate", str(lock), "--strict-dem"]) == 0
    checks = json.loads(capsys.readouterr().out)
    assert any(check["name"] == "strict_raw_dem" and check["status"] == "passed" for check in checks)


@pytest.mark.parametrize(
    "parameters",
    [{"distance": 4}, {"distance": True}, {"rounds": 0}, {"p": -0.001}, {"memory_basis": "Y"}],
)
def test_tri_optimal_rejects_requests_outside_declared_domain(tmp_path, parameters):
    catalog = Catalog.open(cache_dir=tmp_path / "unused-cache", offline=True)
    with pytest.raises(ParameterError):
        catalog.resolve(_RECIPE, **parameters)
    assert not catalog.cache_dir.exists()


@pytest.mark.parametrize(
    ("recipe", "recipe_sha256", "provider_sha256", "circuit_sha256"),
    [
        (
            "color-code-stim-superdense",
            "b707f057a36dd80fd51f252db4cb7f9f2486d920c801d1207cb9485b2da19779",
            "0b2f4cb197fa461d6e1492e41fda194422b0eb159e090cf1885adb0a46bef615",
            "f683bd6485f66666ef71a0af839982a532b33d9a95c028f25eb947201a733d3c",
        ),
        (
            "clorco-superdense-uniform",
            "41e56d40a311649a2c63ddaf2a8a2314da8ecd7d6c1a8d39276fa731d8ab03fa",
            "f05307bb96128760bc0cc1d8fe996969489bc7dd5937754af883308228c71f2c",
            "a5400951ac2369db2de67f1a6842c9e2c82605de90f51228e2e1acb9dfe866a0",
        ),
    ],
)
def test_existing_superdense_recipe_records_and_circuits_keep_their_baseline_identity(
    tmp_path, recipe, recipe_sha256, provider_sha256, circuit_sha256
):
    # Captured separately from catalog 06f02b22915d with Stim 1.16.0.
    catalog = Catalog.open(cache_dir=tmp_path / "cache", offline=True)
    recipe_id = f"color/666/{recipe}"
    serialized = json.dumps(
        catalog.describe(recipe_id).to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    assert hashlib.sha256(serialized.encode()).hexdigest() == recipe_sha256
    request = catalog.resolve(recipe_id, distance=5, rounds=3, p=0.001, memory_basis="Z")
    assert request.to_dict()["provider_version"] == f"sha256:{provider_sha256}"
    bundle = catalog.materialize(request)
    assert hashlib.sha256(str(bundle.circuit).encode()).hexdigest() == circuit_sha256
