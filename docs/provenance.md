# Provenance and citation policy

Provenance records how a concrete circuit was obtained. It connects the selected catalog entry to source bytes, generation parameters, transformations, and the returned artifact.

## Source records

Record the upstream repository or dataset URL, exact source revision or release, source paths or archive members, and applicable licenses. For vendored code, retain upstream notices and identify the source snapshot plus the modifications made by this project.

An observed repository revision is an implementation snapshot. Calling it a paper-specific revision requires evidence linking that revision to the paper. A paper's citation of a code construction or decoder does not establish its use of a particular circuit generator.

For a published `.stim` collection, the immediate artifact provider can be known while the original generator remains unidentified. Preserve the verified artifact provenance without assigning an unverified generator ancestry.

## Materialization records

The resolved record should retain:

- The catalog and recipe identities and all resolved parameters, including defaults.
- The source revision and exact file or generator entry point.
- The provider and relevant dependency versions.
- Every physical or annotation transformation applied by this package.
- The source-byte digest and the digest of the returned circuit representation.
- The validation checks actually performed on that result.

The digest of the original downloaded file and the digest of a reserialized Stim circuit answer different questions. Comments, whitespace, or serialization changes can alter the bytes while leaving a parsed circuit unchanged. Hashes establish equality of the specified byte representation; scientific equivalence requires the appropriate circuit comparison.

For a built-in vendored provider, resolution verifies implementation files,
licenses and notices against `_vendor/UPSTREAM.json` before accepting a prepared
cache entry. Its provider-version digest combines the adapter code with the
relevant source ledger and private package initializers. A changed implementation
therefore cannot silently reuse an instance identified by the previous provider.

## References have roles

Keep the relationship to a reference explicit. Typical relationships are:

| Relationship | Evidence needed |
| --- | --- |
| Defines the code | A construction definition in a paper or implementation. |
| Defines the extraction protocol | An explicit schedule or protocol description. |
| Provides the implementation or artifact | A linked repository, release, or dataset. |
| Uses the circuit in a benchmark | An identified numerical experiment and its circuit source. |
| Reproduces a reported result | Matching experimental conditions, decoder settings, metrics, and numerical evidence. |

The initial source inventory is based on the project's circuit-source audit. The runnable catalog preserves the relevant source and reference information; adoption-frequency rankings are not part of the loader contract.

## Citing a benchmark

When publishing a benchmark, retain the resolved metadata with the result. Cite the catalog version, the applicable upstream code/protocol papers, and the actual source software or dataset. Include the circuit digest and the resolved parameters in the machine-readable experiment record.

Use `CITATION.cff` for the catalog software citation. The per-recipe references identify the additional work that supports a particular circuit. A catalog citation does not replace those source citations.

## Redistribution

The catalog's own code and documents use the repository license. Third-party code and circuits retain their applicable upstream terms. Keep source notices and attribution with redistributed material. A recipe may refer to an external artifact without bundling its bytes; its record must identify that delivery mode.
