"""Public result types. Metadata access returns independent JSON values."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import stim

from ._util import atomic_write, digest_bytes, json_bytes, verify_digest
from .errors import IntegrityError


class JsonRecord:
    """Read-only record interface with lossless JSON export.

    Returned nested objects are copies. This prevents caller edits from changing a
    catalog snapshot or the provenance retained by a CircuitBundle.
    """

    def __init__(self, data: Mapping[str, Any]):
        self._data = deepcopy(dict(data))

    def to_dict(self) -> dict[str, Any]:
        return deepcopy(self._data)

    def __getitem__(self, key: str) -> Any:
        return deepcopy(self._data[key])

    def __getattr__(self, key: str) -> Any:
        if key.startswith("_"):
            raise AttributeError(key)
        try:
            return deepcopy(self._data[key])
        except KeyError as exc:
            raise AttributeError(key) from exc

    def __repr__(self) -> str:
        label = self._data.get("id", self._data.get("request_id", ""))
        return f"{type(self).__name__}({label!r})"


class RecipeInfo(JsonRecord):
    """A source-qualified recipe and its declared supported parameters."""


class ResolvedRequest(JsonRecord):
    """A validated request with pinned source, provider, and catalog identities."""


class CircuitMetadata(JsonRecord):
    """Versioned scientific metadata, provenance, and validation evidence."""


@dataclass
class ProviderOutput:
    circuit: stim.Circuit
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class CircuitBundle:
    """A Stim circuit and its metadata, independent of any benchmark runtime.

    Stim circuits are mutable. ``export`` detects changes made after loading;
    consumers that transform a circuit must record a new derived artifact.
    """

    circuit: stim.Circuit
    metadata: CircuitMetadata
    lock: dict[str, Any] = field(repr=False)
    source_bytes: bytes | None = field(default=None, repr=False)

    def export(self, directory: str | Path) -> Path:
        """Export portable ``circuit.stim``, ``metadata.json`` and ``lock.json``.

        Returns the lock path. Existing files may only be reused byte-for-byte;
        conflicting scientific records are never silently overwritten.
        """
        directory = Path(directory)
        circuit_data = str(self.circuit).encode("utf-8")
        verify_digest(circuit_data, self.metadata.provenance["circuit_sha256"], "circuit")
        if self.source_bytes is not None:
            expected_source = self.metadata.provenance.get("source_sha256")
            if expected_source is None:
                raise IntegrityError("Unexpected source bytes without a recorded source hash")
            verify_digest(self.source_bytes, expected_source, "original source")
        metadata_data = json_bytes(self.metadata.to_dict())
        lock = deepcopy(self.lock)
        lock.update(circuit_file="circuit.stim", metadata_file="metadata.json",
                    metadata_sha256=digest_bytes(metadata_data))
        payloads = {"circuit.stim": circuit_data, "metadata.json": metadata_data}
        if self.source_bytes is not None:
            payloads["source.stim"] = self.source_bytes
        # Publish the lock last so its presence marks a complete portable bundle.
        payloads["lock.json"] = json_bytes(lock)
        for name, data in payloads.items():
            destination = directory / name
            if destination.exists() and destination.read_bytes() != data:
                raise IntegrityError(f"Export would overwrite different content: {destination}")
        for name, data in payloads.items():
            if not (directory / name).exists():
                atomic_write(directory / name, data)
        return directory / "lock.json"


class DemOnlyWarning(UserWarning):
    """Published data provide a detector error model, not a physical circuit."""


@dataclass
class DemBundle:
    """A published Stim DetectorErrorModel; intentionally no circuit attribute."""

    dem: stim.DetectorErrorModel
    metadata: CircuitMetadata
    lock: dict[str, Any] = field(repr=False)
    source_bytes: bytes | None = field(default=None, repr=False)

    def export(self, directory: str | Path) -> Path:
        directory = Path(directory)
        dem_data = str(self.dem).encode("utf-8")
        verify_digest(dem_data, self.metadata.provenance["dem_sha256"], "DEM")
        meta_data = json_bytes(self.metadata.to_dict())
        lock = deepcopy(self.lock)
        lock.update(dem_file="model.dem", metadata_file="metadata.json",
                    metadata_sha256=digest_bytes(meta_data))
        payloads = {"model.dem": dem_data, "metadata.json": meta_data}
        if self.source_bytes is not None:
            verify_digest(self.source_bytes, self.metadata.provenance["source_sha256"], "original source")
            payloads["source.dem"] = self.source_bytes
        payloads["lock.json"] = json_bytes(lock)
        for name, data in payloads.items():
            destination = directory / name
            if destination.exists() and destination.read_bytes() != data:
                raise IntegrityError(f"Export would overwrite different content: {destination}")
        for name, data in payloads.items():
            if not (directory / name).exists():
                atomic_write(directory / name, data)
        return directory / "lock.json"
