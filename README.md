# QEC Benchmark Catalog

A source-qualified catalog of quantum error-correction memory circuits, published detector error models (DEMs), and companion research data. Select a named benchmark recipe and obtain a Stim object together with its scientific conditions and provenance. The catalog keeps code construction, extraction schedule, noise protocol, source revision, and detector/observable ordering distinct, enabling reproducible decoder comparisons without requiring each user to reconstruct upstream file layouts or circuit generators.

![Catalog workflow](docs/figures/catalog_workflow.svg)

## Install

Python 3.11 or later (3.11/3.12 recommended for the pinned Stim dependency).

```bash
python -m pip install .
# Also enable the native QUITS generator recipes:
python -m pip install '.[quits]'
```

## Quick start

```python
from qec_benchmark_catalog import Catalog, DemBundle

catalog = Catalog.open()
print([r.id for r in catalog.search(family="hypergraph_product")])

bundle = catalog.load("surface/rotated/stim-uniform", distance=7, rounds=7, p=0.001)
circuit = bundle.circuit
print(bundle.metadata.to_dict())

# Named source presets fix the protocol internally.
mitten = catalog.load("bhardwaj-mitten-150-x", p=0.001)
lock = mitten.export("prepared/mitten150")
restored = Catalog.open(offline=True).load_lock(lock)

# A published DEM is not a reconstructed physical circuit.
result = catalog.load("bhardwaj-mitten-150-dem")  # emits DemOnlyWarning
assert isinstance(result, DemBundle)
dem = result.dem
```

Inspect exact supported selections with `describe(id)` and `available(id)`. Unavailable selections raise an error rather than silently falling back to a different source, schedule, or noise model. Newly added presets accept only `p` (default 0.001); fixed datasets support only their actual published values.

## Source preparation and offline use

This rebuilt distribution contains the complete recipe index, original bundled circuits from 0.0.0, and verified companion inputs/data. Additional upstream files are retrieved from pinned commits, checked against their recorded SHA-256 and/or Git blob identity and byte length, and cached locally. Prepare once in a network-enabled environment; use the same cache on offline workers.

```bash
qec-catalog list
qec-catalog prefetch --source yarn
qec-catalog prefetch --source malcolm-shyps
qec-catalog fetch bhardwaj-mitten-150-x --output prepared/mitten150
qec-catalog --offline fetch bhardwaj-mitten-150-dem --output prepared/mitten-dem
```

Run `qec-catalog prefetch` to prepare the entire catalog. A missing source, failed checksum, unsupported parameter, or missing optional generator dependency is an explicit error. The original BeamSearch dataset has a separate noncommercial license; consult upstream terms before fetching or using it.

Companion data can be discovered and fetched separately:

```python
for record in catalog.paper_data(source="malcolm-shyps"):
    print(record["id"])
    raw_csv = catalog.fetch_paper_data(record["id"])
```

## Coverage and documentation

- Rotated surface, triangular color, and bivariate bicycle memory circuits from several established implementations and public datasets.
- QUITS hypergraph-product and lifted-product presets; published SHYPS subsystem HGP and Bicycle Race circuits.
- Original Yarn Mitten matrix/schedule reconstructions and published DEM; source-distinct dist-m4ri Mitten variants.

See [preset inventory](docs/presets.md), [API](docs/api.md), [schema](docs/schema.md), [provenance](docs/provenance.md), [integration guide](docs/qec_decoder_sim.md), and [adding sources](docs/adding_sources.md). The [reconstruction report](docs/reconstruction.md) records the precise scope and verification status of this rebuilt 0.0.1 distribution. Cite the corresponding upstream papers and data sources in benchmark publications; see [CITATION.cff](CITATION.cff) and [third-party notices](THIRD_PARTY_NOTICES.md).
