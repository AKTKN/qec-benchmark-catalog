# Project context for AI coding agents

Read this file after the repository-root `AGENTS.md`. It summarizes the project decisions that should survive a new session. The code, bundled catalog, schemas, and executed validation evidence establish the current implementation state.

## Purpose

Provide benchmark quantum-memory circuits through a dataset-style interface. Users choose a source-specific recipe and parameters and receive a `stim.Circuit` with structured metadata and provenance. They should not need to know the upstream generator signature or filename convention.

The catalog is an independent package intended for use by `qec-decoder-sim` and other consumers. Runtime sampling, decoder execution, worker scheduling, per-shot output, and result aggregation belong to the simulator.

## Initial scientific scope

- Fixed-layout CSS rotated surface memory, with the Stim Z/N baseline and explicitly identified source variants.
- Triangular 6.6.6 color memory with superdense and middle-out extraction.
- BB instances with 72, 144, and 288 **data** qubits.
- Circuit-level noise and quantum-memory experiments.
- Multiple source variants per family; adoption-frequency rankings are not part of the loader API.

The original design and source audit preceded the package. Source evidence is carried into the current inventory; historical design text is not proof of an implemented feature.

## Public workflow

```python
import qec_benchmark_catalog as qbc

catalog = qbc.Catalog.open()
info = catalog.describe("surface/rotated/stim-uniform")
bundle = catalog.load(
    info.id, distance=7, rounds=7, memory_basis="Z", p=0.001
)
bundle.export("prepared/example")
```

`search()` discovers recipes; `available()` enumerates exact fixed selections; `resolve()` and `materialize()` expose the two stages of `load()`; `load_lock()` reopens an exported artifact after verification.

## Scientific invariants

1. A source variant is part of the selected experiment. Never substitute another source because a download or generation fails.
2. The physical gate schedule, noise insertion, initialization, final readout, detectors, and observables must match the declared recipe.
3. Parameter names have defined units. Preserve complete cycles versus upstream steps and record the mapping.
4. Code `n`, ancilla counts, Stim qubit allocation, code `k`, and tracked observable count are distinct fields.
5. A BB label does not uniquely identify a construction. Keep the source construction and indexing convention.
6. A code distance and a circuit-level distance require separate evidence.
7. Preserve source-byte hashes and delivered-circuit hashes separately.
8. A paper citation does not by itself establish generator reuse or paper reproduction.
9. Detector mappings refer to the returned circuit's IDs. Never infer a universal basis encoding from source coordinates.
10. Decoder views and DEM transformations are recorded by the consumer; they do not silently alter the selected physical experiment.

## Implementation boundaries

Use declarative snapshots and explicitly registered providers. Do not execute code supplied as expressions inside catalog metadata. Keep source retrieval, source-specific parsing, and generator invocation outside the simulator's shot loop.

Retain licensing and attribution for every redistributed source subset and artifact. Reference-only entries remain visibly reference-only and are omitted from the default executable search.

## Working procedure

Inspect the relevant catalog entries and provider implementation before editing. Run focused tests for changed behavior, then the standard offline suite for a release. Network tests should target the sources actually changed. Check a built wheel or source distribution to catch missing package data.

When editing source adapters, compare the generated or fetched circuit against pinned evidence. Report the exact source revision and conditions tested. Do not turn a local smoke check into a claim of numerical reproduction.

Keep README examples executable and keep the source inventory synchronized with the package. Use the root contribution guide for development commands and the validation guide for evidence requirements.

## Future runtime integration

The intended `qec-decoder-sim` seam is circuit preparation: obtain the bundle once, preserve its metadata in the run manifest, and let the runtime build decoder-specific views and DEMs. No modification to that external repository is required for this catalog's initial release.

See [the integration contract](qec_decoder_sim.md). Inspect the actual runtime checkout before implementing an adapter; historical snapshots and accepted plans do not establish its latest state.

## 0.0.1 recovery contract

The new presets in `catalog/inputs/extended.json` bind source revisions and protocol options. The merged catalog is generated with `tools/build_catalog.py`. QUITS uses a separately installed pinned native generator, and Yarn uses verified matrix and gate-schedule inputs. Large new source files are remote/cache-backed in the recovered distribution. Never represent indexed bytes as locally validated circuit outputs. Read `reconstruction.md` for actual evidence.
