"""
Shared base for every pipeline's failure classification (pdf_extraction,
ocr, chunking, retrieval, embedding).

Each pipeline owns its own error-code table and exception type — that
table *is* the domain contract with the Orchestrator — but the mechanics
around it are identical everywhere: the error code must be one of the
declared codes, `error_class` defaults to the error code, the exception's
message is the safe message (never internals), and `retryable` is a lookup
in the pipeline's table. Those mechanics live here once.

A pipeline error type declares its table as class attributes:

    @dataclass
    class ChunkingError(PipelineError):
        domain_label = "chunking"
        retryable_by_error_code = RETRYABLE_BY_ERROR_CODE
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Mapping


@dataclass
class PipelineError(Exception):
    error_code: str
    message_safe: str
    error_class: str | None = None

    domain_label: ClassVar[str] = "pipeline"
    retryable_by_error_code: ClassVar[Mapping[str, bool]] = {}

    def __post_init__(self) -> None:
        if self.error_code not in self.retryable_by_error_code:
            raise ValueError(f"unknown {self.domain_label} error_code: {self.error_code!r}")
        if self.error_class is None:
            self.error_class = self.error_code
        super().__init__(self.message_safe)

    @property
    def retryable(self) -> bool:
        return self.retryable_by_error_code[self.error_code]
