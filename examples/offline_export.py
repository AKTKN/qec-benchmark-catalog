"""Demonstrate an offline, integrity-checked replay of an exported circuit."""

import tempfile
from pathlib import Path

import qec_benchmark_catalog as qbc


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="qec-catalog-example-") as tmp:
        root = Path(tmp)
        catalog = qbc.Catalog.open(cache_dir=root / "cache", offline=True)
        original = catalog.load(
            "surface/rotated/stim-uniform",
            distance=5,
            rounds=5,
            memory_basis="Z",
            p=0.001,
        )
        original.export(root / "prepared")
        restored = qbc.Catalog.open(offline=True).load_lock(root / "prepared/lock.json")
        assert restored.circuit == original.circuit
        assert restored.metadata.to_dict() == original.metadata.to_dict()
        print("Exported circuit and metadata reopened successfully in offline mode.")


if __name__ == "__main__":
    main()
