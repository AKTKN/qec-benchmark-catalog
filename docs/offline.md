# Cache, offline use, and cluster preparation

The catalog is resolved during experiment preparation. A worker's shot loop should consume the already prepared circuit.

## Prepare on a connected machine

```python
import qec_benchmark_catalog as qbc

catalog = qbc.Catalog.open(cache_dir=".qec-cache")
bundle = catalog.load(
    "surface/rotated/stim-uniform",
    distance=7,
    rounds=7,
    memory_basis="Z",
    p=0.001,
)
bundle.export("prepared/surface-d7")
```

A fixed-artifact request can be prepared in the same way. The acquisition code verifies its expected source checksum before exposing the result.

## Transfer a prepared result

Copy the complete exported directory to the destination, then load its lock:

```python
catalog = qbc.Catalog.open(offline=True)
bundle = catalog.load_lock("prepared/surface-d7/lock.json")
```

The exported bundle is the portable benchmark input. A cache is a reusable implementation detail and can be regenerated from sources or exports. Retain prepared inputs with durable experiment records when exact circuit bytes must remain available.

## Offline behavior

`offline=True` prevents network retrieval. A request succeeds when it can be satisfied by an installed local generator, a bundled artifact, an intact cached result, or a complete exported bundle. Missing external bytes produce an explicit failure; the loader does not switch source variants.

Keep `offline=True` in routine CI tests that should prove local behavior independently of source-host availability. Network acquisition tests should be an explicit separate job.

## Cache identities

Preparation cache keys depend on a fully resolved request. The output circuit has its own byte digest. Preserve these identities separately: a request describes how the circuit was obtained, while a circuit digest identifies the delivered representation.

Set the cache explicitly with `Catalog.open(cache_dir=...)`, or set `QEC_BENCHMARK_CATALOG_CACHE`. The default directory is `~/.cache/qec-benchmark-catalog`. The resolved request includes the snapshot and generation environment, so changing either can create a separate cache entry even if the circuit bytes are unchanged.

Successful cache reuse requires verification of the stored result. A corrupted cache entry must not be returned as a valid circuit. Parallel preparation should use the implementation's atomic-write behavior rather than editing cache contents directly.

## Archives

An artifact may reside inside a released archive. Its provenance includes both the archive identity and the member path. Selecting a member describes the desired data; it does not necessarily imply that the remote host supports downloading only that member. Use the provider's documented acquisition strategy and preserve its checksum evidence.

## Shared HPC filesystems

Prepare a finite set of circuits before launching workers. Give each physical condition one exported bundle or a reference to a shared prepared object. Avoid source downloads, generator invocations, and per-shot files inside the simulation loop. Node-local scratch and a durable experiment directory can be managed by the consuming simulator.

## Preparing new presets

Use `qec-catalog prefetch --source SOURCE` or `--recipe RECIPE` with a persistent cache. It fetches and verifies source bytes, including generator inputs. QUITS also requires `pip install '.[quits]'` before offline execution. `prefetch` does not run a circuit generator or claim that its output passes scientific validation.
