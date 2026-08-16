"""
Deterministic checksums (mission §18, §12). Both the per-page checksum and
the whole-artifact checksum are computed over the canonical JSON
serialization defined in app/checksums.py, shared with every other pipeline
— see the determinism contract in ADR 0010.
"""
from __future__ import annotations

from app.checksums import canonical_json_bytes, compute_json_checksum

__all__ = ["canonical_artifact_bytes", "compute_artifact_checksum", "compute_page_checksum"]


def compute_page_checksum(
    *,
    page_number: int,
    rotation_degrees: int,
    width_points: float | None,
    height_points: float | None,
    normalized_text: str,
    extraction_status: str,
    warnings: list[str],
) -> str:
    canonical = {
        "page_number": page_number,
        "rotation_degrees": rotation_degrees,
        "width_points": width_points,
        "height_points": height_points,
        "normalized_text": normalized_text,
        "extraction_status": extraction_status,
        "warnings": sorted(warnings),
    }
    return compute_json_checksum(canonical)


def compute_artifact_checksum(artifact: dict) -> str:
    return compute_json_checksum(artifact)


def canonical_artifact_bytes(artifact: dict) -> bytes:
    return canonical_json_bytes(artifact)
