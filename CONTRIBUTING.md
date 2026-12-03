# Contributing

Contributions can add a source, a scientific variant, a fixed artifact, a provider, or a correction to provenance. Keep the public access contract stable and make scientific differences explicit.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest
```

Run a targeted test while developing, then the offline suite before preparing a release. External-source acquisition checks are opt-in integration tests. Inspect the test configuration for the appropriate marker and command.

## Adding data

Read [Adding sources](docs/adding_sources.md). A data contribution includes a source identity, immutable locator, parameter interpretation, provenance, applicable license, and meaningful validation evidence. Fixed inventories store exact available parameter combinations.

Use existing providers where they implement the required source semantics. Add a provider when a new file or generation format needs its own adapter. Preserve original source notices and describe every modification to vendored code.

## Reviewing a change

Explain the concrete scientific or software issue, the resulting behavior, and the validation performed. Include the affected recipe IDs and source revisions. A circuit-changing fix must carry the appropriate recipe/version update so an older resolved experiment remains identifiable.

Update the relevant user documentation and examples. If the change affects the provider protocol or metadata schema, also update `docs/agent_context.md` and the schema/versioning documentation.

## Build a release candidate

```bash
python -m build
```

Install the resulting wheel into an environment outside the source checkout and run a small generator, fixed-artifact, and exported-lock example. Check that schemas, catalog records, required source notices, and bundled artifact bytes are present in the distributions.

The source archive, wheel, and repository ZIP should contain the same reviewed release contents. Keep temporary caches, virtual environments, research downloads, and credentials out of the repository.

## Documentation and illustrations

Documentation is written in English. Use explicit definitions and runnable examples. The workflow figure is maintained as an SVG with a Mermaid source and an optional matplotlib renderer in `docs/figures/`. Preserve the catalog/consumer boundary when changing it.
