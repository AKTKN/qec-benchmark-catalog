# Source variants and published data

The catalog keeps each implementation or released-data source identifiable. A family search can therefore return several recipes with different extraction, noise, boundary, and annotation conventions. Snapshot `tier-s-0.0.0` has 12 sources and 25 records: 12 generator recipes, 11 artifact recipes, and 2 reference-only records. The executable inventory is the bundled catalog snapshot; inspect a recipe before selecting benchmark conditions.

## Generated circuits

| Source | Coverage in this release | Source-specific details |
| --- | --- | --- |
| [Stim](https://github.com/quantumlib/Stim) | Rotated CSS surface memory | Built-in X/Z memory generator; the four public noise arguments are set to `p`. |
| [Chromobius / clorco](https://github.com/quantumlib/chromobius) | Surface, 6.6.6 superdense, 6.6.6 middle-out | Uniform-CX and SI1000-CZ recipes preserve the source's noise implementation and gate compilation. |
| [SlidingWindowDecoder](https://github.com/gongaa/SlidingWindowDecoder) | BB72, BB144, BB288 | Pinned Gong generator, named constructions, basis-only and all-check detector variants. |
| [color-code-stim](https://github.com/seokhyung-lee/color-code-stim) | 6.6.6 superdense and tri-optimal | Separate `superdense_default` and `tri_optimal` recipes with the source's uniform circuit-noise model. |
| [NVIDIA Ising-Decoding](https://github.com/NVIDIA/Ising-Decoding) | 6.6.6 superdense | Separate schedule variants with source-specific boundary construction and noise placement. |

Vendored code is isolated under the package's private namespace. Its upstream revision, files, licenses, and modifications are documented in [`_vendor/UPSTREAM.json`](../src/qec_benchmark_catalog/_vendor/UPSTREAM.json) and the adjacent notices. The imported circuit constructors are independent of installing their upstream decoding or machine-learning applications.

Common generator recipes include the following.

| Recipe ID | Memory bases | Minimum rounds |
| --- | --- | ---: |
| `surface/rotated/stim-uniform` | X, Z | 1 |
| `surface/rotated/clorco-uniform-cx` | X, Z | 2 |
| `surface/rotated/clorco-si1000-cz` | X, Z | 2 |
| `color/666/clorco-superdense-uniform` | X, Z | 2 |
| `color/666/clorco-superdense-si1000` | X, Z | 2 |
| `color/666/clorco-middle-out-uniform` | X, Z | 1 |
| `color/666/clorco-middle-out-si1000` | X, Z | 1 |
| `color/666/color-code-stim-superdense` | X, Z | 1 |
| `color/666/color-code-stim-tri-optimal` | X, Z | 1 |
| `color/666/nvidia-superdense-nearest-neighbor` | X, Z | 2 |
| `color/666/nvidia-superdense-long-range` | Z | 2 |
| `bb/bravyi/gong-uniform` | X, Z | 1 |
| `bb/bravyi/gong-uniform-all-detectors` | X, Z | 1 |

The generator schemas define the accepted parameter domains. Distance-based recipes in the initial snapshot accept odd distance labels from 3 through 31. Gong's BB recipes select one of three named constructions. Inspect `describe(recipe_id).parameter_schema` for the bounds and defaults of the selected recipe. The round unit and boundary conventions are source-specific.

Representative implementation references are [New circuits and an open source decoder for the color code](https://arxiv.org/abs/2312.08813) for clorco, [Toward Low-latency Iterative Decoding of QLDPC Codes Under Circuit-Level Noise](https://arxiv.org/abs/2403.18901) for Gong, and [Fast and accurate AI-based pre-decoders for color codes](https://arxiv.org/abs/2607.10058) for NVIDIA. The color-code-stim source is identified in Appendix A of [Decoding with alternating weighted graph sparsification for quantum low-density parity-check codes](https://arxiv.org/abs/2610.35735). The source records specify the evidence and observed implementation revisions used here.

### Clorco round units

The catalog's middle-out round parameter counts complete X/Z extraction cycles. The pinned implementation receives twice that value in alternating half-cycle steps. The conversion is retained in `provenance.resolved_generation`. The clorco surface and superdense factories require at least two rounds; middle-out accepts one or more complete cycles.

Middle-out qubits have time-dependent measurement roles. The metadata's data-qubit set describes the expanded-code checkpoint, including the source's boundary spurs. It does not impose a static data/ancilla partition over the complete circuit.

### Gong variants

The provider pins the BB construction parameters from the upstream source for `bb72`, `bb144`, and `bb288`. Its final destructive data readout is noiseless. The basis-only and all-check recipes preserve the respective upstream `use_both` setting, while `HZH=False` is fixed in this release. Logical observable order follows the source logical-matrix rows.

`use_both` changes the retained detector annotations. A consumer comparing those variants must preserve their individual circuit and metadata identities even when their physical operation sequences coincide.

### Independent color implementations

The color-code-stim and NVIDIA sources are separate implementations. Their boundary conventions and scalar noise mappings are recorded under their own recipes. A shared superdense label does not imply byte-identical circuits or an identical preparation/readout protocol.

The NVIDIA source counts its preparation and final logical-measurement extraction cycles within `n_rounds`. Its recipe metadata preserves that unit and the source's final-boundary noise behavior.

The NVIDIA long-range recipe supports Z memory. Its pinned source's X-memory construction fails detector/reset consistency checks during feedback inlining, so the catalog rejects that basis through its parameter schema. The nearest-neighbor recipe supports both X and Z memory.

### Lee tri-optimal memory

`color/666/color-code-stim-tri-optimal` uses the catalog provider `color_code_stim_tri_optimal` and the existing `color_code_stim` source pinned at `0eb35935c1e5ff30ba3db9def30a9d35bca2f16d`. The vendored Lee builders and MIT notice are recorded in the [upstream manifest](../src/qec_benchmark_catalog/_vendor/UPSTREAM.json). See the [pinned Lee facade](https://github.com/seokhyung-lee/color-code-stim/blob/0eb35935c1e5ff30ba3db9def30a9d35bca2f16d/src/color_code_stim/color_code.py) and the [space-multiplexed circuit paper](https://doi.org/10.22331/q-2025-01-27-1609).

Choose an odd distance of at least 3, one or more full syndrome extraction cycles, X or Z memory, and a uniform circuit noise strength `p` from 0 to 0.01 inclusive. The defaults are distance 3, three rounds, Z memory and `p=0.001`. The builder uses `circuit_type="tri"`, `d2=distance`, `superdense_circuit=False` and all source detectors. Initialization, final measurement and the first extraction use the source noise settings. The metadata records the resolved `tri_optimal` CNOT sequence, constructor arguments, per-operation noise parameters and `logical_X` or `logical_Z` observable label.

Fetch and verify a portable Z-memory example offline after installing the catalog with its generator dependencies.

```sh
qec-catalog --offline fetch color/666/color-code-stim-tri-optimal \
  --params '{"distance":5,"rounds":5,"memory_basis":"Z","p":0.001}' \
  --output prepared/lee-tri-optimal
qec-catalog --offline validate prepared/lee-tri-optimal/lock.json --strict-dem
```

The `color-code-stim-to-chromobius/v1` transformation converts the source `DETECTOR(x,y,t,pauli,color)` annotations to `DETECTOR(x,y,t,basis_color)` before DEM generation. The source encodes X and Z as Pauli values 0 and 2 and red, green and blue as color values 0, 1 and 2. The new fourth coordinate encodes red, green and blue X as 0, 1 and 2 and red, green and blue Z as 3, 4 and 5. The transform preserves detector ID order, measurement-record targets, observable annotations, qubit coordinates and the physical instruction sequence. It retains `REPEAT` blocks and spatial or time coordinate shifts. It rejects nonzero shifts in coordinate dimensions four and higher and rejects missing, invalid or non-CSS basis/color annotations. See the [Chromobius coordinate specification](https://github.com/quantumlib/chromobius/blob/main/doc/chromobius_api_reference.md).

The `structure` record includes `detector_coordinate_convention`, `source_detector_coordinate_convention` and `detector_bases` in detector ID order. `provenance.resolved_generation.detector_coordinate_transformation` records the transformation version. The recipe uses the `strict_raw_dem` validation profile with error decomposition, disjoint-error approximation and gauge detectors disabled. One-round memory contains boundary detectors in its memory basis.

## Fixed-artifact inventory

The initial artifact snapshot contains **60 exact selections** in **11 recipes**. It bundles 58 circuit files; the two BeamSearch files are retrieved from their pinned upstream locations on demand. These counts describe this finite catalog release, not all files available upstream or the number of papers using them.

| Recipe ID | Exact selections | Principal parameters |
| --- | ---: | --- |
| `surface/rotated/tesseract-si1000` | 6 | `d=3,5,7`; X/Z memory; `rounds=d`; `p=0.001` |
| `surface/rotated/relay-uniform` | 6 | `d=5,7,9`; X/Z memory; `rounds=d`; `p=0.001` |
| `surface/rotated/pymatching-uniform` | 6 | `d=5,7,9`; X memory; `rounds=d`; `p=0.001,0.005` |
| `color/666/tesseract-superdense-si1000` | 6 | `d=3,5,7`; X/Z memory; source `rounds=d`; `p=0.001` |
| `color/666/tesseract-middle-out-si1000` | 6 | `d=3,5,7`; X/Z memory; source `rounds=d`; `p=0.001` |
| `color/666/tesseract-superdense-uniform` | 6 | `d=3,5,7`; X/Z memory; source `rounds=d`; `p=0.001` |
| `color/666/tesseract-middle-out-uniform` | 6 | `d=3,5,7`; X/Z memory; source `rounds=d`; `p=0.001` |
| `color/666/google-superdense-si1000` | 4 | `dataset_2`; `d5` / `d3_west` patches; X/Z memory; 5 rounds |
| `bb/bravyi/tesseract-si1000` | 6 | BB72/144/288; X/Z memory; 6/12/18 rounds; `p=0.001` |
| `bb/bravyi/relay-uniform` | 6 | BB72/144/288; X/Z memory; 6/12/18 rounds; `p=0.001` |
| `bb/bravyi/beamsearch-uniform` | 2 | BB144; X/Z memory; 12 rounds; `p=0.001` |

Use `catalog.available(recipe_id)` for the actual accepted parameter dictionaries. Fixed-artifact round labels retain their source meaning and are not automatically converted to another generator's round convention.

### Tesseract

[Tesseract's repository](https://github.com/quantumlib/tesseract-decoder) supplies `.stim` files under `testdata/surfacecodes/`, `testdata/colorcodes/`, and `testdata/bivariatebicyclecodes/`. Filenames encode fields such as `r`, `d`, `p`, `noise`, `c`, and `q`. BB files also contain a bracketed `nkd` triple and polynomial strings. Their internal commas and brackets require source-aware ingestion; runtime retrieval uses the exact stored path.

The catalog identifies the released artifact provider. It does not assign an unidentified original generator to those files. The available BB288 repository artifact is distinct from evidence about which sizes were simulated in the original [Tesseract paper](https://arxiv.org/abs/2503.10988).

### Relay

The paper-linked [Relay repository](https://github.com/trmue/relay) stores circuits under `tests/testdata/surface/` and `tests/testdata/bicycle_bivariate/`. Filenames contain fields such as `circuit`, `distance`, `rounds`, `error_rate`, `noise_model`, and `basis`. Here `basis=CX` identifies the physical gate basis; the memory basis is encoded in the circuit name.

The catalog records those files as Relay artifacts. A common BB extraction schedule does not establish Gong implementation ancestry. Representative source paper: [Relay-BP](https://arxiv.org/abs/2506.01779).

### PyMatching / Sparse Blossom

[PyMatching's benchmark data](https://github.com/oscarhiggott/PyMatching/tree/master/benchmarks/surface_codes) use names of the form `surface_code_rotated_memory_x_<distance>_<p>.stim` inside collection directories. This catalog selects the `both_bases` collections and retains both detector sectors. The upstream README records the Stim generation convention. Representative paper: [Sparse Blossom](https://arxiv.org/abs/2303.15933).

### Google superdense data

The [Google dataset release](https://zenodo.org/records/14238944) is version 1.0.0 of *Data for "Scaling and logic in the color code on a superconducting quantum processor"* (Google Quantum AI, 2024-12-22). The selected circuits are synthetic SI1000 files from the published, hardware-deformed superdense layouts.

Archive members follow:

```text
google_superdense_color_code_d3_d5/<dataset>/<patch>/<X|Z>/r<NN>/circuit_noisy_si1000.stim
```

Dataset and patch identity are retained. In particular, `d3_west` identifies a specific distance-three patch. The selected source records do not establish one scalar `p` for these embedded noise channels, so these recipes expose the published dataset and patch selections without inventing such a parameter.

These files are bundled under the release's CC-BY-4.0 terms with attribution. The archive-member acquisition tooling can verify individual members using checked HTTP byte ranges. Its record distinguishes the published archive checksum from the independently verified extracted-member hash.

### IonQ BeamSearch

The [BeamSearchDecoder repository](https://github.com/ionq-publications/BeamSearchDecoder) provides the two BB144 files with names of the form:

```text
StimCircuit/BB[[144,12,12]],memory_<X|Z>,error_rate=0.001,syndrome_rounds=12.stim
```

The source's CC-BY-NC-SA-4.0 terms are retained in its record. The initial distribution keeps these artifacts remote-only and verifies their pinned source hashes when requested. Representative paper: [Beam-search decoding](https://arxiv.org/abs/2512.07057).

## Reference-only source records

The catalog also retains scientifically relevant sources that do not provide a supported executable path in this release:

- `bb/bravyi/ibm-original-reference`: [IBM BivariateBicycleCodes](https://github.com/sbravyi/BivariateBicycleCodes), the original custom NumPy simulation and error-propagation implementation. The recorded Apache-2.0 source is pinned at `fa77e3333d3ec44c79d8f914dd24c040d1da471b`. This release supplies its source record without a Stim conversion or redistributed source code.
- `bb/bravyi/blue-reference`: [Blue et al., ml_bb_decoding](https://github.com/jblue1/ml_bb_decoding), an independent BB72/BB144 generator source. A redistribution license was not identified in the inspected source snapshot, so the generator is referenced rather than vendored or executed by the package.

These records appear with `search(include_reference=True)` and explain their availability status. No substitute circuit is returned for a reference-only entry.

## Revisions and paper evidence

The source records retain full commit IDs or dataset-release identifiers. Observed implementation snapshots are labeled as such; they are not automatically historical paper pins. Source-provided circuits, a paper's protocol description, and a reproduced numerical result are separately identifiable forms of evidence.

For maintainer-level filename parsing, exact range verification, and ingestion evidence, see [`tools/source_ingestion/README.md`](../tools/source_ingestion/README.md).
