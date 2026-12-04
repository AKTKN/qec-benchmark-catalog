# Consumer contract and qec-decoder-sim integration

`qec-benchmark-catalog` is an independent source supplier. It returns a
`CircuitBundle` or a `DemBundle` with a resolved metadata record. Consumers
select the bundle type through the public API and preserve the source metadata.

![Circuit retrieval and consumption](figures/catalog_workflow.svg)

The figure shows the package boundary and the consumer integration described below.

## Preparation boundary

Resolve and materialize the selected input once per physical experimental
condition with `Catalog.resolve()` and `Catalog.materialize()`. The verified
prepared-instance cache can supply a previous result without acquiring generator
inputs again. Export the selected bundle and carry its digest, metadata, and
lock into the benchmark manifest. `Catalog.open(offline=True).load_lock(path)`
verifies the exported files locally, without consulting the preparation
environment or regenerating the payload.

The lock embeds the original recipe, source, provider version and snapshot
digest. A new bundled recipe changes the digest used when resolving a fresh
request. Previously exported locks verify against their embedded identities.

`qec-catalog fetch` reports `payload_kind` (`circuit` or `dem`) and
`payload_sha256`. Circuit consumers can also read the existing `circuit_sha256`
field.

The calling application chooses its catalog snapshot explicitly for a reproducible run. A resumed run uses the resolved circuit and source identities saved in the original manifest.

## Division of responsibility

| Catalog package | Simulator or decoder consumer |
| --- | --- |
| Discover recipes and supported selections | Choose a benchmark workload and decoder settings |
| Obtain or generate the specified circuit | Construct decoder views and DEM representations |
| Preserve scientific metadata and provenance | Sample physical shots and execute decoders |
| Supply established detector/observable semantics | Preserve full-to-view mappings and prediction conventions |
| Verify artifact integrity and declared structural properties | Store per-shot results and compute benchmark metrics |

## Detector views

The circuit's physical identity and a decoder's detector selection are separate records. If the simulator constructs an X-only or Z-only view, it should preserve the physical gates, noise, resets, measurements, and logical observable definitions while recording the detector mapping it changes.

Use the provider's detector semantics when available. The ordered
`structure.detector_bases` may contain X, Y, Z, and null. A null table indicates
that the source supplies no classifications. The pinned Clorco provider and
the Lee tri-optimal recipe supply the Chromobius color and basis coordinate.
If the source lacks authority for a requested classification, require an
explicit consumer mapping or select the full-detector view.

Logical-only error mechanisms must remain present after a detector projection. The catalog's provenance should be retained alongside the view mapping and DEM conversion options.

### Lee tri-optimal full detector view

With a simulator version that recognizes `color/666/color-code-stim-tri-optimal`,
prepare the full detector view from the [exported catalog lock](sources.md#lee-tri-optimal-memory).
The simulator verifies the recipe and pinned source identity, then checks the
basis labels against the returned circuit coordinates in detector ID order.

```python
from qec_decoder_sim.dem_manager import DemMatrixSpec
from qec_decoder_sim.inputs import SourceSpec, prepare_source, prepare_view

source = prepare_source(
    SourceSpec("portable_bundle", lock="prepared/lee-tri-optimal/lock.json"),
    offline=True,
)
view = prepare_view(
    source, "full", color_coordinates=True,
    preprocessing=DemMatrixSpec(input_dem="raw", merge_policy="none"),
)
```

The full view uses the raw DEM and keeps the circuit's detector and observable
order. Chromobius compatibility also depends on the error mechanisms and
excitation structure of the supplied DEM. See the [Chromobius API reference](https://github.com/quantumlib/chromobius/blob/main/doc/chromobius_api_reference.md).

## DEM preparation

The catalog supplies the circuit used to derive a DEM. Record the actual Stim version and all conversion options in the simulator's preparation record. Decomposition, graphification, approximation of disjoint mechanisms, and gauge handling can change the decoder's model and require separate identities.

For the accepted surface-memory baseline, the physical model uses an undecomposed DEM with `decompose_errors=False`, `approximate_disjoint_errors=False`, and `allow_gauge_detectors=False`. Other recipes can expose their tested capabilities, while each consumer chooses and records the conversion it actually uses.

## Integration boundary

The simulator's preparation adapter accepts a verified catalog bundle and
passes its payload and metadata to the existing preparation pipeline. The
catalog's generator dependencies are declared in `pyproject.toml`.

The design audit used `qec-decoder-sim` commit
`cea5670142301cf832a17da05586929034068dd0` for the original circuit-building
and coordinate contracts. See the [simulator source](https://github.com/AKTKN/qec-decoder-sim).

## Published DEM input

Read `DemBundle.dem` as the delivered statistical model. A DEM bundle has null
physical qubit and measurement counts. Sample its complete model and preserve
separator-correlated events, logical-only mechanisms, and observable order in
decoder-side transformations. Circuit-to-DEM decomposition requires a circuit
payload.
