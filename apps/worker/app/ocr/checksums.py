"""
Deterministic checksums for the OCR pipeline — canonical JSON and SHA-256
come from app/checksums.py, shared with every other pipeline.
"""
from __future__ import annotations

from app.checksums import canonical_json_bytes, compute_json_checksum, sha256_hex

__all__ = [
    "canonical_artifact_bytes",
    "compute_artifact_checksum",
    "compute_image_checksum",
    "compute_text_checksum",
]


def compute_image_checksum(image_bytes: bytes) -> str:
    return sha256_hex(image_bytes)


def compute_text_checksum(normalized_text: str) -> str:
    return sha256_hex(normalized_text.encode("utf-8"))


def compute_artifact_checksum(artifact: dict) -> str:
    return compute_json_checksum(artifact)


def canonical_artifact_bytes(artifact: dict) -> bytes:
    return canonical_json_bytes(artifact)
