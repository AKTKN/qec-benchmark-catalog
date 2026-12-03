"""Offline source-byte, selection, portable-lock and remote-loader regressions.

Remote responses below are synthetic. The default suite never downloads source
material, and does not require the noncommercial IonQ files.
"""
from __future__ import annotations

import hashlib
import io
import json
from copy import deepcopy
from importlib.resources import files
from pathlib import Path
import zipfile

import pytest

from qec_benchmark_catalog import Catalog
from qec_benchmark_catalog import artifacts as artifact_io
from qec_benchmark_catalog._util import digest_bytes, json_bytes
from qec_benchmark_catalog.errors import IntegrityError, OfflineError, ParameterError
from qec_benchmark_catalog.errors import SourceUnavailableError


DATA_ROOT = Path(str(files("qec_benchmark_catalog").joinpath("data")))
SNAPSHOT = json.loads((DATA_ROOT / "catalog.json").read_text(encoding="utf-8"))
BUNDLED_CASES = [
    (recipe["id"], artifact)
    for recipe in SNAPSHOT["recipes"]
    for artifact in recipe.get("artifacts", [])
    if artifact.get("bundled_path")
]
SIMPLE_STIM = b"R 0\nX_ERROR(0.01) 0\nM 0\nDETECTOR rec[-1]\nOBSERVABLE_INCLUDE(0) rec[-1]\n"


@pytest.fixture(autouse=True)
def prohibit_live_network(monkeypatch):
    def fail(*args, **kwargs):
        pytest.fail("The artifact integrity suite must not access the live network")

    monkeypatch.setattr(artifact_io.urllib.request, "urlopen", fail)


@pytest.fixture(scope="module")
def catalog(tmp_path_factory):
    return Catalog.open(cache_dir=tmp_path_factory.mktemp("artifact-cache"), offline=True)


@pytest.mark.parametrize(
    "recipe_id,artifact", BUNDLED_CASES, ids=[a["id"] for _, a in BUNDLED_CASES]
)
def test_every_bundled_artifact_loads_with_original_bytes(catalog, recipe_id, artifact):
    bundle = catalog.load(recipe_id, **artifact["parameters"])
    original = (DATA_ROOT / artifact["bundled_path"]).read_bytes()
    assert bundle.source_bytes == original
    assert len(original) == artifact["size_bytes"]
    assert hashlib.sha256(original).hexdigest() == artifact["sha256"]
    assert bundle.metadata.parameters == artifact["parameters"]
    assert bundle.metadata.identity["recipe_id"] == recipe_id
    assert bundle.metadata.provenance["source_sha256"] == artifact["sha256"]
    assert bundle.metadata.provenance["artifact_id"] == artifact["id"]
    assert bundle.metadata.provenance["circuit_sha256"] == digest_bytes(
        str(bundle.circuit).encode("utf-8")
    )
    assert bundle.metadata.capabilities["strict_raw_dem"] is True
    assert bundle.metadata.code["n"] == artifact["metadata"]["code"]["n"]
    for field in ("num_qubits", "num_measurements", "num_detectors", "num_observables", "num_ticks"):
        assert bundle.metadata.structure[field] == getattr(bundle.circuit, field)


def test_same_parameters_select_different_explicit_surface_sources(catalog):
    parameters = dict(distance=5, rounds=5, memory_basis="X", p=0.001)
    bundles = [
        catalog.load(f"surface/rotated/{name}", **parameters)
        for name in ("tesseract-si1000", "relay-uniform", "pymatching-uniform")
    ]
    assert {b.metadata.identity["source_id"] for b in bundles} == {
        "tesseract", "relay", "pymatching"
    }
    assert len({b.metadata.identity["request_id"] for b in bundles}) == 3
    # Request identity includes source, even if two publishers distribute
    # byte-identical circuits. Byte inequality is deliberately not required.
    for bundle in bundles:
        assert bundle.metadata.provenance["source"]["id"] == bundle.metadata.identity["source_id"]


@pytest.mark.parametrize(
    "recipe_id,parameters",
    [
        ("surface/rotated/tesseract-si1000", dict(distance=3, rounds=5, memory_basis="X", p=0.001)),
        ("bb/bravyi/relay-uniform", dict(code_instance="bb72", rounds=12, memory_basis="X", p=0.001)),
    ],
)
def test_individually_supported_values_do_not_imply_joint_availability(catalog, recipe_id, parameters):
    recipe = catalog.describe(recipe_id).to_dict()
    for key, value in parameters.items():
        assert value in recipe["parameter_schema"]["properties"][key]["enum"]
    with pytest.raises(ParameterError):
        catalog.resolve(recipe_id, **parameters)


def test_google_metadata_preserves_dataset_patch_and_unknown_scalar_noise(catalog):
    recipe_id = "color/666/google-superdense-si1000"
    params = dict(distance=3, rounds=5, memory_basis="X", dataset="dataset_2", patch="d3_west")
    bundle = catalog.load(recipe_id, **params)
    assert bundle.metadata.parameters == params
    assert bundle.metadata.noise["parameters"] == {}
    assert bundle.metadata.noise["p"] is None
    assert bundle.metadata.provenance["source_locator"]["archive"]["member"].endswith(
        "dataset_2/d3_west/X/r05/circuit_noisy_si1000.stim"
    )
    with pytest.raises(ParameterError):
        catalog.resolve(recipe_id, **params, p=0.001)


def test_noncommercial_artifacts_are_resolvable_but_not_shipped(catalog, tmp_path):
    recipe_id = "bb/bravyi/beamsearch-uniform"
    recipe = catalog.describe(recipe_id).to_dict()
    isolated = Catalog.open(cache_dir=tmp_path / "empty-cache", offline=True)
    for artifact in recipe["artifacts"]:
        assert "bundled_path" not in artifact
        request = isolated.resolve(recipe_id, **artifact["parameters"])
        assert request.artifact["sha256"] == artifact["sha256"]
        with pytest.raises(OfflineError):
            isolated.materialize(request)


def test_cached_original_corruption_is_not_silently_replaced(tmp_path):
    _, artifact = BUNDLED_CASES[0]
    cache = tmp_path / "cache"
    location = cache / "sources" / f"{artifact['sha256']}.stim"
    location.parent.mkdir(parents=True)
    location.write_bytes(b"corrupt source cache\n")
    with pytest.raises(IntegrityError, match="SHA256"):
        artifact_io.obtain_artifact(artifact, data_root=DATA_ROOT, cache_dir=cache, offline=True)
    assert location.read_bytes() == b"corrupt source cache\n"


@pytest.mark.parametrize("path_kind", ["parent", "absolute", "symlink"])
def test_external_snapshot_rejects_bundled_paths_outside_root(tmp_path, path_kind):
    recipe_id, original_artifact = BUNDLED_CASES[0]
    document = deepcopy(SNAPSHOT)
    root = tmp_path / "snapshot"
    root.mkdir()
    outside = tmp_path / "outside.stim"
    outside.write_bytes((DATA_ROOT / original_artifact["bundled_path"]).read_bytes())
    recipe = next(r for r in document["recipes"] if r["id"] == recipe_id)
    artifact = next(a for a in recipe["artifacts"] if a["id"] == original_artifact["id"])
    if path_kind == "parent":
        artifact["bundled_path"] = "../outside.stim"
    elif path_kind == "absolute":
        artifact["bundled_path"] = str(outside)
    else:
        (root / "external.stim").symlink_to(outside)
        artifact["bundled_path"] = "external.stim"
    snapshot_path = root / "catalog.json"
    snapshot_path.write_text(json.dumps(document), encoding="utf-8")
    custom = Catalog.open(snapshot_path, cache_dir=tmp_path / "cache", offline=True)
    with pytest.raises(IntegrityError, match="path|root"):
        custom.load(recipe_id, **artifact["parameters"])


def test_portable_artifact_lock_roundtrip_is_offline(catalog, tmp_path):
    recipe_id, artifact = BUNDLED_CASES[0]
    bundle = catalog.load(recipe_id, **artifact["parameters"])
    lock_path = bundle.export(tmp_path / "export")
    independent = Catalog.open(cache_dir=tmp_path / "unrelated-cache", offline=True)
    restored = independent.load_lock(lock_path)
    assert restored.circuit == bundle.circuit
    assert restored.source_bytes == bundle.source_bytes
    assert restored.metadata.to_dict() == bundle.metadata.to_dict()
    assert restored.export(lock_path.parent) == lock_path


@pytest.mark.parametrize("filename", ["circuit.stim", "metadata.json", "source.stim"])
def test_portable_bundle_corruption_is_detected(catalog, tmp_path, filename):
    recipe_id, artifact = BUNDLED_CASES[0]
    bundle = catalog.load(recipe_id, **artifact["parameters"])
    lock_path = bundle.export(tmp_path / "export")
    path = lock_path.parent / filename
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(IntegrityError, match="SHA256"):
        catalog.load_lock(lock_path)


def test_export_rejects_mutated_original_bytes(catalog, tmp_path):
    recipe_id, artifact = BUNDLED_CASES[0]
    bundle = catalog.load(recipe_id, **artifact["parameters"])
    bundle.source_bytes += b"\n# changed after load\n"
    with pytest.raises(IntegrityError, match="SHA256"):
        bundle.export(tmp_path / "invalid-export")
    assert not (tmp_path / "invalid-export" / "lock.json").exists()


def test_lock_rejects_metadata_with_inconsistent_recipe_identity(catalog, tmp_path):
    recipe_id, artifact = BUNDLED_CASES[0]
    bundle = catalog.load(recipe_id, **artifact["parameters"])
    lock_path = bundle.export(tmp_path / "export")
    metadata_path = lock_path.parent / "metadata.json"
    metadata = json.loads(metadata_path.read_bytes())
    metadata["identity"]["recipe_id"] = "surface/rotated/incorrect-source"
    metadata_bytes = json_bytes(metadata)
    metadata_path.write_bytes(metadata_bytes)
    lock = json.loads(lock_path.read_bytes())
    lock["metadata_sha256"] = digest_bytes(metadata_bytes)
    lock_path.write_bytes(json_bytes(lock))
    with pytest.raises(IntegrityError):
        catalog.load_lock(lock_path)


@pytest.mark.parametrize(
    "field,replacement",
    [
        ("artifact_id", "a-different-published-artifact"),
        ("source_locator", {"url": "https://example.invalid/different.stim"}),
        ("source_sha256", "0" * 64),
        ("provider_id", "different-provider"),
        ("provider_version", "different-provider/0.0.0"),
        ("environment", {"python": "0.0.0", "stim": "0.0.0"}),
    ],
)
def test_lock_rejects_provenance_inconsistent_with_request(
    catalog, tmp_path, field, replacement
):
    recipe_id, artifact = BUNDLED_CASES[0]
    bundle = catalog.load(recipe_id, **artifact["parameters"])
    lock_path = bundle.export(tmp_path / "export")
    metadata_path = lock_path.parent / "metadata.json"
    metadata = json.loads(metadata_path.read_bytes())
    metadata["provenance"][field] = replacement
    metadata_bytes = json_bytes(metadata)
    metadata_path.write_bytes(metadata_bytes)
    lock = json.loads(lock_path.read_bytes())
    lock["metadata_sha256"] = digest_bytes(metadata_bytes)
    lock_path.write_bytes(json_bytes(lock))
    # Original bytes are optional in portable exports. Even without those bytes,
    # the metadata's source identity must agree with the pinned request.
    (lock_path.parent / "source.stim").unlink()
    with pytest.raises(IntegrityError):
        catalog.load_lock(lock_path)


class _Response(io.BytesIO):
    def __init__(self, data, *, status=200, headers=None):
        super().__init__(data)
        self.status = status
        self.headers = headers or {}


def _remote_artifact(data=SIMPLE_STIM):
    return {
        "id": "synthetic-remote-artifact",
        "sha256": digest_bytes(data),
        "size_bytes": len(data),
        "locator": {"url": "https://example.invalid/circuit.stim"},
    }


def test_http_fetch_verifies_and_caches_before_offline_reuse(monkeypatch, tmp_path):
    calls = []

    def urlopen(request, timeout):
        calls.append(request.full_url)
        return _Response(SIMPLE_STIM)

    monkeypatch.setattr(artifact_io.urllib.request, "urlopen", urlopen)
    artifact = _remote_artifact()
    options = dict(data_root=tmp_path / "data", cache_dir=tmp_path / "cache")
    data, origin = artifact_io.obtain_artifact(artifact, **options, offline=False)
    assert data == SIMPLE_STIM
    assert origin == "downloaded"
    cached, origin = artifact_io.obtain_artifact(artifact, **options, offline=True)
    assert cached == data
    assert origin == "cache"
    assert calls == [artifact["locator"]["url"]]


@pytest.mark.parametrize("defect", ["digest", "length"])
def test_http_integrity_failure_does_not_populate_cache(monkeypatch, tmp_path, defect):
    data = SIMPLE_STIM if defect == "length" else SIMPLE_STIM + b"# bad\n"
    monkeypatch.setattr(artifact_io.urllib.request, "urlopen", lambda *a, **k: _Response(data))
    artifact = _remote_artifact()
    if defect == "length":
        artifact["size_bytes"] += 1
    cache = tmp_path / "cache"
    with pytest.raises(IntegrityError):
        artifact_io.obtain_artifact(artifact, data_root=tmp_path, cache_dir=cache, offline=False)
    assert not (cache / "sources" / f"{artifact['sha256']}.stim").exists()


def test_http_loader_rejects_insecure_locator(tmp_path):
    artifact = _remote_artifact()
    artifact["locator"]["url"] = "http://example.invalid/circuit.stim"
    with pytest.raises(SourceUnavailableError, match="HTTPS"):
        artifact_io.obtain_artifact(
            artifact, data_root=tmp_path, cache_dir=tmp_path / "cache", offline=False
        )


def _zip_fixture(compression=zipfile.ZIP_DEFLATED):
    stream = io.BytesIO()
    member = "release/v1/selected.stim"
    with zipfile.ZipFile(stream, "w", compression=compression) as archive:
        archive.writestr("unrelated.txt", b"other upstream data")
        archive.writestr(member, SIMPLE_STIM)
        info = archive.getinfo(member)
    locator = {
        "url": "https://example.invalid/release.zip",
        "archive": {
            "member": member,
            "header_offset": info.header_offset,
            "compressed_size": info.compress_size,
            "crc32": info.CRC,
        },
    }
    return stream.getvalue(), locator


def _serve_ranges(monkeypatch, archive_bytes, *, status=206, wrong_range=False):
    requests = []

    def urlopen(request, timeout):
        value = request.get_header("Range")
        assert value is not None, "ZIP access must use bounded byte ranges"
        start, end = map(int, value.removeprefix("bytes=").split("-"))
        requests.append((start, end))
        content_range = f"bytes {start}-{end}/{len(archive_bytes)}"
        if wrong_range:
            content_range = f"bytes {start + 1}-{end + 1}/{len(archive_bytes)}"
        return _Response(
            archive_bytes[start:end + 1], status=status, headers={"Content-Range": content_range}
        )

    monkeypatch.setattr(artifact_io.urllib.request, "urlopen", urlopen)
    return requests


@pytest.mark.parametrize("compression", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
def test_zip_range_extraction_uses_only_selected_member(monkeypatch, tmp_path, compression):
    archive_bytes, locator = _zip_fixture(compression)
    calls = _serve_ranges(monkeypatch, archive_bytes)
    artifact = _remote_artifact()
    artifact["locator"] = locator
    data, origin = artifact_io.obtain_artifact(
        artifact, data_root=tmp_path, cache_dir=tmp_path / "cache", offline=False
    )
    assert data == SIMPLE_STIM
    assert origin == "downloaded"
    assert len(calls) == 2
    offset = locator["archive"]["header_offset"]
    assert calls[0] == (offset, offset + 29)
    assert calls[1][0] == offset + 30
    assert sum(end - start + 1 for start, end in calls) < len(archive_bytes)


@pytest.mark.parametrize("defect", ["status", "content-range"])
def test_zip_rejects_server_that_does_not_honor_exact_range(monkeypatch, defect):
    archive_bytes, locator = _zip_fixture()
    _serve_ranges(
        monkeypatch, archive_bytes, status=200 if defect == "status" else 206,
        wrong_range=defect == "content-range",
    )
    expected_error = SourceUnavailableError if defect == "status" else IntegrityError
    with pytest.raises(expected_error, match="range"):
        artifact_io._zip_member(locator)


@pytest.mark.parametrize("defect", ["member", "crc"])
def test_zip_rejects_member_identity_or_crc_mismatch(monkeypatch, defect):
    archive_bytes, locator = _zip_fixture()
    _serve_ranges(monkeypatch, archive_bytes)
    if defect == "member":
        locator["archive"]["member"] = "release/v1/different.stim"
    else:
        locator["archive"]["crc32"] ^= 1
    with pytest.raises(IntegrityError, match="member|CRC"):
        artifact_io._zip_member(locator)
