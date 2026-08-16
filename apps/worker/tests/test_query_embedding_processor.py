"""
`app/embedding/query_processor.py` tests against a fake in-memory
OrchestrationClient and a deterministic fake provider (no torch, no model
download). Unlike every other processor, completion here is reported via
`complete_document_processing_job` rather than a dedicated finalize
function (ADR 0016) — these tests pin that, plus the dataset-freeze,
input-limit, norm-validation and persistence-failure classifications.
"""
from __future__ import annotations

import uuid

from app.embedding.config import MAXIMUM_INPUT_TOKENS
from app.embedding.provider import EmbeddingInput, EmbeddingVector
from app.embedding.query_processor import make_query_embedding_processor
from app.orchestration_client import ClaimedJob, OrchestrationError

DATASET_ID = str(uuid.uuid4())
EMBEDDING_CONFIGURATION_ID = str(uuid.uuid4())


class _FakeProvider:
    name = "fake-provider"
    version = "test"
    model_identifier = "fake/model"
    model_revision = "0" * 40
    dimension = 4

    def count_tokens(self, text: str, *, input_mode: str) -> int:
        assert input_mode == "query"  # query embeddings must never use the passage template
        return len(text.split())

    def embed(self, inputs: list[EmbeddingInput]) -> list[EmbeddingVector]:
        return [EmbeddingVector(key=item.key, values=(0.9, 0.01, 0.01, 0.01), dimension=4) for item in reversed(inputs)]


class _OversizeTokenProvider(_FakeProvider):
    def count_tokens(self, text: str, *, input_mode: str) -> int:
        return MAXIMUM_INPUT_TOKENS + 1


class _ZeroVectorProvider(_FakeProvider):
    def embed(self, inputs: list[EmbeddingInput]) -> list[EmbeddingVector]:
        return [EmbeddingVector(key=item.key, values=(0.0, 0.0, 0.0, 0.0), dimension=4) for item in inputs]


class _IncompleteResponseProvider(_FakeProvider):
    def embed(self, inputs: list[EmbeddingInput]) -> list[EmbeddingVector]:
        return [EmbeddingVector(key=item.key, values=(0.9, 0.01, 0.01, 0.01), dimension=4) for item in inputs[:-1]]


def make_claimed_job() -> ClaimedJob:
    return ClaimedJob(
        job_id=uuid.uuid4(),
        organization_id=uuid.uuid4(),
        source_document_id=None,  # dataset-scoped job
        job_type="query_embedding",
        pipeline_version="noor-query-embedding-pipeline-v1",
        correlation_id=uuid.uuid4(),
        attempt_number=1,
        lease_token="a" * 64,
        lease_expires_at="2026-01-01T00:00:00Z",
    )


def context_row(query_key: str = "q-en-exact", text: str = "blood pressure measurement") -> dict:
    return {
        "out_dataset_id": DATASET_ID,
        "out_dataset_sha256": "a" * 64,
        "out_embedding_configuration_id": EMBEDDING_CONFIGURATION_ID,
        "out_query_id": str(uuid.uuid4()),
        "out_query_key": query_key,
        "out_query_text": text,
        "out_query_checksum": "b" * 64,
    }


class FakeQueryEmbeddingOrchestrationClient:
    def __init__(self, context_rows=None) -> None:
        self.context_rows = context_rows if context_rows is not None else [context_row("q-en-exact"), context_row("q-ar-exact", "قياس ضغط الدم")]
        self.calls: list[str] = []
        self.raise_on: dict[str, Exception] = {}
        self.completed_summary: dict | None = None

    def _maybe_raise(self, name: str) -> None:
        if name in self.raise_on:
            raise self.raise_on[name]

    def get_query_embedding_job_context(self, job_id, worker_instance_id, lease_token):
        self.calls.append("get_query_embedding_job_context")
        self._maybe_raise("get_query_embedding_job_context")
        return self.context_rows

    def record_query_embedding(self, job_id, worker_instance_id, lease_token, dataset_id, query_id, embedding_configuration_id, embedding_identity_sha256, input_text_checksum, input_token_count, vector_literal, vector_checksum, vector_norm, correlation_id=None):
        self.calls.append("record_query_embedding")
        self._maybe_raise("record_query_embedding")
        return {"out_query_embedding_id": str(uuid.uuid4())}

    def complete_job(self, job_id, worker_instance_id, lease_token, result_summary, idempotency_key=None, correlation_id=None):
        self.calls.append("complete_job")
        self.completed_summary = result_summary
        self._maybe_raise("complete_job")
        return {"out_status": "succeeded"}


def _make_processor(client, provider=None):
    return make_query_embedding_processor(
        client,
        provider=provider or _FakeProvider(),
        worker_instance_id="noor-worker-query-embedding-test",
    )


def test_successful_run_records_every_query_and_completes_the_job():
    client = FakeQueryEmbeddingOrchestrationClient()
    processor = _make_processor(client)

    heartbeats: list[int] = []
    outcome = processor(make_claimed_job(), lambda: heartbeats.append(1))

    assert outcome.kind == "succeeded"
    assert outcome.result_summary["dataset_id"] == DATASET_ID
    assert outcome.result_summary["query_count"] == 2
    assert client.calls.count("record_query_embedding") == 2
    assert client.completed_summary == {"query_count": 2}
    assert heartbeats


def test_dataset_no_longer_frozen_is_a_terminal_failure():
    client = FakeQueryEmbeddingOrchestrationClient()
    client.raise_on["get_query_embedding_job_context"] = OrchestrationError("dataset_not_frozen")
    processor = _make_processor(client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "query_embedding_dataset_not_frozen"


def test_unapproved_configuration_is_a_terminal_failure():
    client = FakeQueryEmbeddingOrchestrationClient()
    client.raise_on["get_query_embedding_job_context"] = OrchestrationError("embedding_configuration_not_approved")
    processor = _make_processor(client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "query_embedding_dataset_not_frozen"


def test_unclassified_context_read_error_is_retryable():
    client = FakeQueryEmbeddingOrchestrationClient()
    client.raise_on["get_query_embedding_job_context"] = OrchestrationError("get_query_embedding_job_context failed (503)")
    processor = _make_processor(client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "embedding_internal_error"


def test_no_active_queries_is_a_terminal_failure():
    client = FakeQueryEmbeddingOrchestrationClient(context_rows=[])
    processor = _make_processor(client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "query_embedding_dataset_not_frozen"


def test_oversized_query_is_a_terminal_failure_and_never_embeds():
    client = FakeQueryEmbeddingOrchestrationClient()
    processor = _make_processor(client, _OversizeTokenProvider())

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "embedding_input_exceeds_model_limit"
    assert "record_query_embedding" not in client.calls


def test_incomplete_provider_response_is_retryable():
    client = FakeQueryEmbeddingOrchestrationClient()
    processor = _make_processor(client, _IncompleteResponseProvider())

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "embedding_provider_response_incomplete"


def test_non_positive_vector_norm_is_retryable():
    client = FakeQueryEmbeddingOrchestrationClient()
    processor = _make_processor(client, _ZeroVectorProvider())

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "embedding_vector_norm_invalid"
    assert "record_query_embedding" not in client.calls


def test_persistence_failure_is_reported_as_database_finalization_failed():
    client = FakeQueryEmbeddingOrchestrationClient()
    client.raise_on["record_query_embedding"] = OrchestrationError("record_query_embedding failed (500)")
    processor = _make_processor(client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"
    assert "complete_job" not in client.calls


def test_completion_failure_is_reported_as_database_finalization_failed():
    client = FakeQueryEmbeddingOrchestrationClient()
    client.raise_on["complete_job"] = OrchestrationError("lease not held by this worker")
    processor = _make_processor(client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"
