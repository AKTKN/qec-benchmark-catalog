"""Regenerate the versioned JSON Schemas shipped in the Python package."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src/qec_benchmark_catalog/data/schemas"
STRING = {"type": "string", "minLength": 1}
OBJECT = {"type": "object"}
HASH = {"type": "string", "pattern": "^[0-9a-f]{64}$"}


def closed(properties: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": properties,
            "required": required if required is not None else list(properties),
            "additionalProperties": False}


reference = closed({"id": STRING, "url": STRING, "relation": STRING,
                    "title": {"type": "string"}, "evidence": {"type": "string"}},
                   ["id", "url", "relation"])
source = closed({
    "id": STRING, "name": STRING, "url": STRING, "revision": STRING,
    "revision_kind": {"enum": ["git_commit", "package_release", "dataset_release"]},
    "license": STRING, "license_file": {"type": ["string", "null"]},
    "naming_rules": {"type": "string"}, "provenance_notes": {"type": "string"},
    "references": {"type": "array", "items": reference},
    "entrypoints": {"type": "array", "items": STRING}, "extensions": OBJECT,
}, ["id", "name", "url", "revision", "revision_kind", "license", "provenance_notes"])
source["allOf"] = [{"if": {"properties": {"revision_kind": {"const": "git_commit"}}},
                     "then": {"properties": {"revision": {
                         "type": "string", "pattern": "^[0-9a-f]{40}$"}}}}]
locator = closed({
    "url": STRING, "upstream_path": {"type": "string"},
    "archive": closed({"member": STRING, "header_offset": {"type": "integer", "minimum": 0},
                       "compressed_size": {"type": "integer", "minimum": 0},
                       "crc32": {"type": "integer", "minimum": 0},
                       "archive_checksum": OBJECT},
                      ["member", "header_offset", "compressed_size"]),
}, ["url"])
artifact = closed({
    "id": STRING, "parameters": OBJECT, "sha256": HASH,
    "size_bytes": {"type": "integer", "minimum": 1}, "locator": locator,
    "bundled_path": STRING, "metadata": OBJECT, "license": STRING,
    "redistribution": STRING, "source_blob_sha1": {"type": "string", "pattern": "^[0-9a-f]{40}$"},
    "validation": OBJECT, "format": {"enum": ["stim", "dem", "matrix", "schedule", "csv", "npz"]},
}, ["id", "parameters", "size_bytes", "locator", "metadata", "license"])
artifact["anyOf"] = [{"required": ["sha256"]}, {"required": ["source_blob_sha1"]}]
experiment = {"type": "object", "properties": {
    "kind": {"const": "memory"}, "round_unit": STRING, "boundary_protocol": STRING},
    "required": ["kind", "round_unit", "boundary_protocol"]}
noise = {"type": "object", "properties": {"id": STRING, "level": {"const": "circuit"},
                                           "definition": STRING},
         "required": ["id", "level", "definition"]}
recipe = closed({
    "id": {"type": "string", "pattern": "^[a-z0-9][a-z0-9_/-]+$"},
    "revision": STRING, "title": STRING, "description": STRING,
    "family": {"enum": ["surface", "color", "bb", "hypergraph_product", "lifted_product", "generalized_bicycle", "mitten"]},
    "extraction": STRING, "source_id": STRING,
    "kind": {"enum": ["generator", "artifact", "reference"]},
    "parameter_schema": OBJECT, "provider": STRING, "provider_config": OBJECT,
    "code": OBJECT, "experiment": experiment, "noise": noise,
    "references": {"type": "array", "items": reference},
    "artifacts": {"type": "array", "items": artifact},
    "validation_profile": {"enum": ["parse_and_structure", "strict_raw_dem"]},
    "paper_protocol_status": STRING, "transformations": {"type": "array"},
    "unavailable_reason": STRING, "extensions": OBJECT,
}, ["id", "revision", "title", "description", "family", "extraction", "source_id", "kind",
    "parameter_schema", "experiment", "noise", "references", "validation_profile"])
recipe["allOf"] = [
    {"if": {"properties": {"kind": {"const": "generator"}}}, "then": {"required": ["provider"]}},
    {"if": {"properties": {"kind": {"const": "artifact"}}},
     "then": {"required": ["artifacts"], "properties": {"artifacts": {"minItems": 1}}}},
    {"if": {"properties": {"kind": {"const": "reference"}}},
     "then": {"required": ["unavailable_reason"]}},
]
catalog = closed({
    "schema_version": {"const": "0.2.0"}, "catalog_id": {"const": "qec-benchmark-catalog"},
    "snapshot_id": STRING, "release_version": STRING, "created": STRING,
    "description": STRING, "sources": {"type": "array", "items": source},
    "recipes": {"type": "array", "items": recipe}, "notes": {"type": "array", "items": STRING},
    "paper_data": {"type": "array", "items": {**artifact, "properties": {**artifact["properties"], "source_id": STRING}, "required": [*artifact["required"], "source_id"]}},
})

identity = closed({
    "recipe_id": STRING, "recipe_revision": STRING, "snapshot_id": STRING,
    "snapshot_sha256": HASH, "request_id": HASH, "family": {"enum": ["surface", "color", "bb", "hypergraph_product", "lifted_product", "generalized_bicycle", "mitten"]},
    "source_id": STRING, "kind": {"enum": ["generator", "artifact"]},
})
qubit_ids = {"type": ["array", "null"], "items": {"type": "integer", "minimum": 0}, "uniqueItems": True}
structure = {"type": "object", "properties": {
    **{key: {"type": "integer", "minimum": 0} for key in
       ("num_detectors", "num_observables")},
    **{key: {"type": ["integer", "null"], "minimum": 0} for key in ("num_qubits", "num_measurements", "num_ticks")},
    "data_qubit_ids": qubit_ids, "x_ancilla_ids": qubit_ids, "z_ancilla_ids": qubit_ids,
    "detector_bases": {"type": ["array", "null"], "items": {"enum": ["X", "Y", "Z", None]}},
    "observable_labels": {"type": ["array", "null"], "items": STRING},
    "detector_semantics": {"type": "string"},
}, "required": ["num_qubits", "num_detectors", "num_observables", "num_measurements", "num_ticks",
                 "detector_bases", "observable_labels"]}
provenance = closed({
    "source": source, "provider_id": STRING, "provider_version": STRING,
    "environment": {"type": "object", "additionalProperties": {"type": "string"}},
    "source_sha256": {"anyOf": [HASH, {"type": "null"}]},
    "source_locator": {"anyOf": [locator, {"type": "null"}]},
    "artifact_id": {"type": ["string", "null"]}, "circuit_sha256": {"anyOf": [HASH, {"type": "null"}]},
    "dem_sha256": {"anyOf": [HASH, {"type": "null"}]},
    "source_blob_sha1": {"type": ["string", "null"], "pattern": "^[0-9a-f]{40}$"},
    "serialization": closed({"method": STRING, "stim_version": STRING}),
    "resolved_generation": {"type": ["object", "null"]}, "dependency_versions": OBJECT,
    "transformations": {"type": "array"},
})
metadata = closed({
    "schema_version": {"const": "0.2.0"}, "identity": identity, "parameters": OBJECT,
    "code": {"type": "object", "properties": {
        **{key: {"type": ["integer", "null"], "minimum": 1} for key in ("n", "k", "d")}}},
    "experiment": experiment, "extraction": STRING, "noise": noise, "structure": structure,
    "provenance": provenance, "references": {"type": "array", "items": reference},
    "validation": closed({"checks": {"type": "array", "items": OBJECT},
                           "paper_protocol": STRING, "numerical_reproduction": STRING}),
    "capabilities": closed({"detector_basis_labels": {"type": "boolean"},
                             "strict_raw_dem": {"type": "boolean"}, "has_circuit": {"type": "boolean"}, "has_dem": {"type": "boolean"}}),
    "extensions": OBJECT,
})


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in (("catalog", catalog), ("metadata", metadata)):
        schema = {"$schema": "https://json-schema.org/draft/2020-12/schema",
                  "title": f"QEC benchmark catalog {name} 0.2.0", **body}
        (OUT / f"{name}.schema.json").write_text(json.dumps(schema, indent=2) + "\n")


if __name__ == "__main__":
    main()
