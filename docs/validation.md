# Validation model and test strategy

Validation records answer specific questions about a specific record or artifact. A successful file download, a valid Stim circuit, a verified paper protocol, and a reproduced logical-error curve are separate results.

## Validation layers

| Layer | Check | Evidence |
| --- | --- | --- |
| Catalog structure | Required fields, declared types, unique IDs, valid references | Schema validation and catalog tests |
| Request validity | Parameter types, domains, defaults, and supported joint selections | Resolver tests and resolved request |
| Artifact integrity | Exact source identity, path/member, expected byte digest | Acquisition record and checksum |
| Circuit structure | Stim parsing and consistency of recorded counts and IDs | Materialization checks |
| Protocol properties | Provider-specific boundary, schedule, basis, or observable checks | Named checks with their assumptions |
| Consumer compatibility | A specified DEM conversion or detector-view operation succeeds | Options, versions, and result |
| Paper correspondence | Evidence links the implementation/selection to a paper | Source citation and audit locator |
| Numerical reproduction | Decoder and experiment reproduce a reported numerical result | Run configuration, samples, metrics, and statistical evidence |

A validation record should name its check and target, identify the relevant tool or implementation version, record the outcome, and retain supporting evidence. Information that has not been established stays explicit rather than being replaced with a passing status.

## Core tests

The local suite should exercise behavior that can fail across providers:

- Unknown recipe and provider IDs, missing fields, duplicate identities, and invalid references.
- Incorrect parameter types, out-of-domain values, and missing required values.
- Exact finite-artifact matching, including unavailable combinations of individually present values.
- Stable resolution of defaults and source identities.
- Source checksum verification and corrupted-cache behavior.
- Stim serialization round trips and metadata consistency.
- Exported lock verification and tamper detection.
- Offline use without unexpected network access.
- Distribution contents and installation outside the source tree.

An integer parameter must be validated as an integer under the declared contract; accepting a Python boolean accidentally is not a valid interpretation of a distance or round count.

## Provider checks

For generators, retain small representative inputs with expected structural properties or reference artifacts. Verify the public-to-upstream parameter mapping, including round units, basis flags, and noise inputs. Include more than one code instance when a provider selects different constructions.

For fixed collections, verify the selected files and their hashes against the pinned source revision. A file's name is evidence for parsing a selection, while the full record and circuit checks establish what is returned.

For detector semantics, verify that each mapping refers to valid IDs in the exact returned circuit. If a provider declares a complete basis map, test its coverage and the relevant boundary detectors. Preserve observable ordering.

## Smoke sampling and DEM conversion

A small sampling check can detect invalid preparation or observable definitions without estimating a useful logical-error rate. Similarly, successful DEM conversion establishes compatibility with the particular conversion options used in that check.

Record decomposition, gauge, and approximation options. A test requiring graphlike errors is a consumer-specific condition and should not become a universal requirement for all QEC circuits.

## Offline and network suites

Run local tests with installed dependencies and controlled fixture data. Keep source-host downloads in an explicit integration suite so that network failures can be distinguished from package regressions.

When a source revision changes, re-run the checks for that source and regenerate its evidence. A documentation-only change does not require re-downloading every upstream archive.

## Release evidence

A release report should state the executed commands, environment versions, tested recipe selections, and results. Report exact coverage rather than inferring that every point in a generator's parameter domain was tested.

The initial source audit records are included:

| Record | Executed coverage |
| --- | --- |
| [Artifact validation](artifact_validation.json) | All 60 indexed fixed selections: parsing, serialization, strict raw DEM construction, sample dimensions, and noiseless sampling |
| [Generator validation](generator_validation.json) | 184 representative cases across the 11 vendored-source recipes, including all three BB constructions |
| [Upstream equivalence](upstream_equivalence.json) | 29 comparisons against pristine source implementations using identical Stim canonical text |
| [Source limitations](source_limitations.json) | Upstream parameter combinations excluded from the catalog's supported domains, with the observed failures |
| [Installed distribution](distribution_validation.json) | Fresh wheel installation: all 12 generators, 58 bundled artifacts, 2 remote artifacts, and 72 offline export replays |
| [Release checks](release_validation.json) | Complete local test suite, deterministic catalog compilation, distribution contents, dependency checks, and documentation examples |

The generator audit covers distance labels 3 and 5, each recipe's minimum round count and 3 rounds, and `p=0` and `p=0.001`; it uses X and Z memory where supported. It establishes those representative cases. The schema additionally permits other documented distances and round counts. Source limitations are enforced by recipe parameter schemas while preserving the upstream circuit algorithms.

These records describe circuit and adapter validation. They do not estimate decoder logical-error rates.

`requirements-validation.txt` records the exact runtime dependency environment
used for this release. To reproduce the installation, run
`python -m pip install -c requirements-validation.txt .`. A portable export also
retains the dependency versions of its own preparation environment.

To check an independently installed wheel, run the source repository's
`tools/check_installed_distribution.py --output checks.json` with that
environment's Python interpreter from outside the checkout. Add `--network` to
include the two remote-only artifacts. The default check uses no source-host
network access.
