# Getting started

## Install from the source release

Use Python 3.11 or newer. Unpack the repository, create an environment, and install it:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install .
```

On Windows, activate the same environment with the command appropriate to the shell, such as `.venv\Scripts\Activate.ps1` in PowerShell. WSL can use the POSIX commands above.

## Inspect the catalog

```python
import qec_benchmark_catalog as qbc

catalog = qbc.Catalog.open(cache_dir=".qec-cache")
for recipe in catalog.search():
    print(recipe.id, recipe.source)

recipe = catalog.describe("surface/rotated/stim-uniform")
print(recipe.to_dict())
```

Opening a catalog and reading its descriptions is separate from materialization. Use `parameter_schema` to inspect accepted parameter names, types, defaults, and domains. `search()` can filter by `family`, `source`, `extraction`, and `kind`.

Reference-only entries are omitted from the default executable inventory. Include them explicitly when investigating lineage:

```python
all_records = catalog.search(include_reference=True)
```

## Generate a surface-memory circuit

```python
bundle = catalog.load(
    "surface/rotated/stim-uniform",
    distance=5,
    rounds=5,
    memory_basis="Z",
    p=0.001,
)
```

This recipe sets the four documented Stim generator noise arguments to `p`. It uses the requested memory basis and returns a complete circuit including detectors and logical observables. See the metadata's resolved parameters and source record for the concrete generation identity.

```python
circuit = bundle.circuit
print(circuit)
print(bundle.metadata.to_dict())
```

## Load color and bivariate bicycle recipes

The same access method selects the extraction schedule through the recipe ID and the code size through its parameters:

```python
superdense = catalog.load(
    "color/666/clorco-superdense-uniform",
    distance=3, rounds=3, memory_basis="Z", p=0.001,
)
middle_out = catalog.load(
    "color/666/clorco-middle-out-uniform",
    distance=3, rounds=3, memory_basis="Z", p=0.001,
)
bb = catalog.load(
    "bb/bravyi/gong-uniform",
    code_instance="bb72", rounds=3, memory_basis="Z", p=0.001,
)
```

For the Gong recipes, `code_instance` also accepts `bb144` and `bb288`. Other sources have their own recipe IDs and parameter domains. The source guide documents round units, boundary handling, detector annotations, and noise definitions for each implementation.

## Load published circuit data

Artifact recipes expose a finite inventory:

```python
recipe = catalog.describe("surface/rotated/pymatching-uniform")
selections = catalog.available(recipe.id)
print(selections)

bundle = catalog.load(recipe.id, **selections[0])
```

Each selection maps to an exact source file. The provider retrieves its bytes, verifies the expected checksum, parses the circuit, and returns the same bundle interface used by a generator.

For a study, record both the chosen recipe ID and parameter dictionary explicitly in your experiment configuration. `catalog.search(kind="artifact")` lists other published-data sources.

## Resolve before materializing

```python
request = catalog.resolve(
    "surface/rotated/stim-uniform",
    distance=7,
    rounds=7,
    memory_basis="X",
    p=0.001,
)
bundle = catalog.materialize(request)
```

`resolve()` validates the request and fixes the selected identity. `materialize()` performs the generation or acquisition. `load()` combines the two operations.

## Export a benchmark input

```python
bundle.export("prepared/experiment-001")

restored = qbc.Catalog.open(offline=True).load_lock(
    "prepared/experiment-001/lock.json"
)
assert restored.circuit == bundle.circuit
```

The export stores the circuit, resolved metadata, and verification information together. Transfer the entire directory to a simulator or cluster. Preserve its filenames and contents so the lock can verify the bundle.

An exported circuit can be read directly by Stim:

```python
import stim

circuit = stim.Circuit.from_file("prepared/experiment-001/circuit.stim")
```

Use the catalog lock loader when the metadata and byte-integrity checks should travel with that circuit.

## Consume the circuit

The simulator chooses its DEM conversion and sampling settings. A small example is:

```python
dem = bundle.circuit.detector_error_model(
    decompose_errors=False,
    approximate_disjoint_errors=False,
    allow_gauge_detectors=False,
)
detectors, observables = bundle.circuit.compile_detector_sampler(seed=7).sample(
    32,
    separate_observables=True,
)
```

This example is a smoke check for a compatible recipe. Store actual conversion options and sampler settings in the simulator's experiment record. See [the consumer contract](qec_decoder_sim.md) for view construction and provenance retention.
