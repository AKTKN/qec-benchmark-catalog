# Third-party source code and data

Catalog-authored code and documentation are distributed under the Apache License
2.0 in [LICENSE](LICENSE). Each upstream component retains its own license. The
catalog does not relicense circuits, source code, or data retrieved from an
upstream project.

The exact source revision, representative papers, original artifact paths and
checksums are recorded in
[the bundled snapshot](src/qec_benchmark_catalog/data/catalog.json). Source
descriptions and selection rules are in [docs/sources.md](docs/sources.md).

## Included circuit-generation code

| Source | Included material | License | License and notices |
|---|---|---|---|
| [Chromobius](https://github.com/quantumlib/chromobius), Google LLC and contributors | Pinned `gen` and `clorco` circuit-building helpers | Apache-2.0 | `_vendor/chromobius/LICENSE` |
| [SlidingWindowDecoder](https://github.com/gongaa/SlidingWindowDecoder), Anqi Gong and contributors | BB construction and syndrome circuit helpers | MIT | `_vendor/gong/LICENSE` |
| [NVIDIA Ising-Decoding](https://github.com/NVIDIA/Ising-Decoding), NVIDIA Corporation and affiliates | Superdense color-code circuit helpers | Apache-2.0 | `_vendor/nvidia/LICENSE`, `_vendor/nvidia/NOTICE` |
| [color-code-stim](https://github.com/seokhyung-lee/color-code-stim), Seok-Hyung Lee and contributors | Tanner graph, noise and circuit-building subset | MIT | `_vendor/color_code_stim/LICENSE` |

Paths in this table are relative to `src/qec_benchmark_catalog`. Original copyright
headers and license texts are retained. The NVIDIA NOTICE is preserved in full;
its dependency inventory describes the upstream distribution and does not imply
that every listed dependency is included here.

The packaged files live in a private namespace. Import-path relocation and
catalog modification notices are recorded per file in
[`_vendor/UPSTREAM.json`](src/qec_benchmark_catalog/_vendor/UPSTREAM.json), together
with original and packaged SHA256 digests. Circuit-generation algorithms are not
changed. The vendor policy is documented in
[`_vendor/README.md`](src/qec_benchmark_catalog/_vendor/README.md).

Stim is an installed dependency, not a vendored copy. Its pinned generator is
provided by [Stim](https://github.com/quantumlib/Stim), copyright Google LLC and
contributors, under Apache-2.0. Other installed dependencies retain the licenses
distributed with their own packages.

## Included fixed circuit artifacts

The following 58 `.stim` files are redistributed as original, unmodified source
bytes. The catalog separately creates normalized Stim serialization when a
circuit is materialized. Original-byte SHA256 and normalized-circuit SHA256 are
separate provenance fields.

| Source | Number of files | License | Included license |
|---|---:|---|---|
| [Tesseract decoder](https://github.com/quantumlib/tesseract-decoder), Google LLC and contributors | 36 | Apache-2.0 | `data/licenses/tesseract-LICENSE.txt` |
| [Relay decoder](https://github.com/trmue/relay), upstream authors and contributors | 12 | Apache-2.0 | `data/licenses/relay-LICENSE.txt` |
| [PyMatching](https://github.com/oscarhiggott/PyMatching), Oscar Higgott and contributors | 6 | Apache-2.0 | `data/licenses/pymatching-LICENSE.txt` |
| [Google Quantum AI color-code dataset](https://doi.org/10.5281/zenodo.14238944) | 4 | CC-BY-4.0 | `data/licenses/google-CC-BY-4.0.txt` |

The Google Quantum AI files come from *Data for "Scaling and logic in the color
code on a superconducting quantum processor"*, Zenodo record 14238944, version
1.0.0, released 2024-12-22, DOI `10.5281/zenodo.14238944`. Four original Stim
archive members are included. The source author is Google Quantum AI. Original
file bytes are unchanged; normalized metadata, selection indexes and runtime
serialization are catalog contributions. Attribution, DOI, archive membership,
original filename and license are retained in each applicable source record and
returned provenance.

## Downloadable and reference-only entries

Two BB144 artifacts from
[IonQ BeamSearchDecoder](https://github.com/ionq-publications/BeamSearchDecoder)
are indexed for retrieval from a fixed commit but their circuit bytes are not
bundled in this distribution. The source declares CC-BY-NC-SA-4.0; its license
text is included at `data/licenses/beamsearch-LICENSE.txt`. Downloaded material
continues to be governed by that source license.

[Blue et al.](https://github.com/jblue1/ml_bb_decoding) is a reference-only entry.
No license was identified in the inspected source tree, and no code or circuit
bytes from that repository are distributed or executed by this package.

[IBM BivariateBicycleCodes](https://github.com/sbravyi/BivariateBicycleCodes) is a
reference-only entry because its original simulator has no catalog Stim adapter.
Its license is Apache-2.0 and a copy is retained at
`data/licenses/ibm-LICENSE.txt`; its implementation is not bundled.

## Attribution in derived benchmark records

Exported metadata retains source identity, pinned revision, source license,
paper references and artifact location. Preserve these fields when sharing
benchmark inputs or results. Cite the original construction and circuit source
along with the catalog snapshot used to retrieve it.

## Additional sources in 0.0.1

The source records and pinned upstream locators in `catalog/inputs/extended.json` are authoritative for the newly indexed data. Bundled QUITS classical matrices are distributed under the original MIT notice (Mingyu Kang); bundled Malcolm SHYPS CSVs are distributed under the original MIT notice (Photonic Inc.). Both notices are included in `data/licenses`. The optional native QUITS dependency retains its upstream license. Bicycle Race data are CC BY 4.0; Yarn is MIT; dist-m4ri is GPL-2.0-only. Newly indexed large source files are not redistributed in this archive: they are retrieved into the user's local cache under their respective upstream terms. No third-party license is changed by this catalog.
