# Versioning and reproducibility

Version 0.0.0 establishes the initial public API and dataset schema. During the 0.x series, a release can refine the interface; its changelog must describe user-visible changes and migration requirements.

## Independent version dimensions

| Identity | What it fixes |
| --- | --- |
| Package version | Python API and provider implementation shipped by this project |
| Schema version | Meaning and structure of machine-readable records |
| Catalog snapshot | The set of recipe/source records and their revisions |
| Recipe revision | Protocol definition, defaults, parameter mapping, and source binding |
| Upstream revision | The original implementation or released data snapshot |
| Artifact digest | Exact source or delivered circuit bytes |

A single package version is not a complete benchmark identity. Persist the resolved metadata and delivered circuit with a scientific run.

## Changing an entry

Do not reuse an existing immutable identity for different bytes or scientific conditions. A change to extraction order, noise insertion, boundary treatment, logical observables, or parameter interpretation requires a new recipe revision or a distinct recipe, together with an explicit change description.

A corrected URL can preserve a source-byte identity when the bytes and their verification hash are unchanged. New citations and descriptive corrections can leave the circuit byte digest unchanged. The request ID also includes the snapshot content, so a metadata-only snapshot update can change that ID.

## Historical results

An exported bundle retains the selected circuit and resolved metadata, so loading it does not require running a historical generator. Re-generating the original result additionally requires the recorded source and compatible generation environment.

Record the actual environment used. A source revision observed during catalog development must not be relabeled as a paper-specific pin unless evidence establishes that relationship.

## Schema evolution

Readers validate the declared schema version before interpreting a snapshot. New optional scientific information can be added through documented extensions. Changes to required field meanings need a new schema version and a migration path.

The bundled snapshot and externally supplied snapshots share the same schema. External data does not bypass validation or provider registration.

## Release procedure

1. Reconcile the catalog inventory, documentation, and source/license records.
2. Run the offline suite and targeted integration checks for changed sources.
3. Build both wheel and source distribution and verify installation outside the checkout.
4. Include the schema, catalog data, required notices, and bundled artifacts in both distributions.
5. Record the package version, validation evidence, and distribution checksums.
6. Commit the release contents and tag the exact reviewed commit when publishing.

No remote repository or PyPI publication is implied by building the distributions locally.
