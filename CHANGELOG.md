# Changelog

## Unreleased

- Reuse verified prepared instances before acquiring generator inputs.
- Report the payload kind and digest when exporting a circuit or DEM through the CLI.
- Add `color/666/color-code-stim-tri-optimal` with the pinned Lee space-multiplexed schedule and Chromobius detector basis and color annotations.

## 0.0.1 — rebuilt distribution

- Expand to 19 sources and 93 recipes, including source-qualified HGP, LP, GB and Mitten presets.
- Add DEM-only result types, companion paper-data access, and verified source prefetch.
- Schema 0.2.0; preserve 0.1.0 portable lock reading.
- Preserve resolved provider noise parameters.
- See `docs/reconstruction.md` for recovery differences and verification scope.

## 0.0.0 — 2026-12-03

Initial source-aware circuit catalog for Tier S quantum-memory benchmarks.

- Common discovery, description, resolution, and loading API for generated and fixed Stim circuits.
- Separate recipe identities for source and protocol variants.
- Machine-readable scientific metadata, pinned source provenance, and artifact digests.
- Local preparation cache and portable circuit/metadata/lock exports.
- Surface, 6.6.6 color, and bivariate bicycle coverage through 12 generator recipes and 11 fixed-artifact recipes, plus 2 reference-only records.
- 60 fixed selections, including 58 bundled circuits and 2 remotely retrieved BeamSearch circuits.
- English user, contributor, and AI-agent documentation, with an editable workflow diagram.

The API and schema are experimental in this initial release. See the installed catalog for the exact executable inventory and the validation report for the checks performed.
