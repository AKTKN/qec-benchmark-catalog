# Public Python API

The public entry point is `import qec_benchmark_catalog as qbc`. This page documents the version 0.0.0 interface.

## `Catalog.open`

```python
catalog = qbc.Catalog.open(
    snapshot=None,
    cache_dir=None,
    offline=False,
)
```

`snapshot=None`, `snapshot="bundled"`, and `snapshot="tier-s-0.0.0"` select this release's bundled snapshot. A local JSON path opens an external snapshot; relative bundled-artifact paths are resolved beneath that file's directory. `cache_dir` chooses the writable preparation cache. Its default is `QEC_BENCHMARK_CATALOG_CACHE` when that environment variable is set, or `~/.cache/qec-benchmark-catalog` otherwise.

`offline=True` prohibits network retrieval; local generation, bundled artifacts, cached artifacts, and exported locks remain usable when their required inputs are available.

External snapshots use the same schema and validation rules as bundled snapshots. Their provider IDs must resolve to implementations supported by the installed package.

`catalog.snapshot()` returns an independent JSON-compatible copy of the complete snapshot. `catalog.snapshot_id` and `catalog.snapshot_sha256` expose its label and content identity.

## `Catalog.search`

```python
recipes = catalog.search(
    family=None,
    source=None,
    extraction=None,
    kind=None,
    include_reference=False,
)
```

Returns matching `RecipeInfo` objects. Search operates on catalog records and does not generate or fetch circuits. The default result excludes reference-only entries. A source filter selects a recorded source identity; a family filter can return several distinct implementations or artifact collections.

## `Catalog.describe`

```python
info = catalog.describe(recipe_id)
```

Returns `RecipeInfo`. The object provides `.id`, `.source`, `.parameter_schema`, and `.to_dict()`. The dictionary is the complete inspectable recipe record, including its source and scientific description.

## `Catalog.available`

```python
selections = catalog.available(recipe_id)
```

For an artifact recipe, returns the finite available joint selections as dictionaries. Each dictionary can be expanded directly into `load(recipe_id, **selection)`. Generator and reference-only recipes return an empty list. Inspect a generator's parameter schema for its domain instead of enumerating a potentially large or continuous parameter space.

## `Catalog.resolve` and `Catalog.materialize`

```python
request = catalog.resolve(recipe_id, **parameters)
bundle = catalog.materialize(request)
```

`resolve()` validates the parameter names, types, domains, and supported combinations and returns a `ResolvedRequest`, without generating or downloading a circuit. Resolving a generator may import its installed provider to identify its implementation. `materialize()` uses that resolved request to obtain a `CircuitBundle` and verifies that the snapshot, provider, and environment still match.

Defaulted values are resolved before the request identity is recorded. Count parameters require Python integers; booleans and integral floats are rejected. Numeric noise values must be finite. Unsupported parameters, missing required values, ambiguous selections, and unavailable fixed instances are errors.

## `Catalog.load`

```python
bundle = catalog.load(recipe_id, **parameters)
```

Convenience operation equivalent to resolving then materializing. Generator and artifact recipes return the same public type. Repeated requests can reuse verified cached preparation results.

## `CircuitBundle`

```python
circuit = bundle.circuit
metadata = bundle.metadata
record = metadata.to_dict()
lock_path = bundle.export(output_directory)
```

`.circuit` is a `stim.Circuit`. `.metadata` is a `CircuitMetadata` record with `.identity`, `.parameters`, `.provenance`, and other structured fields. `.to_dict()` returns JSON-compatible data suitable for a run manifest.

`export()` writes a self-contained directory containing:

| File | Contents |
| --- | --- |
| `circuit.stim` | The circuit used by the consumer |
| `metadata.json` | Resolved scientific metadata and provenance |
| `lock.json` | The exported bundle's verification and identity record |
| `source.stim` | Original source bytes, when materializing a fixed artifact |

`export()` returns the `Path` to `lock.json`. It reuses byte-identical files and rejects an export that would overwrite different content. Metadata access returns independent copies.

Stim circuits are mutable. `export()` verifies the delivered-circuit digest and rejects an in-memory circuit changed after materialization. Preserve the original bundle and record consumer transformations separately before assigning a new circuit identity.

## `Catalog.load_lock`

```python
bundle = catalog.load_lock("prepared/example/lock.json")
```

Verifies and loads the exported circuit and metadata. It reads the prepared artifact without executing its original generator. The original generation environment remains recorded in provenance; a different current generator environment does not by itself prevent an exported circuit from being read.

The exported lock embeds the resolved source and recipe, so the current catalog does not need to contain the original recipe. A supported lock/metadata schema is still required.

## `Catalog.validate`

```python
checks = catalog.validate(bundle, strict_dem=True)
```

Checks the metadata schema, circuit digest, and declared structural mappings. With `strict_dem=True`, it also requests the undecomposed DEM using `decompose_errors=False`, `approximate_disjoint_errors=False`, and `allow_gauge_detectors=False`. It returns a list of check records without changing the circuit or its saved metadata.

## Provider extension

```python
qbc.register_provider("my_provider", build, version="immutable-version")
```

`build(parameters: dict, recipe: dict)` returns `qbc.ProviderOutput(circuit, details)`. Registration is explicit Python code. A JSON snapshot refers to that registered name; it cannot supply executable expressions. Registered names cannot replace built-in providers or an existing registration. See [Adding sources](adding_sources.md) for the output contract.

## Error categories

All public catalog errors derive from `qec_benchmark_catalog.errors.CatalogError`.

| Error | Meaning |
| --- | --- |
| `SchemaError` | Unsupported or invalid snapshot/metadata schema |
| `UnknownRecipeError` | Recipe ID absent from the selected snapshot |
| `ParameterError` | Invalid types, domains, or fixed-artifact selections |
| `IntegrityError` | Mismatched bytes, identities, or structural invariants |
| `OfflineError` | Required external bytes unavailable locally |
| `SourceUnavailableError` | The pinned upstream artifact cannot be acquired |
| `ReferenceOnlyError` | The record has no executable loader in this release |
| `ProviderError` | An unavailable or failed generator implementation |

These errors preserve the requested source identity. They do not trigger a substitute recipe.

## Command-line access

The executable is `qec-catalog`. Its subcommands are `list`, `describe`, `available`, `fetch`, and `validate`. JSON parameter objects can be supplied inline with `--params` or from a file with `--params-file`.

```bash
qec-catalog --help
qec-catalog fetch --help
qec-catalog validate --help
qec-catalog --offline validate
qec-catalog --offline validate prepared/example/lock.json --strict-dem
```

`validate` without a lock checks the selected snapshot; with a lock, it checks the exported bundle. Global `--snapshot`, `--cache-dir`, and `--offline` options precede the command. `fetch` also accepts `--offline` after its recipe argument.

The Python API is the preferred integration point for a simulator. The CLI is useful for preparing inspectable inputs and automating data acquisition in scripts.

## 0.0.1 additions

`Catalog.load` and `Catalog.load_lock` return `CircuitBundle | DemBundle`. `DemBundle.dem` is a `stim.DetectorErrorModel`; a `DemOnlyWarning` is emitted on each load, including cache and portable replay. `Catalog.paper_data(source=None)` lists companion records; `fetch_paper_data(id, destination=None)` returns verified bytes or writes an explicitly selected file. `Catalog.prefetch(source=None, recipe_id=None, include_paper_data=True)` verifies source bytes without generating circuits. See `presets.md` and `reconstruction.md`.
