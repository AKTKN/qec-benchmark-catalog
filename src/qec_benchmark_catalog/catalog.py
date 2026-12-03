"""Source-qualified circuit resolution and materialization."""
from __future__ import annotations

import importlib.metadata
import json
import math
import os
import sys
from copy import deepcopy
from importlib.resources import files
from pathlib import Path
from typing import Any

import warnings

from ._util import checked_relative, digest_bytes, digest_json, read_json, verify_digest
from .artifacts import obtain_artifact, verify_source_bytes
from .errors import (IntegrityError, ParameterError, ProviderError, ReferenceOnlyError,
                     SchemaError, UnknownRecipeError)
from .models import CircuitBundle, CircuitMetadata, RecipeInfo, ResolvedRequest, DemBundle, DemOnlyWarning
from .providers import get_provider
from .validation import circuit_checks, parameter_errors, validate_catalog, validate_document

PACKAGE_VERSION = "0.0.1"
SCHEMA_VERSION = "0.2.0"


def _environment() -> dict[str, str]:
    versions = {"python": sys.version.split()[0], "qec-benchmark-catalog": PACKAGE_VERSION}
    for name in ("stim", "sinter", "numpy", "scipy", "pygltflib", "igraph", "quits", "networkx", "ldpc"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            pass
    return versions


def _parameters(recipe: dict, supplied: dict) -> dict:
    schema = recipe["parameter_schema"]
    result = deepcopy(supplied)
    for name, definition in schema.get("properties", {}).items():
        if name not in result and "default" in definition:
            result[name] = deepcopy(definition["default"])
        if name not in result:
            continue
        value = result[name]
        expected = definition.get("type")
        # JSON Schema permits mathematically integral floats as integer values;
        # the public Python protocol deliberately uses real ints for counts.
        if expected == "integer" and type(value) is not int:
            raise ParameterError(f"{name} must be an integer (bool and float are not counts)")
        if expected == "number":
            if type(value) not in (float, int) or not math.isfinite(value):
                raise ParameterError(f"{name} must be a finite number")
            result[name] = 0.0 if value == 0 else float(value)
    errors = parameter_errors(schema, result)
    if errors:
        raise ParameterError(f"{recipe['id']}: " + "; ".join(e.message for e in errors[:5]))
    return result


class Catalog:
    """A validated, immutable catalog snapshot and a local artifact cache."""

    def __init__(self, document: dict, *, data_root: Path, cache_dir: Path,
                 offline: bool = False):
        validate_catalog(document)
        self._document = deepcopy(document)
        self._recipes = {r["id"]: r for r in self._document["recipes"]}
        self._sources = {s["id"]: s for s in self._document["sources"]}
        self.data_root = Path(data_root).resolve()
        self.cache_dir = Path(cache_dir).expanduser().resolve()
        self.offline = offline
        self.snapshot_id = self._document["snapshot_id"]
        self.snapshot_sha256 = digest_json(self._document)

    @classmethod
    def open(cls, snapshot: str | Path | None = None, *, cache_dir: str | Path | None = None,
             offline: bool = False) -> Catalog:
        """Open the bundled snapshot, its ID, or a local external JSON snapshot.

        External snapshots use the same schema. Relative bundled paths are
        resolved beneath the directory containing that snapshot.
        """
        data_root = Path(str(files("qec_benchmark_catalog").joinpath("data")))
        bundled = data_root / "catalog.json"
        document = read_json(bundled)
        if str(snapshot) == "tier-s-0.0.0":
            document = read_json(data_root / "catalog-0.0.0.json")
        elif snapshot is not None and str(snapshot) not in ("bundled", document["snapshot_id"]):
            path = Path(snapshot).expanduser()
            if not path.is_file():
                raise SchemaError(f"Unknown snapshot ID or file: {snapshot}")
            document = read_json(path)
            data_root = path.parent
        if cache_dir is None:
            base = os.environ.get("QEC_BENCHMARK_CATALOG_CACHE")
            cache_dir = Path(base) if base else Path.home() / ".cache" / "qec-benchmark-catalog"
        return cls(document, data_root=data_root, cache_dir=Path(cache_dir), offline=offline)

    def snapshot(self) -> dict:
        """Return a copy of the complete machine-readable snapshot."""
        return deepcopy(self._document)

    def describe(self, recipe_id: str) -> RecipeInfo:
        try:
            recipe = deepcopy(self._recipes[recipe_id])
        except KeyError as exc:
            raise UnknownRecipeError(f"Unknown recipe {recipe_id!r}; use catalog.search()") from exc
        recipe["source"] = deepcopy(self._sources[recipe["source_id"]])
        return RecipeInfo(recipe)

    def search(self, *, family: str | None = None, source: str | None = None,
               extraction: str | None = None, kind: str | None = None,
               include_reference: bool = False) -> list[RecipeInfo]:
        """Search declared metadata without generating circuits or accessing the network."""
        result = []
        for recipe in self._recipes.values():
            if recipe["kind"] == "reference" and not include_reference and kind != "reference":
                continue
            if family is not None and recipe["family"] != family:
                continue
            if source is not None and recipe["source_id"] != source:
                continue
            if extraction is not None and recipe["extraction"] != extraction:
                continue
            if kind is not None and recipe["kind"] != kind:
                continue
            result.append(self.describe(recipe["id"]))
        return sorted(result, key=lambda item: item.id)

    def available(self, recipe_id: str) -> list[dict]:
        """Return exact, jointly available parameter combinations for fixed artifacts.

        Generator recipes return an empty list; their domain is parameter_schema.
        """
        recipe = self.describe(recipe_id)
        return [deepcopy(a["parameters"]) for a in recipe.to_dict().get("artifacts", [])]

    def resolve(self, recipe_id: str, **parameters: Any) -> ResolvedRequest:
        """Resolve all defaults and pins without downloading or generating a circuit."""
        recipe = self.describe(recipe_id).to_dict()
        source = recipe.pop("source")
        if recipe["kind"] == "reference":
            raise ReferenceOnlyError(f"{recipe_id}: {recipe.get('unavailable_reason', 'reference only')}")
        params = _parameters(recipe, parameters)
        artifact = None
        if recipe["kind"] == "artifact":
            matches = [a for a in recipe["artifacts"] if a["parameters"] == params]
            if len(matches) != 1:
                raise ParameterError(f"No unique published artifact for {recipe_id} with {params}; "
                                     "use catalog.available(recipe_id) for exact combinations")
            artifact = deepcopy(matches[0])
            provider_version = "builtin-artifact-loader/0.0.1"
        else:
            _, provider_version = get_provider(recipe["provider"])
        payload = {
            "schema_version": SCHEMA_VERSION, "snapshot_id": self.snapshot_id,
            "snapshot_sha256": self.snapshot_sha256,
            "recipe": recipe, "source": source, "parameters": params,
            "artifact": artifact, "provider_version": provider_version,
            "environment": _environment(),
        }
        payload["request_id"] = digest_json(payload)
        return ResolvedRequest(payload)

    def load(self, recipe_id: str, **parameters: Any) -> CircuitBundle | DemBundle:
        """Resolve, generate/download, validate and cache a source-qualified circuit."""
        return self.materialize(self.resolve(recipe_id, **parameters))

    def materialize(self, request: ResolvedRequest) -> CircuitBundle | DemBundle:
        """Materialize a request resolved against this exact snapshot/environment."""
        import stim
        value = request.to_dict()
        if value.get("snapshot_sha256") != self.snapshot_sha256:
            raise IntegrityError("Resolved request belongs to a different catalog snapshot")
        expected = self.resolve(value["recipe"]["id"], **value["parameters"]).to_dict()
        if expected != value:
            raise IntegrityError("Resolved request was changed or its provider environment differs")
        recipe, source, params = value["recipe"], value["source"], value["parameters"]
        inputs = self._provider_inputs(recipe) if recipe["kind"] == "generator" else {}
        if recipe.get("provider") == "quits_preset":
            from .providers.quits_preset import _verify_quits
            _verify_quits(recipe["provider_config"]["upstream_commit"])
        cached_lock = self.cache_dir / "instances" / value["request_id"] / "lock.json"
        if cached_lock.is_file():
            cached = self.load_lock(cached_lock)
            if cached.metadata.identity["request_id"] != value["request_id"]:
                raise IntegrityError("Cached instance has the wrong request identity")
            return cached
        recipe, source, params = value["recipe"], value["source"], value["parameters"]
        source_bytes = None
        artifact = value["artifact"]
        is_dem = bool(artifact and artifact.get("format") == "dem")
        if artifact is not None:
            source_bytes, _ = obtain_artifact(artifact, data_root=self.data_root,
                cache_dir=self.cache_dir, offline=self.offline)
            try:
                circuit = (stim.DetectorErrorModel if is_dem else stim.Circuit)(source_bytes.decode("utf-8"))
            except (UnicodeError, ValueError) as exc:
                raise IntegrityError(f"Pinned artifact is not a valid UTF-8 Stim circuit: {exc}") from exc
            details = deepcopy(artifact.get("metadata", {}))
        else:
            builder, _ = get_provider(recipe["provider"])
            try:
                if recipe["provider"] in ("quits_preset", "yarn_preset"):
                    output = builder(deepcopy(params), deepcopy(recipe), inputs=inputs)
                else:
                    output = builder(deepcopy(params), deepcopy(recipe))
            except (ValueError, TypeError, AssertionError, ImportError) as exc:
                raise ProviderError(f"Provider {recipe['provider']} failed for {params}: {exc}") from exc
            if not isinstance(output.circuit, stim.Circuit):
                raise ProviderError("A provider must return ProviderOutput with a stim.Circuit")
            circuit, details = output.circuit, deepcopy(output.details)
        structure = {
            "num_qubits": None if is_dem else circuit.num_qubits,
            "num_detectors": circuit.num_detectors,
            "num_observables": circuit.num_observables,
            "num_measurements": None if is_dem else circuit.num_measurements,
            "num_ticks": None if is_dem else circuit.num_ticks,
            "data_qubit_ids": None, "x_ancilla_ids": None, "z_ancilla_ids": None,
            "detector_bases": None, "observable_labels": None,
            "detector_semantics": "not available from this source adapter",
        }
        declared_structure = details.pop("structure", {})
        for key in ("num_qubits", "num_detectors", "num_observables", "num_measurements", "num_ticks"):
            if key in declared_structure and declared_structure[key] != structure[key]:
                raise IntegrityError(f"Declared {key} differs from actual circuit")
        structure.update(declared_structure)
        if is_dem:
            if circuit.num_detectors <= 0 or circuit.num_observables <= 0:
                raise IntegrityError("A memory DEM requires detectors and observables")
            checks = [{"name": "dem_parse", "status": "passed", "stim_version": stim.__version__}]
        else:
            checks = circuit_checks(circuit, structure,
                                    strict_dem=recipe.get("validation_profile") == "strict_raw_dem")
        circuit_bytes = str(circuit).encode("utf-8")
        circuit_hash = digest_bytes(circuit_bytes)
        code = {**recipe.get("code", {}), **details.pop("code", {})}
        if code.get("n") is not None and structure["data_qubit_ids"] is not None:
            if code["n"] != len(structure["data_qubit_ids"]):
                raise IntegrityError("Code n differs from the number of declared data qubits")
        experiment = {**recipe["experiment"], **details.pop("experiment", {})}
        for key in ("rounds", "memory_basis"):
            if key in params:
                experiment[key] = params[key]
        provider_noise = details.pop("noise", {})
        noise = {**recipe["noise"], **provider_noise}
        noise["parameters"] = {**recipe["noise"].get("parameters", {}),
                               **provider_noise.get("parameters", {})}
        if "p" in params:
            if noise["parameters"].get("p", params["p"]) != params["p"]:
                raise IntegrityError("Provider returned inconsistent noise strength")
            noise["parameters"]["p"] = params["p"]
        provenance = {
            "source": source,
            "provider_id": recipe.get("provider", "artifact"),
            "provider_version": value["provider_version"],
            "environment": value["environment"],
            "source_sha256": digest_bytes(source_bytes) if source_bytes is not None else None,
            "source_blob_sha1": artifact.get("source_blob_sha1") if artifact else None,
            "source_locator": deepcopy(artifact["locator"]) if artifact else None,
            "artifact_id": artifact["id"] if artifact else None,
            "circuit_sha256": None if is_dem else circuit_hash,
            "dem_sha256": circuit_hash if is_dem else None,
            "serialization": {"method": "str(stim.DetectorErrorModel).encode('utf-8')" if is_dem else "str(stim.Circuit).encode('utf-8')",
                              "stim_version": stim.__version__},
            "resolved_generation": details.pop("resolved_generation", None),
            "dependency_versions": details.pop("dependency_versions", {}),
            "transformations": recipe.get("transformations", []),
        }
        if artifact:
            checks.insert(0, {"name": "source_sha256", "status": "passed",
                              "sha256": digest_bytes(source_bytes)})
        metadata = {
            "schema_version": SCHEMA_VERSION,
            "identity": {"recipe_id": recipe["id"], "recipe_revision": recipe["revision"],
                "snapshot_id": self.snapshot_id, "snapshot_sha256": self.snapshot_sha256,
                "request_id": value["request_id"], "family": recipe["family"],
                "source_id": recipe["source_id"], "kind": recipe["kind"]},
            "parameters": params, "code": code, "experiment": experiment,
            "extraction": recipe["extraction"], "noise": noise, "structure": structure,
            "provenance": provenance,
            "references": recipe.get("references", []),
            "validation": {"checks": checks,
                "paper_protocol": recipe.get("paper_protocol_status", "source_identified"),
                "numerical_reproduction": "not_performed_by_catalog"},
            "capabilities": {
                "detector_basis_labels": structure["detector_bases"] is not None
                    and all(b in ("X", "Y", "Z") for b in structure["detector_bases"]),
                "strict_raw_dem": any(c["name"] == "strict_raw_dem" for c in checks),
                "has_circuit": not is_dem, "has_dem": is_dem,
            },
            "extensions": details,
        }
        validate_document(metadata, "metadata")
        lock = {"schema_version": SCHEMA_VERSION, "package_version": PACKAGE_VERSION,
                "request": value, "circuit_sha256": None if is_dem else circuit_hash,
                "dem_sha256": circuit_hash if is_dem else None}
        bundle = (DemBundle if is_dem else CircuitBundle)(circuit, CircuitMetadata(metadata), lock, source_bytes)
        bundle.export(cached_lock.parent)
        if is_dem:
            warnings.warn("Published DEM only; physical circuit unavailable", DemOnlyWarning, stacklevel=2)
        return bundle

    def load_lock(self, lock_path: str | Path) -> CircuitBundle | DemBundle:
        """Load a portable exported bundle locally, verifying all recorded hashes.

        The current catalog need not contain the original recipe. The exported
        request embeds the resolved snapshot entry and its provenance.
        """
        import stim
        lock_path = Path(lock_path)
        lock = read_json(lock_path)
        if lock.get("schema_version") not in ("0.1.0", SCHEMA_VERSION):
            raise SchemaError("Unsupported lock schema version")
        try:
            request = deepcopy(lock["request"])
            request_id = request.pop("request_id")
            if digest_json(request) != request_id:
                raise IntegrityError("Lock request identity does not match its content")
            root = lock_path.parent
            is_dem = "dem_file" in lock
            hash_key = "dem_sha256" if is_dem else "circuit_sha256"
            circuit_path = checked_relative(root, lock["dem_file" if is_dem else "circuit_file"])
            metadata_path = checked_relative(root, lock["metadata_file"])
            circuit_data, metadata_data = circuit_path.read_bytes(), metadata_path.read_bytes()
            verify_digest(circuit_data, lock[hash_key], "locked payload")
            verify_digest(metadata_data, lock["metadata_sha256"], "locked metadata")
            metadata = json.loads(metadata_data)
            validate_document(metadata, "metadata")
            if metadata["identity"]["request_id"] != request_id:
                raise IntegrityError("Metadata and lock refer to different requests")
            expected_identity = {
                "recipe_id": request["recipe"]["id"],
                "recipe_revision": request["recipe"]["revision"],
                "snapshot_id": request["snapshot_id"],
                "snapshot_sha256": request["snapshot_sha256"],
                "family": request["recipe"]["family"],
                "source_id": request["recipe"]["source_id"],
                "kind": request["recipe"]["kind"],
            }
            if any(metadata["identity"].get(k) != v for k, v in expected_identity.items()):
                raise IntegrityError("Metadata identity differs from the locked request")
            if metadata["provenance"][hash_key] != lock[hash_key]:
                raise IntegrityError("Metadata and lock refer to different circuits")
            if metadata["parameters"] != request["parameters"]:
                raise IntegrityError("Metadata parameters differ from the locked request")
            if metadata["provenance"]["source"] != request["source"]:
                raise IntegrityError("Metadata source differs from the locked source")
            artifact = request.get("artifact")
            expected_provenance = {
                "artifact_id": artifact["id"] if artifact else None,
                "source_sha256": (artifact.get("sha256") or metadata["provenance"]["source_sha256"]) if artifact else None,
                "source_locator": artifact["locator"] if artifact else None,
                "provider_id": request["recipe"].get("provider", "artifact"),
                "provider_version": request["provider_version"],
                "environment": request["environment"],
            }
            if any(metadata["provenance"].get(k) != v for k, v in expected_provenance.items()):
                raise IntegrityError("Metadata provenance differs from the locked request")
            if metadata["schema_version"] == SCHEMA_VERSION:
                if metadata["provenance"]["source_blob_sha1"] != (artifact.get("source_blob_sha1") if artifact else None):
                    raise IntegrityError("Metadata source blob identity differs from the request")
                if metadata["capabilities"]["has_circuit"] != (not is_dem) or metadata["capabilities"]["has_dem"] != is_dem:
                    raise IntegrityError("Bundle type differs from metadata")
                if bool(artifact and artifact.get("format") == "dem") != is_dem:
                    raise IntegrityError("Bundle type differs from request")
            if metadata["extraction"] != request["recipe"]["extraction"]:
                raise IntegrityError("Metadata extraction differs from the locked recipe")
            circuit = (stim.DetectorErrorModel if is_dem else stim.Circuit)(circuit_data.decode("utf-8"))
            if not is_dem:
                circuit_checks(circuit, metadata["structure"])
            for key in (("num_detectors", "num_observables") if is_dem else
                        ("num_qubits", "num_detectors", "num_observables", "num_measurements", "num_ticks")):
                if metadata["structure"][key] != getattr(circuit, key):
                    raise IntegrityError(f"Locked metadata has incorrect {key}")
            source_bytes = None
            original = root / ("source.dem" if is_dem else "source.stim")
            if artifact and not original.is_file():
                raise IntegrityError("Published artifact source bytes missing from portable export")
            if original.is_file():
                source_bytes = original.read_bytes()
                verify_digest(source_bytes, metadata["provenance"]["source_sha256"], "locked source")
                if artifact:
                    verify_source_bytes(source_bytes, artifact)
        except (KeyError, UnicodeError) as exc:
            raise IntegrityError(f"Incomplete or invalid portable bundle: {exc}") from exc
        if is_dem:
            warnings.warn("Published DEM only; physical circuit unavailable", DemOnlyWarning, stacklevel=2)
            return DemBundle(circuit, CircuitMetadata(metadata), lock, source_bytes)
        return CircuitBundle(circuit, CircuitMetadata(metadata), lock, source_bytes)

    def validate(self, bundle: CircuitBundle | DemBundle, *, strict_dem: bool = False) -> list[dict]:
        """Perform explicit additional checks without changing circuit or metadata."""
        validate_document(bundle.metadata.to_dict(), "metadata")
        if isinstance(bundle, DemBundle):
            verify_digest(str(bundle.dem).encode("utf-8"), bundle.metadata.provenance["dem_sha256"], "DEM")
            if strict_dem:
                raise IntegrityError("Cannot validate circuit-to-DEM conversion for a published DEM alone")
            return [{"name": "dem_parse", "status": "passed"}]
        verify_digest(str(bundle.circuit).encode("utf-8"),
                      bundle.metadata.provenance["circuit_sha256"], "circuit")
        return circuit_checks(bundle.circuit, bundle.metadata.structure, strict_dem=strict_dem)

    def _provider_inputs(self, recipe: dict) -> dict[str, bytes]:
        return {key: obtain_artifact(artifact, data_root=self.data_root,
                    cache_dir=self.cache_dir, offline=self.offline)[0]
                for key, artifact in recipe.get("provider_config", {}).get("inputs", {}).items()}

    def paper_data(self, *, source: str | None = None) -> list[dict]:
        """List published companion datasets without downloading them."""
        return [deepcopy(a) for a in self._document.get("paper_data", [])
                if source is None or a["source_id"] == source]

    def fetch_paper_data(self, data_id: str, destination: str | Path | None = None) -> bytes | Path:
        matches = [a for a in self.paper_data() if a["id"] == data_id]
        if len(matches) != 1:
            raise ParameterError(f"Unknown paper-data ID: {data_id}")
        data, _ = obtain_artifact(matches[0], data_root=self.data_root, cache_dir=self.cache_dir,
                                  offline=self.offline)
        if destination is None:
            return data
        from ._util import atomic_write
        path = Path(destination)
        if path.exists() and path.read_bytes() != data:
            raise IntegrityError(f"Destination already contains different bytes: {path}")
        atomic_write(path, data)
        return path

    def prefetch(self, *, source: str | None = None, recipe_id: str | None = None,
                 include_paper_data: bool = True) -> list[dict]:
        """Download and verify pinned inputs for subsequent offline use (no generation)."""
        records = {}
        for recipe in self._recipes.values():
            if source is not None and recipe["source_id"] != source:
                continue
            if recipe_id is not None and recipe["id"] != recipe_id:
                continue
            for a in [*recipe.get("artifacts", []),
                      *recipe.get("provider_config", {}).get("inputs", {}).values()]:
                records[a["id"]] = a
        if include_paper_data and recipe_id is None:
            for a in self.paper_data(source=source):
                records[a["id"]] = a
        results = []
        for a in records.values():
            data, origin = obtain_artifact(a, data_root=self.data_root, cache_dir=self.cache_dir,
                                           offline=self.offline)
            results.append({"id": a["id"], "origin": origin, "sha256": digest_bytes(data),
                            "size_bytes": len(data)})
        return results
