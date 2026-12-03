# Adding a source, recipe, or artifact

The package is extended through catalog records and registered providers. Follow the same identity, metadata, and validation contract for a new source as for bundled sources.

## Choose the addition type

| Addition | Expected work |
| --- | --- |
| Another published `.stim` file in an existing source | Add its exact selection, locator, digest, metadata, and evidence |
| A new fixed collection with a supported delivery format | Add a source record, recipe, and artifact inventory |
| Another protocol supported by an existing generator provider | Add a recipe and explicit parameter mapping, then test it |
| A new generation format | Add a provider implementation plus its source/recipe records and tests |
| A source without an executable Stim path | Add an explicitly reference-only record with the reason |

## 1. Establish the source identity

Start from the paper's data/software statement or the author's official implementation. Record the repository or dataset URL, an immutable revision or release, and the relevant paths or callable symbols. Retain upstream attribution and license information.

Distinguish an observed current implementation from the revision used by a paper. Keep unknown generator ancestry explicit for a released circuit collection.

## 2. Define the scientific variant

Identify the code construction, memory basis, extraction schedule, round unit, noise mapping, boundaries, and observable definitions. Decide whether a change belongs in a parameter domain or defines a separate recipe.

Use a distinct recipe identity when a source changes the interpretation of a scientific setting. Examples include source-specific SI1000 implementation, a different superdense boundary schedule, or an alternative final-readout convention.

## 3. Describe allowed requests

For a generator, declare parameter names, types, required fields, defaults, and supported domains. Resolve all defaults before constructing a reproducible request identity.

For fixed artifacts, enumerate the available **joint** selections. An artifact record maps one selection to one exact file and digest. If a filename parser is used during ingestion, document its version and exceptions, then retain the resolved path in the published inventory.

## 4. Implement or reuse a provider

Inspect the existing provider interface and source-specific implementations in `src/qec_benchmark_catalog/`. Keep source-specific function signatures and file layouts inside the provider. Return the common circuit-and-metadata contract.

A provider callable has the signature `build(parameters: dict, recipe: dict) -> ProviderOutput`. Register an external provider with `qec_benchmark_catalog.register_provider(name, build, version=...)` before resolving a recipe that names it. The version must identify an immutable implementation. Built-in and already registered names cannot be replaced.

`ProviderOutput.circuit` is a `stim.Circuit`. The optional `details` dictionary can supply `code`, `experiment`, `noise`, `structure`, `resolved_generation`, and `dependency_versions`; remaining fields are retained in metadata extensions. The core computes actual circuit counts and checks any supplied counts and mappings. A provider should return established scientific information without guessing missing values.

See [`examples/custom_provider.py`](../examples/custom_provider.py) for a complete external-snapshot and callable-registration example. It constructs a local snapshot containing one explicit Stim recipe and does not modify the bundled catalog.

Keep a provider's dependency requirements explicit. A manifest identifies a registered provider; it must not embed arbitrary Python expressions or shell commands. Vendor a minimal, licensed source subset when that is the chosen distribution policy and preserve the source notices.

Record conversions such as argument renaming, cycle-to-step mapping, gate compilation, or noise replacement. A conversion that changes the delivered experiment is part of the recipe provenance.

## 5. Validate a representative result

Add a test that can detect a meaningful integration error: wrong basis, wrong number of complete extraction cycles, wrong BB construction, changed source bytes, incorrect boundary handling, or an inconsistent detector/observable map.

Use a pinned reference artifact when available. Avoid tests that merely recompute the same implementation detail and compare it to itself. Include the exact requested condition in the validation evidence.

## 6. Update the catalog documentation

Update the source guide, recipe description, references, third-party notices, and changelog. Add a small usage example if the source introduces a new access pattern. AI-agent context should remain concise and link to the detailed specification.

## Contribution checklist

- Stable source and recipe IDs with no collisions.
- Fixed upstream revision or released-data identity.
- Explicit license and attribution for included bytes.
- Valid parameter schema or exact fixed-artifact selections.
- Documented round, noise, and boundary semantics.
- Exact source and delivered-artifact digests where applicable.
- Matching metadata and detector/observable IDs.
- Targeted tests and reproducible validation evidence.
- Documentation that reflects the implemented behavior.

See [schema](schema.md), [provenance](provenance.md), [validation](validation.md), and [versioning](versioning.md) for the corresponding contracts.
