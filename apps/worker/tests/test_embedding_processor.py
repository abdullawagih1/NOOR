"""
End-to-end `app/embedding/processor.py` tests against a fake in-memory
OrchestrationClient (DB layer), a deterministic fake embedding provider (no
torch, no model download) and a mocked Storage HTTP layer
(httpx.MockTransport) — same discipline as test_retrieval_processor.py and
test_chunking_processor.py. The SQL layer's own identity/idempotency
correctness is proven separately in supabase/tests/rls/; this file proves
the Worker's orchestration: context read, per-chunk persistence, reuse
short-circuit, artifact upload, finalize, and failure classification.
"""
from __future__ import annotations

import uuid

import httpx

from app.embedding.config import MAXIMUM_INPUT_TOKENS
from app.embedding.processor import make_embedding_processor
from app.embedding.provider import EmbeddingInput, EmbeddingVector
from app.orchestration_client import ClaimedJob, OrchestrationError

CHUNKING_RUN_ID = str(uuid.uuid4())
CHUNKING_REVIEW_ID = str(uuid.uuid4())
EMBEDDING_CONFIGURATION_ID = str(uuid.uuid4())
EMBEDDING_RUN_ID = str(uuid.uuid4())
CONFIGURATION_KEY = "noor-multilingual-e5-base-v1"


class _FakeProvider:
    name = "fake-provider"
    version = "test"
    model_identifier = "fake/model"
    model_revision = "0" * 40
    dimension = 4

    def count_tokens(self, text: str, *, input_mode: str) -> int:
        return len(text.split())

    def embed(self, inputs: list[EmbeddingInput]) -> list[EmbeddingVector]:
        # Deliberately reversed — proves the caller maps by stable key,
        # never by response position (mission §26).
        return [EmbeddingVector(key=item.key, values=(0.9, 0.01, 0.01, 0.01), dimension=4) for item in reversed(inputs)]


class _OversizeTokenProvider(_FakeProvider):
    def count_tokens(self, text: str, *, input_mode: str) -> int:
        return MAXIMUM_INPUT_TOKENS + 1


class _ZeroVectorProvider(_FakeProvider):
    def embed(self, inputs: list[EmbeddingInput]) -> list[EmbeddingVector]:
        return [EmbeddingVector(key=item.key, values=(0.0, 0.0, 0.0, 0.0), dimension=4) for item in inputs]


def make_claimed_job() -> ClaimedJob:
    return ClaimedJob(
        job_id=uuid.uuid4(),
        organization_id=uuid.uuid4(),
        source_document_id=uuid.uuid4(),
        job_type="document_embedding",
        pipeline_version="noor-embedding-pipeline-v1",
        correlation_id=uuid.uuid4(),
        attempt_number=1,
        lease_token="a" * 64,
        lease_expires_at="2026-01-01T00:00:00Z",
    )


def context_row(chunk_index: int = 0, text: str = "chunk body text") -> dict:
    return {
        "out_chunking_run_id": CHUNKING_RUN_ID,
        "out_chunking_review_id": CHUNKING_REVIEW_ID,
        "out_embedding_configuration_id": EMBEDDING_CONFIGURATION_ID,
        "out_configuration_key": CONFIGURATION_KEY,
        "out_chunk_id": str(uuid.uuid4()),
        "out_chunk_index": chunk_index,
        "out_chunk_checksum": f"chunk-checksum-{chunk_index}",
        "out_chunk_text": text,
    }


class FakeEmbeddingOrchestrationClient:
    def __init__(self, context_rows=None, reused: bool = False) -> None:
        self.context_rows = context_rows if context_rows is not None else [context_row(0), context_row(1)]
        self.reused = reused
        self.calls: list[str] = []
        self.raise_on: dict[str, Exception] = {}
        self.recorded_failures: list[tuple[str, str]] = []
        self.recorded_vectors: list[str] = []

    def _maybe_raise(self, name: str) -> None:
        if name in self.raise_on:
            raise self.raise_on[name]

    def get_document_embedding_job_context(self, job_id, worker_instance_id, lease_token):
        self.calls.append("get_document_embedding_job_context")
        self._maybe_raise("get_document_embedding_job_context")
        return self.context_rows

    def create_document_embedding_run(self, job_id, worker_instance_id, lease_token, chunking_run_id, chunking_review_id, embedding_configuration_id, chunk_manifest, chunk_manifest_sha256, total_chunk_count, correlation_id=None):
        self.calls.append("create_document_embedding_run")
        self._maybe_raise("create_document_embedding_run")
        return {"out_embedding_run_id": EMBEDDING_RUN_ID, "out_reused": self.reused}

    def record_document_chunk_embedding(self, job_id, worker_instance_id, lease_token, embedding_run_id, chunk_id, embedding_identity_sha256, input_text_checksum, input_token_count, vector_literal, vector_checksum, vector_norm, provider_metadata_safe=None, correlation_id=None):
        self.calls.append("record_document_chunk_embedding")
        self.recorded_vectors.append(vector_literal)
        self._maybe_raise("record_document_chunk_embedding")
        return {"vector_checksum": vector_checksum}

    def finalize_document_embedding_run(self, job_id, worker_instance_id, lease_token, embedding_run_id, artifact_bucket, artifact_path, artifact_sha256, artifact_size_bytes, artifact_media_type, correlation_id=None):
        self.calls.append("finalize_document_embedding_run")
        self._maybe_raise("finalize_document_embedding_run")
        return {"out_status": "succeeded", "out_succeeded_count": len(self.recorded_vectors)}

    def fail_document_embedding_run(self, job_id, worker_instance_id, lease_token, embedding_run_id, error_code, error_class, error_message_safe, correlation_id=None):
        self.calls.append("fail_document_embedding_run")
        self.recorded_failures.append((error_code, error_message_safe))
        self._maybe_raise("fail_document_embedding_run")
        return {"out_status": "failed"}


def _storage_mock_transport(upload_status: int | None = None):
    uploaded: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if upload_status is not None:
            return httpx.Response(upload_status, json={"message": "storage rejected the upload"})
        path = request.url.path
        if request.method == "POST" and "/guideline-processed/" in path:
            uploaded[path] = request.content
            return httpx.Response(200, json={"Key": path})
        if request.method == "GET" and "/guideline-processed/" in path:
            if path not in uploaded:
                return httpx.Response(404)
            return httpx.Response(200, content=uploaded[path])
        return httpx.Response(404)

    return httpx.MockTransport(handler), uploaded


def _make_processor(monkeypatch, client, *, provider=None, upload_status: int | None = None):
    import app.embedding.processor as processor_module

    transport, uploaded = _storage_mock_transport(upload_status)
    mock_http_client = httpx.Client(transport=transport)

    original_upload = processor_module.upload_embedding_artifact

    def patched_upload(**kwargs):
        kwargs["http_client"] = mock_http_client
        return original_upload(**kwargs)

    monkeypatch.setattr(processor_module, "upload_embedding_artifact", patched_upload)

    processor = make_embedding_processor(
        client,
        provider=provider or _FakeProvider(),
        worker_instance_id="noor-worker-embedding-test",
        supabase_url="https://example.supabase.co",
        service_role_key="test-service-role-key",
    )
    return processor, uploaded


def test_successful_run_persists_every_chunk_and_finalizes(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    processor, uploaded = _make_processor(monkeypatch, client)

    heartbeats: list[int] = []
    outcome = processor(make_claimed_job(), lambda: heartbeats.append(1))

    assert outcome.kind == "succeeded"
    assert outcome.result_summary["embedding_run_id"] == EMBEDDING_RUN_ID
    assert outcome.result_summary["configuration_key"] == CONFIGURATION_KEY
    assert outcome.result_summary["succeeded_count"] == 2
    assert client.calls.count("record_document_chunk_embedding") == 2
    assert "finalize_document_embedding_run" in client.calls
    assert len(uploaded) == 1  # exactly one artifact uploaded
    assert all(literal.startswith("[") and literal.endswith("]") for literal in client.recorded_vectors)
    assert heartbeats


def test_document_not_embedding_ready_is_a_terminal_failure(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["get_document_embedding_job_context"] = OrchestrationError("document x is not embedding-ready")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "embedding_input_not_ready"


def test_unapproved_configuration_is_a_terminal_failure(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["get_document_embedding_job_context"] = OrchestrationError("embedding_configuration_not_approved")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "embedding_input_not_ready"


def test_unclassified_context_read_error_is_retryable(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["get_document_embedding_job_context"] = OrchestrationError("get_document_embedding_job_context failed (503)")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "embedding_internal_error"


def test_empty_context_is_a_terminal_failure(monkeypatch):
    client = FakeEmbeddingOrchestrationClient(context_rows=[])
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "embedding_input_not_ready"


def test_oversized_chunk_is_a_terminal_failure_before_any_run_is_created(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    processor, _ = _make_processor(monkeypatch, client, provider=_OversizeTokenProvider())

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "embedding_input_exceeds_model_limit"
    assert "create_document_embedding_run" not in client.calls


def test_run_creation_error_is_reported_as_database_finalization_failed(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["create_document_embedding_run"] = OrchestrationError("create_document_embedding_run failed (500)")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"


def test_already_succeeded_identity_is_reused_without_re_embedding(monkeypatch):
    client = FakeEmbeddingOrchestrationClient(reused=True)
    processor, uploaded = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "succeeded"
    assert outcome.result_summary["reused"] is True
    assert "record_document_chunk_embedding" not in client.calls
    assert not uploaded


def test_non_positive_vector_norm_records_the_run_failure_and_is_retryable(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    processor, _ = _make_processor(monkeypatch, client, provider=_ZeroVectorProvider())

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "embedding_vector_norm_invalid"
    assert "fail_document_embedding_run" in client.calls


def test_dimension_mismatch_on_persistence_is_classified_from_the_sql_message(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["record_document_chunk_embedding"] = OrchestrationError("vector dimension 4 does not match the configured dimension 768")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"  # a dimension mismatch is never transient
    assert outcome.error_code == "embedding_dimension_mismatch"
    assert client.recorded_failures == [("embedding_dimension_mismatch", "could not persist a chunk embedding")]


def test_other_persistence_errors_are_retryable(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["record_document_chunk_embedding"] = OrchestrationError("record_document_chunk_embedding failed (500)")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "embedding_persistence_failed"


def test_artifact_upload_failure_records_the_run_failure_and_is_retryable(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    processor, _ = _make_processor(monkeypatch, client, upload_status=500)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "embedding_artifact_failed"
    assert "fail_document_embedding_run" in client.calls


def test_finalize_failure_records_the_run_failure_and_is_retryable(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["finalize_document_embedding_run"] = OrchestrationError("finalize_document_embedding_run failed (500)")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"
    assert client.recorded_failures == [("database_finalization_failed", "could not finalize the embedding run")]


def test_a_lost_lease_while_recording_a_failure_still_returns_the_original_outcome(monkeypatch):
    client = FakeEmbeddingOrchestrationClient()
    client.raise_on["finalize_document_embedding_run"] = OrchestrationError("finalize_document_embedding_run failed (500)")
    client.raise_on["fail_document_embedding_run"] = OrchestrationError("lease not held by this worker")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"
