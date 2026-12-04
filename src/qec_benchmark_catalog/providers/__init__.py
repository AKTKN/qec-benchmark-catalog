"""Built-in providers are selected from this explicit registry, never by eval."""
from __future__ import annotations

import importlib
from pathlib import Path
from typing import Callable

from .._util import checked_relative, digest_bytes, digest_json, read_json, verify_digest
from ..errors import IntegrityError, ProviderError
from ..models import ProviderOutput

_BUILTINS = {
    "quits_preset": "qec_benchmark_catalog.providers.quits_preset",
    "yarn_preset": "qec_benchmark_catalog.providers.yarn_preset",
    "stim": "qec_benchmark_catalog.providers.stim_builtin",
    "clorco": "qec_benchmark_catalog.providers.clorco",
    "gong": "qec_benchmark_catalog.providers.gong",
    "nvidia": "qec_benchmark_catalog.providers.nvidia",
    "color_code_stim": "qec_benchmark_catalog.providers.color_code_stim",
    "color_code_stim_tri_optimal": "qec_benchmark_catalog.providers.color_code_stim_tri_optimal",
}
_REGISTERED: dict[str, tuple[Callable, str]] = {}
_VENDOR_ROOT = Path(__file__).resolve().parents[1] / "_vendor"
_VENDOR_NAMES = {"clorco": "chromobius", "gong": "gong", "nvidia": "nvidia",
                 "color_code_stim": "color_code_stim",
                 "color_code_stim_tri_optimal": "color_code_stim"}


def _verified_vendor_identity(name: str) -> dict | None:
    """Verify pinned implementation bytes before looking up an instance cache."""
    if name not in _VENDOR_NAMES:
        return None
    try:
        entries = read_json(_VENDOR_ROOT / "UPSTREAM.json")
        matches = [entry for entry in entries if entry["name"] == _VENDOR_NAMES[name]]
        if len(matches) != 1:
            raise IntegrityError(f"Missing or ambiguous vendored-source ledger for {name}")
        entry = matches[0]
        for record in entry["files"]:
            path = checked_relative(_VENDOR_ROOT, record["path"])
            verify_digest(path.read_bytes(), record["vendored_sha256"], record["path"])
        license_path = checked_relative(_VENDOR_ROOT, entry["license_path"])
        verify_digest(license_path.read_bytes(), entry["license_sha256"], entry["license_path"])
        for notice in entry["notices"]:
            path = checked_relative(_VENDOR_ROOT, notice["path"])
            verify_digest(path.read_bytes(), notice["sha256"], notice["path"])
        added = {path: digest_bytes(checked_relative(_VENDOR_ROOT, path).read_bytes())
                 for path in entry["catalog_added_files"]}
        known = {record["path"] for record in entry["files"]} | set(added)
        actual = {path.relative_to(_VENDOR_ROOT).as_posix()
                  for path in (_VENDOR_ROOT / entry["name"]).rglob("*.py")}
        if not actual <= known:
            raise IntegrityError(f"Unrecorded vendored implementation files for {name}")
        return {"source": entry, "catalog_added_sha256": added,
                "namespace_init_sha256": digest_bytes((_VENDOR_ROOT / "__init__.py").read_bytes())}
    except (OSError, KeyError, TypeError) as exc:
        raise IntegrityError(f"Invalid vendored-source installation for {name}: {exc}") from exc


def register_provider(name: str, build: Callable[[dict, dict], ProviderOutput], *,
                      version: str) -> None:
    """Register an explicitly installed callable, with its immutable version.

    Registration is performed by caller code, not by catalog JSON. Built-in
    provider names cannot be replaced.
    """
    if name in _BUILTINS or name in _REGISTERED:
        raise ProviderError(f"Provider name is already registered: {name}")
    if not name or not version or not callable(build):
        raise ProviderError("A provider needs a name, callable, and nonempty version")
    _REGISTERED[name] = (build, version)


def get_provider(name: str) -> tuple[Callable, str]:
    if name in _REGISTERED:
        return _REGISTERED[name]
    if name not in _BUILTINS:
        raise ProviderError(f"Unknown provider {name!r}; register it explicitly before loading")
    vendor = _verified_vendor_identity(name)
    try:
        module = importlib.import_module(_BUILTINS[name])
    except ImportError as exc:
        raise ProviderError(f"Cannot import provider {name!r}: {exc}") from exc
    code_hash = digest_bytes(Path(module.__file__).read_bytes())
    identity = digest_json({"adapter_sha256": code_hash, "vendored_source": vendor})
    return module.build, f"sha256:{identity}"
