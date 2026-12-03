# Examples

Run these scripts after installing the package from the repository root.

| Script | Purpose | Network |
| --- | --- | --- |
| `quickstart.py` | Generate and export the Stim surface baseline | Local after dependencies are installed |
| `published_artifact.py` | Load one exact published-artifact selection | Default PyMatching selection is bundled; another selected source may require retrieval |
| `offline_export.py` | Export and reopen a complete bundle offline | Local |
| `simulator_input.py` | Consume a circuit with Stim DEM construction and smoke sampling | Local |
| `custom_provider.py` | Register a callable and use an external JSON snapshot | Local |

The examples use small circuits. They demonstrate access and interoperability rather than estimate logical error rates.

```bash
python examples/quickstart.py --output prepared/surface-d7
python examples/published_artifact.py --offline
python examples/offline_export.py
python examples/simulator_input.py
python examples/custom_provider.py
```

For a study, pin the catalog snapshot and explicitly record the chosen source recipe. The published-artifact example selects the first exact parameter combination in the named recipe; use `--index` to choose another available combination.
