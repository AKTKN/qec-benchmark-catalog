# qec-benchmark-catalog

Version **0.0.0** — source-aware circuit datasets for quantum error-correction decoder benchmarks.

Load a quantum-memory experiment as a `stim.Circuit` and a machine-readable metadata record, using the same Python API for parameterized generators and published `.stim` files. Each source variant has its own recipe ID, parameters, provenance, and validation evidence.

The initial **Tier S** scope is:

- Fixed-layout CSS rotated surface memory, including the Stim Z/N extraction baseline and explicitly identified source variants.
- Triangular **6.6.6 color memory**, with **superdense** and **middle-out** extraction kept separate.
- **Bivariate bicycle memory** with **72, 144, and 288 data qubits**, including distinct generator and released-artifact sources.

The bundled snapshot contains **12 generator recipes**, **11 fixed-artifact recipes**, and **2 reference-only records** across 12 sources. The fixed inventory has 60 exact selections: 58 circuits are bundled and 2 BeamSearch circuits are available through verified remote retrieval. [The source guide](docs/sources.md) lists their IDs and supported variants.

The package prepares circuits and records how they were obtained. A simulator supplies the DEM preparation policy, decoder views, sampling, decoder execution, and result storage.

![Circuit retrieval and consumption](docs/figures/catalog_workflow.svg)

## Install

Python 3.11 or newer is required. From a checkout or an unpacked source release:

```bash
python -m pip install .
```

For development:

```bash
python -m pip install -e '.[dev]'
python -m pytest
```

The version 0.0.0 source release and wheel can be installed directly. Publication to PyPI or to a GitHub repository is a separate release step; this repository is ready to upload.

## Quick start

```python
import qec_benchmark_catalog as qbc

catalog = qbc.Catalog.open()

bundle = catalog.load(
    "surface/rotated/stim-uniform",
    distance=7,
    rounds=7,
    memory_basis="Z",
    p=0.001,
)

circuit = bundle.circuit               # stim.Circuit
metadata = bundle.metadata.to_dict()   # JSON-compatible resolved record

print(circuit.num_detectors, circuit.num_observables)
bundle.export("prepared/surface-d7")
```

The export contains `circuit.stim`, `metadata.json`, and `lock.json`. Keep this bundle with the benchmark's preparation records. The lock reopens the exported result without retrieving or regenerating its source:

```python
offline = qbc.Catalog.open(offline=True)
same = offline.load_lock("prepared/surface-d7/lock.json")
assert same.circuit == circuit
```

See [Getting started](docs/getting_started.md) for discovery, fixed datasets, and reproducible exports.

## Select a source explicitly

Search returns recipe descriptions without materializing their circuits:

```python
for recipe in catalog.search(family="color"):
    print(recipe.id)

info = catalog.describe("surface/rotated/stim-uniform")
print(info.parameter_schema)
print(info.source)
```

The source, extraction schedule, noise definition, and protocol boundaries belong to the selected recipe. Selecting another recipe can change the physical experiment even when the nominal code parameters are unchanged.

For a fixed-artifact recipe, choose an exact available combination:

```python
fixed = catalog.describe("surface/rotated/pymatching-uniform")
selection = catalog.available(fixed.id)[0]
bundle = catalog.load(fixed.id, **selection)
```

`available()` returns complete parameter dictionaries accepted by `load()`. The catalog does not select a nearest error probability or synthesize missing combinations in a fixed collection.

For a fixed artifact, an export also retains the original source bytes in `source.stim`; their digest is separate from that of the delivered Stim serialization.

[Source guide](docs/sources.md) explains the source lineages, original naming rules, and reference-only records. The installed snapshot is the authoritative inventory; `search(include_reference=True)` also lists entries that describe a source without providing an executable Stim loader.

## Command line

```bash
qec-catalog list
qec-catalog describe surface/rotated/stim-uniform
qec-catalog fetch surface/rotated/stim-uniform \
  --params '{"distance":7,"rounds":7,"memory_basis":"Z","p":0.001}' \
  --output prepared/surface-d7
```

The CLI also provides `available` and `validate`. Run `qec-catalog --help` and the relevant subcommand's `--help` for options. For shell-independent workflows, place a JSON parameter object in a file and use `--params-file`.

## What is recorded

The returned metadata identifies the catalog and recipe, resolved parameters, scientific protocol, source revision, generator or artifact identity, dependency versions, circuit digest, and executed validation checks. Detector and observable semantics refer to the returned circuit's IDs. Source-specific details remain available rather than being flattened into a generic family label.

The source digest identifies original bytes. The circuit digest identifies the delivered serialization. Protocol evidence, artifact integrity, and numerical reproduction are separate validation questions.

## Documentation

| Document | Purpose |
| --- | --- |
| [Getting started](docs/getting_started.md) | Installation, discovery, generation, fixed data, exports |
| [API reference](docs/api.md) | Public objects and access methods |
| [Catalog model](docs/catalog_model.md) | Entities, scientific identity, parameters and boundaries |
| [Schema reference](docs/schema.md) | JSON fields, parameter constraints, and extension rules |
| [Sources](docs/sources.md) | Source variants, filenames, citations and scope |
| [Provenance](docs/provenance.md) | Revisions, hashes, evidence and citation policy |
| [Validation](docs/validation.md) | Integrity checks, scientific checks and test strategy |
| [Offline use](docs/offline.md) | Cache behavior, prepared exports and cluster preparation |
| [Adding sources](docs/adding_sources.md) | Add a fixed artifact, recipe, or generator provider |
| [Versioning](docs/versioning.md) | Snapshot and API evolution |
| [Simulator integration](docs/qec_decoder_sim.md) | Consumer boundary and future qec-decoder-sim adapter |
| [Agent context](docs/agent_context.md) | Project context for AI coding agents |

Runnable examples live in [`examples/`](examples/). The diagram has an editable [Mermaid source](docs/figures/catalog_workflow.mmd) and a [Python renderer](docs/figures/render_workflow.py).

## Development and release

```bash
python -m pip install -e '.[dev]'
python -m pytest
python -m build
```

Use the offline test suite for routine development. Network integration checks are explicit, so upstream availability is separated from local behavior. The contribution guide describes source pinning and reference-artifact requirements.

The release was checked with 183 passing tests and a fresh wheel installation
covering all 23 executable recipes. Exact dependency versions and executed
checks are recorded in [`requirements-validation.txt`](requirements-validation.txt)
and the [validation reports](docs/validation.md).

The initial release is an experimental interface. Saved circuit exports retain the exact result of a prepared experiment while the package evolves. See [versioning](docs/versioning.md) and [CHANGELOG.md](CHANGELOG.md).

## Attribution and license

The catalog's original code and documentation are licensed under **Apache-2.0**. Vendored implementations and redistributed data retain their upstream licenses and notices. Consult the source records and bundled third-party notices for each recipe.

Use [`CITATION.cff`](CITATION.cff) for this software and the recipe's references for the upstream code, extraction protocol, implementation, and data. Source availability and paper-specific evidence are recorded separately.
