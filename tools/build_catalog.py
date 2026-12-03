"""Compile reviewed catalog/inputs records into the bundled JSON snapshot.

No network or generator execution occurs here. All artifacts and upstream
revisions are ingested/reviewed separately; this step normalizes the common
schema and rejects duplicate identities before writing the distributable file.
"""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "catalog/inputs"
DATA = ROOT / "src/qec_benchmark_catalog/data"


def reference(record: dict) -> dict:
    result = {"id": record["id"], "url": record.get("url", ""),
              "relation": record.get("relation", record.get("role", "source_reference"))}
    for key in ("title", "evidence"):
        if key in record:
            result[key] = record[key]
    return result


def source(record: dict) -> dict:
    result = {
        "id": record["id"], "name": record.get("name", record.get("repository") or record["id"]),
        "url": record.get("url", record.get("repository_url", "")),
        "revision": record["revision"],
        "revision_kind": record.get("revision_kind", "dataset_release" if record["id"] == "google"
                                     else "git_commit"),
        "license": record["license"], "license_file": record.get("license_file"),
        "naming_rules": record.get("naming_rules", "Parameterized generator; no upstream file lookup"),
        "provenance_notes": record.get("provenance_notes", "Pinned inspected upstream implementation; not a historical paper-version assertion."),
        "references": [reference(r) for r in record.get("references", record.get("papers", []))],
        "entrypoints": record.get("entrypoints", []),
        "extensions": record.get("extensions", {}),
    }
    for key in ("license_url", "creator", "title", "doi", "publication_date", "archive_metadata"):
        if key in record:
            result["extensions"][key] = record[key]
    return result


def fixed_schema(artifacts: list[dict]) -> dict:
    combinations = [a["parameters"] for a in artifacts]
    keys = sorted(set().union(*(p.keys() for p in combinations)))
    properties = {}
    for key in keys:
        values = sorted(set(p[key] for p in combinations if key in p), key=str)
        typ = "number" if key == "p" else "integer" if type(values[0]) is int else "string"
        properties[key] = {"type": typ, "enum": values}
    # oneOf/const encodes the actual jointly available records, not their product.
    return {"type": "object", "properties": properties, "required": keys,
            "additionalProperties": False, "oneOf": [{"const": p} for p in combinations]}


def fixed_recipe(record: dict) -> dict:
    artifacts = deepcopy(record["artifacts"])
    for a in artifacts:
        if a.get("source_blob_sha1") is None:
            a.pop("source_blob_sha1", None)
        loc = a["locator"]
        locator = {"url": loc["url"], "upstream_path": a.get("upstream_path", loc.get("member", ""))}
        if loc.get("kind") == "zip_member":
            archive = {key: loc[key] for key in ("member", "header_offset", "compressed_size")}
            if "crc32" in loc:
                archive["crc32"] = loc["crc32"]
            if "archive_checksum" in loc:
                algorithm, digest = loc["archive_checksum"].split(":", 1)
                archive["archive_checksum"] = {"algorithm": algorithm, "value": digest}
            locator["archive"] = archive
        a["locator"] = locator
        a.pop("upstream_path", None)
        structure = a.get("metadata", {}).get("structure", {})
        if "stim_num_qubits" in structure:
            structure["num_qubits"] = structure.pop("stim_num_qubits")
        a["metadata"].setdefault("source_metadata_evidence", {
            "kind": "pinned_source_filename_and_documentation",
            "upstream_path": locator["upstream_path"],
        })
    first = artifacts[0]["metadata"]
    return {
        "id": record["id"], "revision": record["revision"], "title": record["title"],
        "description": record["description"], "family": record["family"],
        "extraction": record["extraction"], "source_id": record["source_id"], "kind": "artifact",
        "parameter_schema": fixed_schema(artifacts), "provider": "artifact",
        "code": {"family": record["family"]},
        "experiment": {"kind": "memory", "round_unit": first["experiment"]["round_unit"],
                       "boundary_protocol": "Preserve the published preparation and final readout instructions exactly"},
        "noise": {"id": first["noise"]["id"], "level": "circuit",
                  "definition": "The pinned original Stim instructions are authoritative; the catalog does not strip or reinsert noise."},
        "references": [reference(r) for r in record.get("papers", [])],
        "artifacts": artifacts, "validation_profile": "strict_raw_dem",
        "paper_protocol_status": "published_source_artifact; exact paper-used subset must be checked in cited evidence",
        "transformations": [],
    }


def baseline() -> tuple[dict, dict]:
    stim_source = {
        "id": "stim", "name": "Stim built-in circuit generator", "url": "https://github.com/quantumlib/Stim",
        "revision": "1.16.0", "revision_kind": "package_release", "license": "Apache-2.0",
        "license_file": None,
        "provenance_notes": "The baseline pins the released Stim 1.16.0 generator. The selected release is not claimed to be the version used by every citing paper.",
        "entrypoints": ["stim.Circuit.generated", "src/stim/gen/gen_surface_code.cc"],
        "references": [{"id": "arxiv:2103.02202", "url": "https://arxiv.org/abs/2103.02202",
                        "title": "Stim: a fast stabilizer circuit simulator", "relation": "provides_generator"}],
    }
    recipe = {
        "id": "surface/rotated/stim-uniform", "revision": "1",
        "title": "Stim fixed-layout rotated surface memory, four-channel uniform baseline",
        "description": "The Stim built-in rotated X/Z memory task with all four generator noise arguments set to p. No additional idle channel is inserted.",
        "family": "surface", "extraction": "zn", "source_id": "stim", "kind": "generator", "provider": "stim",
        "provider_config": {},
        "parameter_schema": {"type": "object", "properties": {
            "distance": {"type": "integer", "minimum": 3, "maximum": 31, "not": {"multipleOf": 2}},
            "rounds": {"type": "integer", "minimum": 1, "maximum": 10000},
            "memory_basis": {"type": "string", "enum": ["X", "Z"], "default": "Z"},
            "p": {"type": "number", "minimum": 0, "maximum": 0.1},
        }, "required": ["distance", "rounds", "memory_basis", "p"], "additionalProperties": False},
        "code": {"family": "surface", "construction_id": "stim-rotated-planar-css", "n_definition": "data qubits"},
        "experiment": {"kind": "memory", "round_unit": "full_xz_cycle",
                       "boundary_protocol": "Stim rotated_memory_x/z preparation and destructive final data measurement"},
        "noise": {"id": "stim/four-channel-equal/1", "level": "circuit", "definition":
            "after_clifford_depolarization = before_round_data_depolarization = before_measure_flip_probability = after_reset_flip_probability = p; no extra idle channel"},
        "references": stim_source["references"] + [{"id": "arxiv:2303.15933", "url": "https://arxiv.org/abs/2303.15933",
            "title": "Sparse Blossom: correcting a million errors per core second with minimum-weight matching",
            "relation": "representative_benchmark", "evidence": "PyMatching publishes separate benchmark artifacts; see the source-qualified PyMatching artifact recipe."}],
        "validation_profile": "strict_raw_dem", "paper_protocol_status": "explicit catalog baseline; not a claim of numerical paper reproduction",
        "transformations": [],
    }
    return source(stim_source), recipe


def main() -> None:
    s0, r0 = baseline()
    sources, recipes = [s0], [r0]
    fixed_path = INPUT / "artifacts.json"
    if fixed_path.exists():
        data = json.loads(fixed_path.read_text())
        sources.extend(source(s) for s in data["sources"])
        recipes.extend(fixed_recipe(r) for r in data["recipes"])
    generated_path = INPUT / "generators.json"
    if generated_path.exists():
        data = json.loads(generated_path.read_text())
        sources.extend(source(s) for s in data["sources"])
        recipes.extend(data["recipes"])
    references_path = INPUT / "references.json"
    if references_path.exists():
        data = json.loads(references_path.read_text())
        sources.extend(source(s) for s in data["sources"])
        recipes.extend(data["recipes"])
    extended = json.loads((INPUT / "extended.json").read_text())
    sources.extend(extended["sources"])
    recipes.extend(extended["recipes"])
    snapshot = {
        "schema_version": "0.2.0", "catalog_id": "qec-benchmark-catalog",
        "snapshot_id": "catalog-0.0.1", "release_version": "0.0.1", "created": "2026-12-03",
        "description": "Source-qualified circuit-level quantum-memory benchmarks and published detector error models.",
        "paper_data": sorted(extended["paper_data"], key=lambda x: x["id"]),
        "sources": sorted(sources, key=lambda x: x["id"]),
        "recipes": sorted(recipes, key=lambda x: x["id"]),
        "notes": ["Artifact selections are finite; generator recipes declare parameter domains.",
                  "Published-source identity and numerical reproduction are separate evidence categories.",
                  "Source licenses apply separately to original third-party code and data."],
    }
    # Validation imports only common code, never source-specific generators.
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from qec_benchmark_catalog.validation import validate_catalog
    validate_catalog(snapshot)
    (DATA / "catalog.json").write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    print(f"Built {len(sources)} sources, {len(recipes)} recipes, "
          f"{sum(len(r.get('artifacts', [])) for r in recipes)} fixed artifacts")


if __name__ == "__main__":
    main()
