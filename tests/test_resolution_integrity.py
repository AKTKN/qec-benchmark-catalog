"""Resolution must remain offline and bind the executed implementation."""
from __future__ import annotations

from copy import deepcopy
import shutil

import pytest

from qec_benchmark_catalog import Catalog
from qec_benchmark_catalog import providers
from qec_benchmark_catalog.errors import IntegrityError, ParameterError, SchemaError


BASELINE = "surface/rotated/stim-uniform"
PARAMETERS = dict(distance=3, rounds=3, memory_basis="X", p=0.001)


@pytest.fixture(autouse=True)
def prohibit_network(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("Schema resolution must never retrieve external resources")

    monkeypatch.setattr("urllib.request.urlopen", fail)


@pytest.fixture
def local_catalog(tmp_path):
    return Catalog.open(cache_dir=tmp_path / "cache", offline=True)


@pytest.mark.parametrize("keyword", ["$ref", "$dynamicRef", "$recursiveRef"])
@pytest.mark.parametrize("nested", [False, True], ids=["root", "nested"])
def test_catalog_rejects_external_schema_references_without_network(
    local_catalog, keyword, nested
):
    document = local_catalog.snapshot()
    recipe = next(r for r in document["recipes"] if r["id"] == BASELINE)
    schema = recipe["parameter_schema"]
    target = schema["properties"]["distance"] if nested else schema
    target[keyword] = "https://example.invalid/parameter-schema.json"
    with pytest.raises(SchemaError):
        Catalog(
            document, data_root=local_catalog.data_root,
            cache_dir=local_catalog.cache_dir, offline=True,
        )


def test_local_schema_reference_resolves_and_enforces_its_constraints(local_catalog):
    document = local_catalog.snapshot()
    recipe = next(r for r in document["recipes"] if r["id"] == BASELINE)
    schema = recipe["parameter_schema"]
    schema["$defs"] = {"distance": deepcopy(schema["properties"]["distance"])}
    schema["properties"]["distance"] = {"type": "integer", "$ref": "#/$defs/distance"}
    catalog = Catalog(
        document, data_root=local_catalog.data_root,
        cache_dir=local_catalog.cache_dir, offline=True,
    )
    assert catalog.resolve(BASELINE, **PARAMETERS).parameters == PARAMETERS
    with pytest.raises(ParameterError):
        catalog.resolve(BASELINE, **{**PARAMETERS, "distance": 4})


def test_vendored_tamper_is_detected_before_instance_cache_reuse(
    local_catalog, monkeypatch, tmp_path
):
    copied_vendor = tmp_path / "vendor-copy"
    shutil.copytree(
        providers._VENDOR_ROOT, copied_vendor,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    monkeypatch.setattr(providers, "_VENDOR_ROOT", copied_vendor)
    recipe_id = "bb/bravyi/gong-uniform"
    parameters = dict(code_instance="bb72", rounds=1, memory_basis="X", p=0.001)
    bundle = local_catalog.load(recipe_id, **parameters)
    cached_lock = (
        local_catalog.cache_dir / "instances" / bundle.metadata.identity["request_id"] / "lock.json"
    )
    assert cached_lock.is_file()

    def prohibit_cached_load(*args, **kwargs):
        pytest.fail("Vendored bytes must be verified before reusing an existing instance")

    monkeypatch.setattr(local_catalog, "load_lock", prohibit_cached_load)
    implementation = copied_vendor / "gong" / "build_circuit.py"
    implementation.write_bytes(implementation.read_bytes() + b"\n# altered vendored implementation\n")
    with pytest.raises(IntegrityError, match="SHA256"):
        local_catalog.load(recipe_id, **parameters)
