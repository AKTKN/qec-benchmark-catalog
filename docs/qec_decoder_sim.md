# Consumer contract and qec-decoder-sim integration

`qec-benchmark-catalog` is an independent circuit supplier. Its common output is a Stim circuit with a resolved metadata record. A consumer should not need source-specific filenames, upstream function names, or archive layouts.

![Circuit retrieval and consumption](figures/catalog_workflow.svg)

The figure describes the package boundary. The final simulator step is a consumer integration, not a claim that a particular released version of `qec-decoder-sim` already calls this package.

## Preparation boundary

Resolve and materialize the selected circuit once per physical experimental condition. Preserve the resolved metadata and circuit digest in the run manifest. Workers consume the prepared circuit; source retrieval and circuit generation must not be repeated for each shot or execution chunk.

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

Use the provider's detector semantics when available. An arbitrary source's coordinate tuple is not a universal basis encoding. If the metadata does not establish a requested classification, require an explicit consumer mapping or select the full-detector view.

Logical-only error mechanisms must remain present after a detector projection. The catalog's provenance should be retained alongside the view mapping and DEM conversion options.

## DEM preparation

The catalog supplies the circuit used to derive a DEM. Record the actual Stim version and all conversion options in the simulator's preparation record. Decomposition, graphification, approximation of disjoint mechanisms, and gauge handling can change the decoder's model and require separate identities.

For the accepted surface-memory baseline, the physical model uses an undecomposed DEM with `decompose_errors=False`, `approximate_disjoint_errors=False`, and `allow_gauge_detectors=False`. Other recipes can expose their tested capabilities, while each consumer chooses and records the conversion it actually uses.

## Integration work

The minimal runtime change is a preparation adapter that accepts the catalog bundle, passes its `stim.Circuit` into the existing preparation pipeline, and persists its metadata. The adapter must not couple circuit selection to a decoder implementation, worker scheduler, or analysis framework. The catalog's own generator dependencies are declared in `pyproject.toml`.

The historical public `qec-decoder-sim` snapshot inspected during the design audit was commit `cea5670142301cf832a17da05586929034068dd0`. Its circuit-building seam and detector-coordinate conventions informed this contract. The current runtime checkout must be inspected before implementing its adapter; this document does not assert the state of a later checkout.

Source: [AKTKN/qec-decoder-sim](https://github.com/AKTKN/qec-decoder-sim).

## Published DEM input

Dispatch on `isinstance(bundle, DemBundle)` before accessing `.circuit`. Circuit bundles can use the simulator's normal sampling/view/DEM pipeline. A DEM-only bundle supports only a DEM-aware decoder evaluation or DEM sampling pipeline; do not reconstruct a physical circuit or assume unknown detector-basis mappings. Save the portable lock and metadata with the benchmark outputs.
