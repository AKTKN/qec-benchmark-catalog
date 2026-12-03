# Machine-readable schema

Version 0.0.0 ships **schema version `0.1.0`** and catalog snapshot **`tier-s-0.0.0`**. The schema version describes the data contract; it is independent of the Python package version.

Runtime snapshots are JSON. The package validates them with JSON Schema Draft 2020-12 and additional identity/reference checks. A maintainer may use YAML or a script as an authoring format, but must emit the validated JSON snapshot consumed by `Catalog.open()`.

The normative files are [`catalog.schema.json`](../src/qec_benchmark_catalog/data/schemas/catalog.schema.json), [`metadata.schema.json`](../src/qec_benchmark_catalog/data/schemas/metadata.schema.json), and the [bundled snapshot](../src/qec_benchmark_catalog/data/catalog.json).

## Snapshot envelope

| Field | Meaning |
| --- | --- |
| `schema_version` | Reader contract, currently `0.1.0` |
| `catalog_id` | Namespace, `qec-benchmark-catalog` |
| `snapshot_id` | Human-readable immutable snapshot label |
| `release_version` | Package release with which the snapshot is supplied |
| `created` | Snapshot creation date |
| `description` | Scope of this snapshot |
| `sources` | Upstream implementation and dataset records |
| `recipes` | Generator, fixed-artifact, and reference-only records |
| `notes` | Snapshot-level qualifications and conventions |

Unknown fields are rejected at the snapshot, source, recipe, and artifact envelopes. Supported extension objects preserve source-specific information without adding unversioned top-level fields.

## Source record

A source identifies the upstream provider through `id`, `name`, `url`, `revision`, `revision_kind`, `license`, and `provenance_notes`. A Git source requires a full 40-character commit ID. Package and dataset releases use explicit release identifiers. `entrypoints` identify relevant symbols or paths; `naming_rules` preserve source filename conventions for maintenance. `license_file` and `references` retain attribution.

A reference contains an `id`, `url`, and `relation`, with optional `title` and `evidence`. The relationship states whether the work defines a code, describes an extraction protocol, supplies an implementation, or supports another claim. A URL alone does not encode that relationship.

## Recipe record

Every recipe declares its `id`, `revision`, `title`, `description`, `family`, `extraction`, `source_id`, `kind`, `parameter_schema`, `experiment`, `noise`, `references`, and `validation_profile`.

| Recipe kind | Additional contract |
| --- | --- |
| `generator` | `provider` names an explicitly registered implementation; `provider_config` supplies fixed adapter settings |
| `artifact` | `artifacts` enumerates exact selections, source locators, byte counts, and SHA-256 digests |
| `reference` | `unavailable_reason` explains why no executable loader is supplied |

`experiment` includes `kind="memory"`, `round_unit`, and `boundary_protocol`. `noise` includes its source-specific `id`, `level="circuit"`, and `definition`. These objects can retain additional protocol information. `code` carries construction information and available code parameters. `transformations` records explicit compilation or conversion steps.

The v0 schema recognizes `surface`, `color`, and `bb` families. A new source or extraction variant within these families can use the existing schema. Adding another family requires extending the schema and publishing the change with its versioned reader contract.

## Parameter schemas

Each recipe owns its parameter schema. Counts, bases, and error probabilities have types and bounds. Required values can have declared defaults; the resolver records the completed selection before computing its identity. Extra parameter names are rejected by the bundled recipes.

Parameter schemas are self-contained. `$ref`, `$dynamicRef`, and `$recursiveRef`
must use local fragment references such as `#/$defs/distance`; external schema
retrieval is disabled. Integer parameters require Python integers, excluding
booleans and integral floats. Numeric parameters must be finite.

For example, a generated surface recipe can accept `distance`, `rounds`, `memory_basis`, and `p`. A BB recipe instead uses a named `code_instance`, avoiding ambiguous construction selection from `n` alone. The Google released-artifact recipe accepts `dataset` and `patch` and does not invent a scalar error probability for channels already embedded in the file.

For fixed datasets, each artifact's `parameters` is one complete allowed object. The bundled recipes encode these combinations with `oneOf` and `const` in addition to field types and enums. `available()` exposes those exact objects. The resolver also checks that exactly one artifact matches.

## Materialized metadata

| Field | Meaning |
| --- | --- |
| `identity` | Recipe/revision, source, family, snapshot hash, request ID, and delivery kind |
| `parameters` | Fully resolved public parameter selection |
| `code` | Available code parameters and construction-specific evidence |
| `experiment` | Memory basis, round count and unit, initialization and terminal boundaries |
| `extraction` | Named extraction variant |
| `noise` | Exact source definition and resolved noise parameters |
| `structure` | Actual Stim counts, established qubit-role mappings, detector bases, observable labels |
| `provenance` | Source record, provider version, environment, locators, hashes, generation arguments, transformations |
| `references` | Relevant scientific, software, and data references |
| `validation` | Executed checks and paper/protocol evidence status |
| `capabilities` | Established operations, such as complete detector-basis labels or strict raw DEM construction |
| `extensions` | Additional source/provider information |

Unknown scientific quantities use explicit null values or documented absence. In particular, an unavailable detector-basis map is not an empty mapping and does not grant a basis-projection capability. A provider's declared counts are checked against the returned circuit.

`provenance.source_sha256` identifies the original artifact bytes when applicable. `provenance.circuit_sha256` identifies `str(stim.Circuit).encode("utf-8")` under the recorded Stim version. These hashes need not be equal. `identity.request_id` additionally depends on the resolved recipe, snapshot, provider, and environment.

## Portable lock

`CircuitBundle.export()` writes a lock containing the complete resolved request and the delivered circuit/metadata file identities. Loading it checks the supported schema, request digest, file digests, identity consistency, and circuit structure. A lock is a local, self-contained prepared-input record; `load_lock()` does not execute its embedded recipe.

Use the API to create locks. Hand-editing a lock or its associated metadata invalidates its recorded identities. Consumer transformations should be recorded as newly derived inputs with their own provenance.

## Schema 0.2.0

Adds HGP, LP, GB and Mitten families, artifact formats, optional Git blob identities, companion data, DEM-only structure and capability flags. `has_dem` indicates a directly returned published DEM, while `strict_raw_dem` indicates a successfully checked circuit-to-DEM conversion. Physical circuit fields are null for DEM-only records. Old 0.1.0 schemas are retained for portable replay.
