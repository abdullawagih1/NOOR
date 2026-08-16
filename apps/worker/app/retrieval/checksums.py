"""
Deterministic checksums for the retrieval-evaluation artifact — canonical
JSON and SHA-256 come from app/checksums.py, shared with every other
pipeline.
"""
from __future__ import annotations

from app.checksums import canonical_json_bytes, compute_json_checksum

__all__ = ["canonical_bytes", "compute_artifact_checksum"]


def compute_artifact_checksum(artifact: dict) -> str:
    return compute_json_checksum(artifact)


def canonical_bytes(value: dict) -> bytes:
    return canonical_json_bytes(value)
