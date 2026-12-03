"""Pinned downloads and byte-addressed cache, with optional ZIP range access."""
from __future__ import annotations

import hashlib
import struct
import re
import urllib.error
import urllib.request
import zlib
from pathlib import Path

from ._util import atomic_write, checked_relative, verify_digest
from .errors import IntegrityError, OfflineError, SourceUnavailableError

MAX_ARTIFACT_BYTES = 64 * 1024 * 1024


def _http_bytes(url: str, *, headers: dict | None = None, limit: int = MAX_ARTIFACT_BYTES,
                require_range: bool = False) -> bytes:
    if not url.startswith("https://"):
        raise SourceUnavailableError("Remote artifact locators must use HTTPS")
    request = urllib.request.Request(url, headers={"User-Agent": "qec-benchmark-catalog/0.0.1",
                                                   **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            if require_range and response.status != 206:
                raise SourceUnavailableError("Source does not honor byte ranges; use bundled bytes")
            if require_range:
                expected_range = (headers or {}).get("Range", "").removeprefix("bytes=")
                match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+|\*)", response.headers.get("Content-Range", ""))
                if match is None or f"{match[1]}-{match[2]}" != expected_range:
                    raise IntegrityError("HTTP Content-Range differs from the requested byte range")
            data = response.read(limit + 1)
    except (urllib.error.URLError, OSError) as exc:
        raise SourceUnavailableError(f"Cannot retrieve pinned artifact {url}: {exc}") from exc
    if len(data) > limit:
        raise IntegrityError(f"Artifact exceeds the expected {limit}-byte length")
    return data


def _zip_member(locator: dict) -> bytes:
    """Fetch one indexed ZIP member without downloading its complete archive."""
    archive = locator["archive"]
    offset = int(archive["header_offset"])
    size = int(archive["compressed_size"])
    if offset < 0 or size < 0 or size > MAX_ARTIFACT_BYTES:
        raise IntegrityError("Invalid archive member size/offset")
    # First retrieve the local header, then its exact name/extra/payload range.
    prefix = _http_bytes(locator["url"], headers={"Range": f"bytes={offset}-{offset + 29}"},
                         limit=30, require_range=True)
    if len(prefix) != 30 or prefix[:4] != b"PK\x03\x04":
        raise IntegrityError("Invalid ZIP local header")
    fields = struct.unpack("<IHHHHHIIIHH", prefix)
    flags, compression, name_len, extra_len = fields[2], fields[3], fields[-2], fields[-1]
    if flags & 1:
        raise IntegrityError("Encrypted ZIP members are unsupported")
    length = name_len + extra_len + size
    payload = _http_bytes(locator["url"],
        headers={"Range": f"bytes={offset + 30}-{offset + 29 + length}"},
        limit=length, require_range=True)
    member = payload[:name_len].decode("utf-8" if flags & 0x800 else "cp437")
    if member != archive["member"]:
        raise IntegrityError("ZIP member path differs from the pinned manifest")
    compressed = payload[name_len + extra_len:]
    if len(compressed) != size:
        raise IntegrityError("Truncated ZIP member")
    if compression == 0:
        data = compressed
    elif compression == 8:
        decoder = zlib.decompressobj(-15)
        data = decoder.decompress(compressed, MAX_ARTIFACT_BYTES + 1)
        if not decoder.eof or len(data) > MAX_ARTIFACT_BYTES:
            raise IntegrityError("Invalid or excessive ZIP member expansion")
    else:
        raise IntegrityError(f"Unsupported ZIP compression method: {compression}")
    if "crc32" in archive and zlib.crc32(data) != int(archive["crc32"]):
        raise IntegrityError("ZIP member CRC32 mismatch")
    return data


def verify_source_bytes(data: bytes, artifact: dict) -> None:
    """Check all pinned digests and byte length before accepting source bytes."""
    if artifact.get("sha256"):
        verify_digest(data, artifact["sha256"], artifact["id"])
    if artifact.get("source_blob_sha1"):
        header = f"blob {len(data)}\0".encode("ascii")
        actual = hashlib.sha1(header + data).hexdigest()
        if actual != artifact["source_blob_sha1"]:
            raise IntegrityError(f"Git blob SHA1 mismatch for {artifact['id']}")
    if not (artifact.get("sha256") or artifact.get("source_blob_sha1")):
        raise IntegrityError("Artifact has no pinned digest")
    if len(data) != artifact["size_bytes"]:
        raise IntegrityError(f"Byte length mismatch for {artifact['id']}")


def source_cache_path(artifact: dict, cache_dir: Path) -> Path:
    # Preserve 0.0.0 cache names for Stim files.
    key = artifact.get("sha256") or ("git-" + artifact.get("source_blob_sha1", ""))
    if not re.fullmatch(r"(?:[a-f0-9]{64}|git-[a-f0-9]{40})", key):
        raise IntegrityError("Invalid source digest")
    fmt = artifact.get("format", "stim")
    if fmt not in ("stim", "dem", "matrix", "schedule", "csv", "npz"):
        raise IntegrityError("Unsupported source format")
    return cache_dir / "sources" / f"{key}.{fmt}"


def obtain_artifact(artifact: dict, *, data_root: Path, cache_dir: Path,
                    offline: bool) -> tuple[bytes, str]:
    cached = source_cache_path(artifact, cache_dir)
    bundled = artifact.get("bundled_path")
    locations = [(cached, "cache")]
    if bundled:
        locations.append((checked_relative(data_root, bundled), "bundled"))
    for path, origin in locations:
        if path.is_file():
            data = path.read_bytes()
            verify_source_bytes(data, artifact)
            return data, origin
    if offline:
        raise OfflineError(f"Artifact {artifact['id']} is not bundled or cached; run prefetch online first")
    locator = artifact["locator"]
    data = _zip_member(locator) if locator.get("archive") else _http_bytes(locator["url"], limit=artifact["size_bytes"])
    verify_source_bytes(data, artifact)
    atomic_write(cached, data)
    return data, "downloaded"
