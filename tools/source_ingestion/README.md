# Source ingestion and independent byte verification

The public catalog keys are independent of upstream filenames. This directory
contains maintainer tooling for verifying the exact external artifacts referenced
by a catalog snapshot. It does not modify gates, noise, measurements, detectors,
observables, or qubit numbering.

## Contract

Each artifact record supplies its source URL, complete upstream path, expected
SHA256 and byte length. Git-hosted files additionally record the repository commit
and, when available, the Git blob SHA1 checked during ingestion. An archive member
records the release, member path, ZIP local-header offset, compressed size, and
independent checksum of the extracted member.

Run the verifier with a JSON manifest containing `recipes[*].artifacts[*]`:

```bash
python tools/source_ingestion/verify_artifact_sources.py \
  catalog/inputs/artifacts.json --output /tmp/qec-source-check --source tesseract
```

Omit `--source` to verify all sources. This performs network I/O and is separate
from the normal offline test suite. Downloaded copies go only to the explicitly
provided output directory. IonQ/BeamSearch artifacts are remote-only and retain
their CC-BY-NC-SA-4.0 license.

## Source-specific filename rules

| Source | Filename or archive structure | Interpretation retained by ingestion |
|---|---|---|
| Tesseract | `testdata/{surfacecodes,colorcodes,bivariatebicyclecodes}/r=...,d=...,p=...,noise=...,c=...,...stim` | `r` is the upstream round field; `c` includes construction and memory basis; `q` is a source-reported total-qubit label. The BB `nkd` triple and polynomial strings contain internal delimiters. |
| Relay | `tests/testdata/{surface,bicycle_bivariate}/circuit=...,distance=...,rounds=...,error_rate=...,noise_model=...,basis=...stim` | Memory basis comes from the `circuit` name. `basis=CX` refers to the physical gate basis. BB names encode the reported code parameters. |
| PyMatching | `benchmarks/surface_codes/<collection>/surface_code_rotated_memory_x_<d>_<p>.stim` | The selected `both_bases` collections retain both detector sectors. The associated README supplies the Stim regeneration convention. |
| IonQ BeamSearch | `StimCircuit/BB[[n,k,d]],memory_<X|Z>,error_rate=<p>,syndrome_rounds=<r>.stim` | The selected files are the exact distributed BB144 memory artifacts; they are not a claim of a parameterized generator. |
| Google | `google_superdense_color_code_d3_d5/<dataset>/<patch>/<X|Z>/r<NN>/circuit_noisy_si1000.stim` | Dataset number and patch name are separate dimensions. A distance-three patch can be `d3_west`, `d3_east`, or `d3_north`; these are not interchangeable. |

The released finite index is authoritative for supported combinations. A reader
must not synthesize a missing path from these naming patterns or select a nearest
parameter value. A new upstream layout is handled in ingestion and becomes a new
catalog snapshot after verification.

## Large archives

The Google dataset archive is approximately 738 MB. The verifier fetches the
known ZIP local header and compressed member through exact HTTP byte ranges. It
checks the returned range, the member name, compression method, decoded size and
available CRC, then verifies the member's SHA256. A server that does not honor
the requested range raises an error rather than implicitly downloading the full
archive. The archive's published checksum identifies the source release; it is
not represented as having been independently verified by a partial download.

## Evidence boundaries

An inspected repository commit establishes the bytes shipped in this snapshot.
It does not assert that the historical paper used that commit. Representative
papers are associated with their source collections, while paper-specific circuit
usage requires separate evidence. For example, the selected Tesseract repository
contains a static `[[288,12,18]]` BB circuit; this does not establish its use in the
original Tesseract paper.

The metadata labels `n`, `k`, and `d` are source-reported code properties. Syntax,
structural counts, checksums, and supported DEM conversion are checked separately.
No universal detector-coordinate convention is inferred during file ingestion.
