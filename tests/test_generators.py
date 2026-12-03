"""Regression evidence for source-preserving generator adapters.

Golden circuit hashes were compared to pristine pinned source modules in isolated
processes, rather than recorded only from these adapters. The release audit also
exercises d=3,5, every named BB size, both supported bases, boundary rounds, and
p=0/0.001. These tests do not estimate a logical error rate or code distance.
"""
from __future__ import annotations

import hashlib
from importlib.resources import files
import json
from pathlib import Path

import pytest
import numpy as np

from qec_benchmark_catalog import Catalog
from qec_benchmark_catalog.errors import ParameterError, ReferenceOnlyError


FIXTURES = json.loads((Path(__file__).parent / "data/generator_fixtures.json").read_text())


@pytest.fixture
def catalog(tmp_path):
    return Catalog.open(cache_dir=tmp_path / "cache", offline=True)


@pytest.mark.parametrize("case", FIXTURES["cases"], ids=lambda c: c["recipe_id"] + "/" + str(c["parameters"]))
def test_circuit_matches_pristine_source_fixture(catalog, case):
    bundle = catalog.load(case["recipe_id"], **case["parameters"])
    circuit = bundle.circuit
    assert hashlib.sha256(str(circuit).encode()).hexdigest() == case["sha256"]
    for key in ("num_qubits", "num_detectors", "num_observables"):
        assert getattr(circuit, key) == case[key]
    assert all(bundle.metadata.code[key] == case[key] for key in ("n", "k", "d"))
    source = bundle.metadata.provenance["source"]
    assert source["revision"] == FIXTURES["sources"][case["upstream_source_id"]]
    assert bundle.metadata.capabilities["strict_raw_dem"]
    assert bundle.metadata.capabilities["detector_basis_labels"]


GENERATORS = sorted({c["recipe_id"] for c in FIXTURES["cases"]})


@pytest.mark.parametrize("recipe_id", GENERATORS)
def test_boundary_rounds_noiseless_memory(catalog, recipe_id):
    recipe = catalog.describe(recipe_id).to_dict()
    parameters = {key: definition["default"] for key, definition in recipe["parameter_schema"]["properties"].items()}
    parameters["rounds"] = recipe["parameter_schema"]["properties"]["rounds"]["minimum"]
    parameters["p"] = 0
    if "distance" in parameters:
        parameters["distance"] = 5
    for basis in recipe["parameter_schema"]["properties"]["memory_basis"]["enum"]:
        bundle = catalog.load(recipe_id, **{**parameters, "memory_basis": basis})
        detectors, observables = bundle.circuit.compile_detector_sampler(seed=4).sample(8, separate_observables=True)
        assert not detectors.any()
        assert not observables.any()


@pytest.mark.parametrize("basis", ["X", "Z"])
def test_gong_detector_selection_is_explicit(catalog, basis):
    parameters = {"code_instance": "bb72", "rounds": 3, "memory_basis": basis, "p": 0.001}
    selected = catalog.load("bb/bravyi/gong-uniform", **parameters)
    both = catalog.load("bb/bravyi/gong-uniform-all-detectors", **parameters)
    assert selected.circuit.num_detectors == 36 * (parameters["rounds"] + 1)
    assert both.circuit.num_detectors == 72 * parameters["rounds"]
    assert set(selected.metadata.structure["detector_bases"]) == {basis}
    assert both.metadata.structure["detector_bases"] == [basis] * 36 + (["Z"] * 36 + ["X"] * 36) * 2 + [basis] * 36
    assert selected.circuit.num_observables == both.circuit.num_observables == 12


def _gf2_rank(matrix):
    pivots = {}
    for row in matrix:
        bits = sum(int(bit) << index for index, bit in enumerate(row))
        while bits:
            column = bits.bit_length() - 1
            if column not in pivots:
                pivots[column] = bits
                break
            bits ^= pivots[column]
    return len(pivots)


@pytest.mark.parametrize("n,args", [
    (72, (6, 6, [3], [1, 2], [1, 2], [3])),
    (144, (12, 6, [3], [1, 2], [1, 2], [3])),
    (288, (12, 12, [3], [2, 7], [1, 2], [3])),
])
def test_named_bb_css_code_and_logical_invariants(n, args):
    from qec_benchmark_catalog._vendor.gong.codes_q import create_bivariate_bicycle_codes

    code, _, _ = create_bivariate_bicycle_codes(*args)
    assert code.hx.shape[1] == code.hz.shape[1] == n
    assert not np.any(code.hx @ code.hz.T % 2)
    assert n - _gf2_rank(code.hx) - _gf2_rank(code.hz) == 12
    assert not np.any(code.hx @ code.lz.T % 2)
    assert not np.any(code.hz @ code.lx.T % 2)
    assert _gf2_rank(code.lx @ code.lz.T % 2) == 12


def test_middle_out_reports_expanded_geometry_and_half_cycle_conversion(catalog):
    bundle = catalog.load("color/666/clorco-middle-out-uniform", distance=5, rounds=3, memory_basis="Z", p=0.001)
    assert bundle.metadata.code["n"] == 23
    assert bundle.circuit.num_qubits == 23
    assert bundle.metadata.structure["x_ancilla_ids"] is None
    assert bundle.metadata.structure["z_ancilla_ids"] is None
    conversion = bundle.metadata.provenance["resolved_generation"]["rounds_conversion"]
    assert conversion["catalog_rounds"] == 3
    assert conversion["upstream_rounds"] == 6


@pytest.mark.parametrize("recipe_id", [
    "surface/rotated/clorco-uniform-cx", "surface/rotated/clorco-si1000-cz",
    "color/666/clorco-superdense-uniform", "color/666/clorco-superdense-si1000",
    "color/666/nvidia-superdense-nearest-neighbor", "color/666/nvidia-superdense-long-range",
])
def test_unsupported_single_cycle_rejected_before_upstream(catalog, recipe_id):
    with pytest.raises(ParameterError):
        catalog.resolve(recipe_id, rounds=1)


def test_failed_upstream_long_range_x_is_excluded(catalog):
    with pytest.raises(ParameterError):
        catalog.resolve("color/666/nvidia-superdense-long-range", memory_basis="X")


def test_unlicensed_blue_source_is_reference_only(catalog):
    recipe = catalog.describe("bb/bravyi/blue-reference")
    assert recipe.kind == "reference"
    with pytest.raises(ReferenceOnlyError):
        catalog.load(recipe.id)


def test_vendored_implementation_and_licenses_match_ledger():
    root = files("qec_benchmark_catalog").joinpath("_vendor")
    ledger = json.loads(root.joinpath("UPSTREAM.json").read_text())
    for source in ledger:
        assert hashlib.sha256(root.joinpath(source["license_path"]).read_bytes()).hexdigest() == source["license_sha256"]
        for notice in source["notices"]:
            assert hashlib.sha256(root.joinpath(notice["path"]).read_bytes()).hexdigest() == notice["sha256"]
        for entry in source["files"]:
            assert hashlib.sha256(root.joinpath(entry["path"]).read_bytes()).hexdigest() == entry["vendored_sha256"]
