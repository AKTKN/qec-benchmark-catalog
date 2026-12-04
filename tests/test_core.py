from __future__ import annotations

import json
import subprocess
import sys
from copy import deepcopy

import pytest
import stim

from qec_benchmark_catalog import Catalog, ProviderOutput, register_provider
from qec_benchmark_catalog.errors import (
    IntegrityError, ParameterError, ProviderError, SchemaError, UnknownRecipeError,
)
from qec_benchmark_catalog.models import ResolvedRequest

BASELINE = "surface/rotated/stim-uniform"
PARAMS = {"distance": 5, "rounds": 5, "memory_basis": "Z", "p": 0.001}


@pytest.fixture
def catalog(tmp_path):
    return Catalog.open(cache_dir=tmp_path / "cache", offline=True)


def test_discovery_is_offline_and_does_not_prepare(catalog):
    found = catalog.search(family="surface")
    assert len(found) >= 3
    assert all(r.family == "surface" for r in found)
    assert not catalog.cache_dir.exists()
    assert catalog.describe(BASELINE).source["revision"] == "1.16.0"
    assert catalog.available(BASELINE) == []


@pytest.mark.parametrize("basis", ["X", "Z"])
@pytest.mark.parametrize("distance", [3, 5, 7])
def test_stim_recipe_matches_pinned_upstream_and_semantics(catalog, basis, distance):
    params = {**PARAMS, "memory_basis": basis, "distance": distance, "rounds": distance}
    bundle = catalog.load(BASELINE, **params)
    expected = stim.Circuit.generated(f"surface_code:rotated_memory_{basis.lower()}",
        distance=distance, rounds=distance, after_clifford_depolarization=.001,
        before_round_data_depolarization=.001, before_measure_flip_probability=.001,
        after_reset_flip_probability=.001)
    assert bundle.circuit == expected
    assert bundle.metadata.code["n"] == distance**2
    assert len(bundle.metadata.structure["data_qubit_ids"]) == distance**2
    assert len(bundle.metadata.structure["detector_bases"]) == bundle.circuit.num_detectors
    assert set(bundle.metadata.structure["detector_bases"]) == {"X", "Z"}
    assert bundle.metadata.capabilities["detector_basis_labels"]
    assert bundle.metadata.provenance["source_sha256"] is None
    assert bundle.metadata.provenance["resolved_generation"]["arguments"]["rounds"] == distance


def test_default_resolution_is_explicit_and_stable(catalog):
    first = catalog.resolve(BASELINE, distance=5, rounds=5, p=.001)
    second = catalog.resolve(BASELINE, **PARAMS)
    assert first.request_id == second.request_id
    assert first.parameters == PARAMS
    assert first.request_id != catalog.resolve(BASELINE, **{**PARAMS, "rounds": 6}).request_id
    assert first.request_id != catalog.resolve(BASELINE, **{**PARAMS, "p": .002}).request_id


@pytest.mark.parametrize("key,value", [
    ("distance", True), ("distance", 5.0), ("distance", 4), ("distance", 33),
    ("rounds", False), ("rounds", 0), ("p", True), ("p", float("nan")),
    ("p", float("inf")), ("p", -.001), ("memory_basis", "Y"), ("noise", "si1000"),
])
def test_invalid_parameters_are_rejected_before_build(catalog, key, value):
    with pytest.raises(ParameterError):
        catalog.resolve(BASELINE, **{**PARAMS, key: value})
    assert not catalog.cache_dir.exists()


def test_unknown_recipe_and_snapshot(catalog):
    with pytest.raises(UnknownRecipeError):
        catalog.describe("surface")
    with pytest.raises(SchemaError):
        Catalog.open("unknown-release")


def test_caller_cannot_mutate_snapshot_through_views(catalog):
    info = catalog.describe(BASELINE)
    document = info.to_dict()
    document["source"]["revision"] = "changed"
    params = info.parameter_schema
    params["properties"]["rounds"]["minimum"] = -100
    assert catalog.describe(BASELINE).source["revision"] == "1.16.0"
    assert catalog.describe(BASELINE).parameter_schema["properties"]["rounds"]["minimum"] == 1


def test_changed_resolved_request_is_rejected(catalog):
    value = catalog.resolve(BASELINE, **PARAMS).to_dict()
    value["parameters"]["rounds"] = 6
    with pytest.raises(IntegrityError):
        catalog.materialize(ResolvedRequest(value))


def test_export_and_local_lock_roundtrip(catalog, tmp_path):
    bundle = catalog.load(BASELINE, **PARAMS)
    lock = bundle.export(tmp_path / "portable")
    other = Catalog.open(cache_dir=tmp_path / "empty-cache", offline=True)
    loaded = other.load_lock(lock)
    assert loaded.circuit == bundle.circuit
    assert loaded.metadata.to_dict() == bundle.metadata.to_dict()
    assert not other.cache_dir.exists()
    # Re-exporting an unchanged portable artifact is idempotent.
    assert loaded.export(tmp_path / "portable") == lock


def test_mutating_stim_object_is_detected(catalog, tmp_path):
    bundle = catalog.load(BASELINE, **PARAMS)
    bundle.circuit.append("X_ERROR", [1], .03)
    with pytest.raises(IntegrityError):
        bundle.export(tmp_path / "mutated")
    with pytest.raises(IntegrityError):
        catalog.validate(bundle)


def test_lock_request_tampering(catalog, tmp_path):
    lock = catalog.load(BASELINE, **PARAMS).export(tmp_path / "portable")
    data = json.loads(lock.read_text())
    data["request"]["parameters"]["p"] = .01
    lock.write_text(json.dumps(data))
    with pytest.raises(IntegrityError, match="request identity"):
        catalog.load_lock(lock)


def test_cache_reuse_avoids_provider_execution(catalog, monkeypatch):
    bundle = catalog.load(BASELINE, **PARAMS)
    import qec_benchmark_catalog.providers.stim_builtin as module
    def fail(*args):
        raise AssertionError("provider execution or input acquisition despite prepared cache")
    monkeypatch.setattr(module, "build", fail)
    monkeypatch.setattr(catalog, "_provider_inputs", fail)
    assert catalog.load(BASELINE, **PARAMS).circuit == bundle.circuit


def test_registered_provider_and_external_snapshot(catalog, tmp_path):
    name = "example-test-provider"
    def build(parameters, recipe):
        from qec_benchmark_catalog.providers.stim_builtin import build as upstream
        result = upstream(parameters, recipe)
        assert isinstance(result, ProviderOutput)
        return result
    register_provider(name, build, version="fixture-v1")
    document = catalog.snapshot()
    recipe = deepcopy(next(r for r in document["recipes"] if r["id"] == BASELINE))
    recipe["id"] = "surface/rotated/explicit-test-provider"
    recipe["provider"] = name
    document["recipes"] = [recipe]
    document["snapshot_id"] = "external-test"
    path = tmp_path / "external.json"
    path.write_text(json.dumps(document))
    external = Catalog.open(path, cache_dir=tmp_path / "external-cache", offline=True)
    bundle = external.load(recipe["id"], **PARAMS)
    assert bundle.metadata.provenance["provider_version"] == "fixture-v1"
    with pytest.raises(ProviderError):
        register_provider("stim", build, version="override")


def test_catalog_rejects_duplicate_ids(catalog, tmp_path):
    document = catalog.snapshot()
    document["recipes"].append(deepcopy(document["recipes"][0]))
    with pytest.raises(SchemaError, match="Duplicate recipe"):
        Catalog(document, data_root=tmp_path, cache_dir=tmp_path / "cache")


def test_catalog_rejects_unregistered_code_execution(catalog, tmp_path):
    document = catalog.snapshot()
    recipe = next(r for r in document["recipes"] if r["id"] == BASELINE)
    recipe["provider"] = "os:system"
    external = Catalog(document, data_root=tmp_path, cache_dir=tmp_path / "cache")
    with pytest.raises(ProviderError, match="Unknown provider"):
        external.resolve(BASELINE, **PARAMS)


def test_cli_discovery_fetch_validate(tmp_path):
    base = [sys.executable, "-m", "qec_benchmark_catalog", "--cache-dir", str(tmp_path / "cache"), "--offline"]
    listed = subprocess.run(base + ["list", "--family", "surface"], capture_output=True, text=True, check=True)
    assert BASELINE in [r["id"] for r in json.loads(listed.stdout)]
    fetched = subprocess.run(base + ["fetch", BASELINE, "--params", json.dumps(PARAMS),
        "--output", str(tmp_path / "bundle")], capture_output=True, text=True, check=True)
    exported = json.loads(fetched.stdout)
    assert exported["payload_kind"] == "circuit"
    assert exported["payload_sha256"] == exported["circuit_sha256"]
    lock = exported["lock"]
    checked = subprocess.run(base + ["validate", lock, "--strict-dem"], capture_output=True, text=True, check=True)
    assert any(c["name"] == "strict_raw_dem" for c in json.loads(checked.stdout))
    failed = subprocess.run(base + ["fetch", BASELINE, "--params", '{"p":0.001}',
        "--output", str(tmp_path / "bad")], capture_output=True, text=True)
    assert failed.returncode == 2
    assert "ParameterError" in failed.stderr
