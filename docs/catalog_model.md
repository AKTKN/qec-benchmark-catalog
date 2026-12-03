# Catalog model and scientific identity

The catalog supplies quantum-memory circuits for decoder benchmarks. Its unit of consumption is one fully specified Stim circuit together with metadata. A code family is a discovery label; a recipe identifies a particular source and construction procedure.

The initial scope is fixed-layout CSS rotated surface memory, triangular 6.6.6 color memory with superdense or middle-out extraction, and the selected bivariate bicycle instances with 72, 144, and 288 data qubits. Source variants remain separate even when they share a code family or a nominal distance.

## Entities

| Entity | Meaning |
| --- | --- |
| Source | A generator implementation, repository data collection, or immutable dataset release. |
| Recipe | A versioned rule for generating a circuit or selecting a published artifact. |
| Parameter selection | All values needed to identify one supported experiment within a recipe. |
| Circuit instance | A resolved recipe and parameter selection, with its source identity fixed. |
| Artifact | The exact bytes of a circuit file or a source archive member. |
| Reference | A paper or software/data record linked to a source, protocol, or instance. |

Multiple recipes may describe the same nominal code while using different schedules, noise placement, basis conventions, or boundaries. Keep those choices explicit instead of merging them under the family name.

## Generated and fixed recipes

A generated recipe declares a parameter domain and maps an accepted selection to a pinned implementation. Examples include choosing a surface-code distance or one of the supported BB constructions. A fixed-artifact recipe declares a finite set of available selections and maps each selection to one exact file.

A fixed collection's available values are a set of **joint selections**. A distance, basis, round count, and noise probability that each occur somewhere in a collection do not imply that their Cartesian product is available. A request must match a published instance exactly.

Published circuits are returned with their original physical operations and annotations. Changing noise, adding rounds, compiling gates, or projecting detectors creates a derived circuit and requires recorded transformation provenance.

## Parameter meanings

### Code parameters

`n` means data qubits when describing an `[[n, k, d]]` code. Ancilla counts, total active qubits, and Stim's qubit-index allocation are separate quantities. The number of tracked Stim observables is also separate from the code's `k`.

A BB instance is associated with a specific construction, including the source's polynomial and indexing conventions. Its `[[n, k, d]]` label alone is not a construction identifier. A quoted code distance is recorded with its evidence; it is distinct from a circuit-level fault distance.

### Rounds and boundaries

Each recipe defines its round unit and how the public round count maps to the upstream argument. In particular, a middle-out implementation may count alternating extraction steps rather than complete X/Z extraction cycles. Preserve both meanings in metadata when converting between them.

Initialization, the first detector boundary, the final extraction cycle, and final destructive readout belong to the protocol. A noiseless final readout and a noisy final readout are different experiments.

### Noise

A noise label selects a source-specific definition. `uniform` and `si1000` alone do not determine every insertion location, idle channel, or boundary probability. Metadata must identify the source implementation and the resolved inputs that define those choices.

For the Stim surface recipe, the common parameter `p` maps to all four of `after_clifford_depolarization`, `before_round_data_depolarization`, `before_measure_flip_probability`, and `after_reset_flip_probability`. This mapping belongs to that recipe.

### Detector and observable semantics

Detector IDs and observable IDs refer to the returned circuit's order. Source-specific coordinate conventions are preserved. A basis, color, check, or round label is supplied only when the provider can establish that mapping.

A consumer can use the full circuit without a detector-basis map. Constructing a basis-specific decoder view additionally requires a valid map. A mapping capability must not be inferred merely from the number of coordinates.

## Identity and versions

Keep the schema version, catalog snapshot, recipe revision, source revision, provider implementation, and circuit digest as separate identifiers. Each answers a different question:

- Can this reader interpret the record?
- Which catalog records and defaults were selected?
- Which scientific recipe was resolved?
- Which upstream bytes and adapter produced the result?
- Which circuit bytes were actually consumed?

An upstream branch name is useful for discovery. A resolved scientific record uses a fixed revision or an immutable released artifact. New citations can update catalog documentation without implying a change to circuit bytes.

## Package boundary

The package resolves and materializes circuits. A simulator constructs decoder-specific views and DEMs, samples shots, executes decoders, and stores outcomes. Keep CPU budgets, batch sizes, stopping rules, decoder settings, and per-shot metadata outside the circuit recipe.
