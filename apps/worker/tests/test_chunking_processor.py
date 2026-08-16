"""
End-to-end `app/chunking/processor.py` tests against a fake in-memory
OrchestrationClient (DB layer) and a mocked Storage HTTP layer
(httpx.MockTransport) — no real network, no real Supabase project, no real
Postgres, mirroring test_retrieval_processor.py exactly. The SQL layer's own
lifecycle/RLS correctness is proven separately in
supabase/tests/rls/012_deterministic_chunking.sql; this file proves the
Worker's orchestration of those calls: context read, eligibility
classification, reuse short-circuit, pipeline failure recording, and
finalize failure handling.
"""
from __future__ import annotations

import uuid

import httpx

from app.chunking.processor import make_chunking_processor
from app.orchestration_client import ClaimedJob, OrchestrationError

EXTRACTION_RUN_ID = str(uuid.uuid4())
EXTRACTION_REVIEW_ID = str(uuid.uuid4())
CHUNKING_RUN_ID = str(uuid.uuid4())
SOURCE_DOCUMENT_ID = uuid.uuid4()

PAGE_TEXT = (
    "Clinical Guideline Overview\n\n"
    "This section describes the general approach to patient triage in the "
    "emergency department, covering initial assessment and priority "
    "assignment for incoming cases.\n\n"
    "Escalation to a senior clinician is required whenever any vital sign "
    "falls outside the locally defined safe range for the patient's age group.\n"
)


def make_claimed_job() -> ClaimedJob:
    return ClaimedJob(
        job_id=uuid.uuid4(),
        organization_id=uuid.uuid4(),
        source_document_id=SOURCE_DOCUMENT_ID,
        job_type="document_chunking",
        pipeline_version="controlled-page-aware-chunking-v1",
        correlation_id=uuid.uuid4(),
        attempt_number=1,
        lease_token="a" * 64,
        lease_expires_at="2026-01-01T00:00:00Z",
    )


def context_row(page_number: int = 1, text: str = PAGE_TEXT) -> dict:
    return {
        "out_extraction_run_id": EXTRACTION_RUN_ID,
        "out_extraction_review_id": EXTRACTION_REVIEW_ID,
        "out_ocr_request_id": None,
        "out_ocr_review_id": None,
        "out_page_number": page_number,
        "out_representation_type": "native",
        "out_representation_id": str(uuid.uuid4()),
        "out_text_checksum": f"checksum-{page_number}",
        "out_normalized_text": text,
        "out_word_count": len(text.split()),
        "out_warning_state": False,
    }


class FakeChunkingOrchestrationClient:
    """A minimal fake covering exactly the methods
    app/chunking/processor.py calls — mirrors
    FakeRetrievalOrchestrationClient in test_retrieval_processor.py."""

    def __init__(self, context_rows=None, reused: bool = False) -> None:
        self.context_rows = context_rows if context_rows is not None else [context_row()]
        self.reused = reused
        self.calls: list[str] = []
        self.raise_on: dict[str, Exception] = {}
        self.recorded_failures: list[tuple[str, str]] = []

    def _maybe_raise(self, name: str) -> None:
        if name in self.raise_on:
            raise self.raise_on[name]

    def get_chunking_job_context(self, job_id, worker_instance_id, lease_token):
        self.calls.append("get_chunking_job_context")
        self._maybe_raise("get_chunking_job_context")
        return self.context_rows

    def get_source_document(self, source_document_id):
        self.calls.append("get_source_document")
        self._maybe_raise("get_source_document")
        return {"id": str(source_document_id), "sha256": "b" * 64, "size_bytes": 1024}

    def create_chunking_run(self, job_id, worker_instance_id, lease_token, extraction_run_id, extraction_review_id, source_sha256, input_manifest, input_manifest_sha256, pipeline_version, configuration_version, normalization_version, tokenizer_name, tokenizer_version, ocr_request_id=None, ocr_review_id=None, correlation_id=None):
        self.calls.append("create_chunking_run")
        self._maybe_raise("create_chunking_run")
        return {"out_chunking_run_id": CHUNKING_RUN_ID, "out_reused": self.reused}

    def finalize_chunking_run(self, chunking_run_id, job_id, worker_instance_id, lease_token, chunks, metrics, warnings, artifact_bucket, artifact_path, artifact_sha256, artifact_size_bytes, artifact_media_type, correlation_id=None):
        self.calls.append("finalize_chunking_run")
        self._maybe_raise("finalize_chunking_run")
        return {"out_chunking_run_id": str(chunking_run_id), "out_status": "succeeded", "out_chunk_count": len(chunks)}

    def fail_chunking_run(self, chunking_run_id, job_id, worker_instance_id, lease_token, error_code, error_class, error_message_safe, correlation_id=None):
        self.calls.append("fail_chunking_run")
        self.recorded_failures.append((error_code, error_message_safe))
        self._maybe_raise("fail_chunking_run")
        return {"out_chunking_run_id": str(chunking_run_id), "out_status": "failed"}


def _storage_mock_transport():
    uploaded: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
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


def _make_processor(monkeypatch, client, *, upload_status: int | None = None):
    import app.chunking.processor as processor_module

    transport, uploaded = _storage_mock_transport()
    if upload_status is not None:
        transport = httpx.MockTransport(lambda request: httpx.Response(upload_status, json={"message": "storage rejected the upload"}))
    mock_http_client = httpx.Client(transport=transport)

    original_upload = processor_module.upload_chunking_artifact

    def patched_upload(**kwargs):
        kwargs["http_client"] = mock_http_client
        return original_upload(**kwargs)

    monkeypatch.setattr(processor_module, "upload_chunking_artifact", patched_upload)

    processor = make_chunking_processor(
        client,
        worker_instance_id="noor-worker-chunking-test",
        supabase_url="https://example.supabase.co",
        service_role_key="test-service-role-key",
        pipeline_version="controlled-page-aware-chunking-v1",
        configuration_version="1",
        normalization_version="chunk_text_normalization_v1",
    )
    return processor, uploaded


def test_successful_chunking_run_uploads_one_artifact_and_finalizes(monkeypatch):
    client = FakeChunkingOrchestrationClient(context_rows=[context_row(1), context_row(2)])
    processor, uploaded = _make_processor(monkeypatch, client)

    heartbeats: list[int] = []
    outcome = processor(make_claimed_job(), lambda: heartbeats.append(1))

    assert outcome.kind == "succeeded"
    assert outcome.result_summary["chunking_run_id"] == CHUNKING_RUN_ID
    assert outcome.result_summary["chunk_count"] >= 1
    assert outcome.result_summary["status"] == "succeeded"
    assert "finalize_chunking_run" in client.calls
    assert len(uploaded) == 1  # exactly one artifact uploaded
    assert heartbeats  # the lease is renewed around the long-running work


def test_document_not_chunking_eligible_is_a_terminal_failure(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["get_chunking_job_context"] = OrchestrationError("document x is not chunking-eligible")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "document_not_chunking_eligible"


def test_missing_succeeded_extraction_run_is_a_terminal_failure(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["get_chunking_job_context"] = OrchestrationError("no succeeded extraction run for this document")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "document_not_chunking_eligible"


def test_unclassified_context_read_error_is_retryable(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["get_chunking_job_context"] = OrchestrationError("get_document_chunking_job_context failed (503): upstream unavailable")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "chunking_job_context_not_found"


def test_empty_context_is_a_terminal_failure(monkeypatch):
    client = FakeChunkingOrchestrationClient(context_rows=[])
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "document_not_chunking_eligible"


def test_unreadable_source_document_is_retryable(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["get_source_document"] = OrchestrationError("source document not found")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "chunking_job_context_not_found"


def test_no_longer_chunking_eligible_at_run_creation_is_a_terminal_failure(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["create_chunking_run"] = OrchestrationError("document is no longer chunking-eligible")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "terminal_failure"
    assert outcome.error_code == "document_not_chunking_eligible"


def test_run_creation_error_is_reported_as_database_finalization_failed(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["create_chunking_run"] = OrchestrationError("create_document_chunking_run failed (500)")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"


def test_already_succeeded_identity_is_reused_without_rechunking(monkeypatch):
    client = FakeChunkingOrchestrationClient(reused=True)
    processor, uploaded = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "succeeded"
    assert outcome.result_summary["reused"] is True
    assert outcome.result_summary["chunking_run_id"] == CHUNKING_RUN_ID
    assert "finalize_chunking_run" not in client.calls
    assert not uploaded  # nothing is re-uploaded for a reused identity


def test_artifact_upload_failure_records_the_run_failure_and_is_retryable(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    processor, _ = _make_processor(monkeypatch, client, upload_status=500)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "artifact_upload_failed"
    assert "fail_chunking_run" in client.calls


def test_finalize_failure_records_the_run_failure_and_is_retryable(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["finalize_chunking_run"] = OrchestrationError("finalize_document_chunking_run failed (500)")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"
    assert client.recorded_failures == [("database_finalization_failed", "could not finalize the chunking run")]


def test_a_lost_lease_while_recording_a_failure_still_returns_the_original_outcome(monkeypatch):
    client = FakeChunkingOrchestrationClient()
    client.raise_on["finalize_chunking_run"] = OrchestrationError("finalize_document_chunking_run failed (500)")
    client.raise_on["fail_chunking_run"] = OrchestrationError("lease not held by this worker")
    processor, _ = _make_processor(monkeypatch, client)

    outcome = processor(make_claimed_job(), lambda: None)

    assert outcome.kind == "retryable_failure"
    assert outcome.error_code == "database_finalization_failed"
