"""
Deterministic checksums for the chunking pipeline — canonical JSON and
SHA-256 come from app/checksums.py, shared with every other pipeline.
"""
from __future__ import annotations

from app.checksums import canonical_json_bytes, compute_json_checksum, compute_text_checksum

__all__ = [
    "canonical_bytes",
    "compute_artifact_checksum",
    "compute_manifest_checksum",
    "compute_text_checksum",
]


def compute_manifest_checksum(manifest: dict) -> str:
    return compute_json_checksum(manifest)


def compute_artifact_checksum(artifact: dict) -> str:
    return compute_json_checksum(artifact)


def canonical_bytes(value: dict) -> bytes:
    return canonical_json_bytes(value)
