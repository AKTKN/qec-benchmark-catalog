# Vendored source policy

This directory contains pinned, licensed circuit-generation subsets. `UPSTREAM.json`
records the exact repository revision, original path, source SHA256, packaged SHA256,
and each modification. Original copyright headers, license texts, and upstream
NOTICE files are retained. Modified files carry a catalog modification notice.

The Chromobius `gen`/`clorco` imports and NVIDIA `qec` imports are relocated into this
private namespace. Their circuit-generation algorithms are unchanged. Empty package
initializers are catalog-authored. Chromobius includes its Python helpers because
its core imports share them; this does not expose additional recipes publicly.

For color-code-stim, the provider calls the original `TannerGraphBuilder` followed
by `CircuitBuilder` with the same explicit triangular-superdense arguments used by
`ColorCode.__init__`. Decoder, visualization, and simulation facade modules are not
included. The source `cultivation` helper is retained only because CircuitBuilder
imports it; cultivation is not an exposed catalog recipe and its data assets are
not bundled.

Gong's `css_code.D` helper is not used as a verified quantum distance. Catalog
distance labels come from the named published BB constructions.

Do not edit vendored physics or silently update a revision. A source update needs
a new recipe revision, refreshed hashes, and source-specific circuit regression
evidence. The Blue generator is not vendored because its inspected repository did
not contain a license; it is documented separately as a reference-only source.
