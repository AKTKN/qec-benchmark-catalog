# Instructions for coding agents

## Read first

Read `README.md`, `docs/agent_context.md`, and the documentation relevant to the requested change. The authoritative runnable inventory is the bundled catalog and its schema. Verify implementation status in code and tests instead of treating a planning document as an implemented API.

## Scope

This repository supplies source-aware Stim circuits, published DEMs, and paper data. It covers rotated surface, color, BB, HGP/SHYPS, LP, GB, and Mitten memory benchmarks. Keep source variants separately identifiable. Named presets fix scientific conditions internally; do not add unnecessary user-facing controls. DEM-only data must never be converted into a fictitious physical circuit.

Sampling, decoding, scheduling, and benchmark result storage belong to consumers such as `qec-decoder-sim`. Keep integrations at the circuit-preparation boundary. User instructions define the current task scope.

## Development commands

```bash
python -m pip install -e '.[dev]'
python -m pytest
python -m build
```

Use focused tests during implementation. Run the offline suite and verify distribution contents before delivering a release. Inspect test configuration for explicit network integration markers; do not make ordinary unit tests depend on live upstream services. For documentation-only changes, validate affected links and executable examples as appropriate.

## Code and data conventions

- Keep the public API small: discovery, description, exact resolution, materialization, export, and lock loading.
- Validate parameter types, domains, and joint fixed selections. Reject unsupported inputs rather than silently changing conditions.
- Pin upstream implementations and data. Preserve licenses and notices for copied material.
- Keep source-specific module names, file patterns, and argument conversions inside providers or ingestion code.
- Record defaults, transformations, source revisions, dependency versions, and both source and output digests.
- Preserve detector and observable ordering. Supply semantic maps only when established by source-specific evidence.
- Distinguish data qubits from ancillas and code distance from circuit fault distance.
- Keep network retrieval outside worker/shot loops. Support preparation followed by offline consumption.
- Treat exported metadata and circuit bytes as one verified bundle. Do not trust a changed file solely because its pathname matches a cache key.
- Keep reference-only records explicit; no placeholder circuit may stand in for an unavailable source.

## Verification and reporting

Write tests for real behavioral risks, especially parameter mapping, source integrity, round conventions, detector semantics, offline behavior, and export verification. A parsing test does not establish paper reproduction or a fault-distance claim.

State what changed, why, which commands were run, and the exact tested selections. Keep the README, API reference, source inventory, third-party notices, and changelog consistent with the implementation.

Do not publish packages or modify upstream repositories as a side effect of local development. Prepare reviewable changes and release artifacts within the user's requested scope.
