"""
Canonical serialization and hashing shared by every pipeline's checksum
module (pdf_extraction, ocr, chunking, retrieval, embedding).

Canonical JSON means sorted keys, compact separators, UTF-8, and
`ensure_ascii=False` — so Arabic/Unicode text hashes over its real
characters rather than `\\uXXXX` escapes, and the same logical content
always produces the same bytes independent of dict insertion order or
platform. Each pipeline previously repeated this exact serialization; it
lives here once so the determinism contract (ADR 0010) has a single
definition.

Never included in a checksum: processing timestamps, Worker identity,
attempt id, or any other value that varies between two runs of the *same*
source over the *same* versions.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json_bytes(value: Any) -> bytes:
    """The canonical JSON serialization used for every artifact/manifest hash."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_text_checksum(text: str) -> str:
    """SHA-256 of UTF-8 encoded text (never a canonical-JSON wrapping of it)."""
    return sha256_hex(text.encode("utf-8"))


def compute_json_checksum(value: Any) -> str:
    """SHA-256 over the canonical JSON serialization of `value`."""
    return sha256_hex(canonical_json_bytes(value))
