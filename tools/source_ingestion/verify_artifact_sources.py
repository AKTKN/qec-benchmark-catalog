#!/usr/bin/env python3
"""Re-fetch pinned source artifacts and check their bytes.

This maintainer utility consumes the source-ingestion manifest exported with the
repository. It never changes circuit instructions or infers new variants. Large
ZIP files can be read using verified HTTP byte ranges for a known member. Run
with --help for the manifest and output arguments.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import struct
import urllib.request
import zlib


def retrieve(url: str, *, start: int | None = None, end: int | None = None) -> bytes:
    headers = {"User-Agent": "qec-benchmark-catalog/0.0.0 source-verifier"}
    if start is not None:
        headers["Range"] = f"bytes={start}-{end}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        if start is not None:
            expected = f"bytes {start}-{end}/"
            if response.status != 206 or not response.headers.get("Content-Range", "").startswith(expected):
                raise ValueError(f"Server did not honor exact range for {url}")
        data = response.read()
    if start is not None and len(data) != end - start + 1:
        raise ValueError("Incorrect HTTP range length")
    return data


def fetch_archive_member(locator: dict) -> bytes:
    """Fetch one pinned ZIP member without downloading the whole archive.

    Byte ranges are an optimization, not the integrity identity. The caller must
    validate the extracted member's independent SHA256 against its manifest.
    """
    offset = locator["header_offset"]
    header = retrieve(locator["url"], start=offset, end=offset + 29)
    signature, version, flags, method, mtime, mdate, crc, compressed, size, nname, nextra = struct.unpack("<4s5H3I2H", header)
    if signature != b"PK\x03\x04" or flags & 1:
        raise ValueError("Unsupported ZIP local header")
    if method != locator["compression_method"] or method not in (0, 8):
        raise ValueError("Unexpected ZIP compression method")
    length = nname + nextra + locator["compressed_size"]
    chunk = retrieve(locator["url"], start=offset + 30, end=offset + 29 + length)
    name = chunk[:nname].decode("utf-8" if flags & 2048 else "cp437")
    if name != locator["member"]:
        raise ValueError(f"Archive member mismatch: {name}")
    payload = chunk[nname + nextra:]
    result = zlib.decompress(payload, -15) if method == 8 else payload
    if len(result) != locator["size_bytes"]:
        raise ValueError("Extracted archive member size mismatch")
    if not flags & 8 and zlib.crc32(result) != crc:
        raise ValueError("Archive member CRC32 mismatch")
    return result


def fetch_one(artifact: dict, output: Path) -> dict:
    locator = artifact["locator"]
    data = fetch_archive_member(locator) if locator["kind"] == "zip_member" else retrieve(locator["url"])
    digest = hashlib.sha256(data).hexdigest()
    if digest != artifact["sha256"] or len(data) != artifact["size_bytes"]:
        raise ValueError(f"Integrity mismatch: {artifact['id']}")
    output.mkdir(parents=True, exist_ok=True)
    (output / f"{artifact['id']}.stim").write_bytes(data)
    return {"id": artifact["id"], "sha256": digest, "size_bytes": len(data), "status": "pass"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="JSON with recipes[*].artifacts[*]")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", action="append", default=[], help="Restrict to a source ID")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    items = [a for r in manifest["recipes"] for a in r["artifacts"] if not args.source or r["source_id"] in args.source]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        checks = list(pool.map(lambda a: fetch_one(a, args.output), items))
    print(json.dumps({"checked": len(checks), "results": checks}, indent=2))


if __name__ == "__main__":
    main()
