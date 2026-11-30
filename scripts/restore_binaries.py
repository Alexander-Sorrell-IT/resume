#!/usr/bin/env python3
"""Decode artifacts/binaries.tar.b64* into the repository root."""
from __future__ import annotations

import base64
import io
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "artifacts"


def main() -> int:
    parts = sorted(ART.glob("binaries.tar.b64*"))
    if not parts:
        print(f"restore_binaries: no chunks in {ART}", file=sys.stderr)
        return 1
    b64 = "".join(p.read_text().replace("\n", "").replace("\r", "") for p in parts)
    raw = base64.b64decode(b64, validate=False)
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r") as tar:
        # Python 3.11: filter is 3.12+; CI is 3.11
        tar.extractall(ROOT)
        names = tar.getnames()
    print(f"restore_binaries: extracted {len(names)} files from {len(parts)} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
