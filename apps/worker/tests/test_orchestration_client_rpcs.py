"""
Request-shape and response-parsing tests for the run-lifecycle RPC wrappers
on `OrchestrationClient` (extraction, OCR, chunking, retrieval evaluation,
embedding) plus the plain trusted table reads. `tests/test_orchestration_client.py`
already covers the six job-lifecycle functions from migration 0007; this file
covers the wrappers added by migrations 0008/0011/0012/0015/0016/0017, which
the processor tests exercise only through fakes.

Every assertion is about the contract this client owns: the PostgREST function
name, the `p_*` payload keys and their JSON-encoded values (UUIDs as strings,
None fields omitted rather than sent as null), and how a `RETURNS TABLE` body
is unwrapped into a single row or a list.
"""
from __future__ import annotations

import json
import uuid

import httpx
import pytest

from app.orchestration_client import OrchestrationClient, OrchestrationError

SUPABASE_URL = "https://example.supabase.co"
SERVICE_ROLE_KEY = "test-service-role-key"
LEASE_TOKEN = "a" * 64


class RecordingTransport:
    """Captures every request and replies with a caller-supplied JSON body."""

    def __init__(self, response_json: object = None, status_code: int = 200) -> None:
        self.requests: list[httpx.Request] = []
        self._response_json = response_json if response_json is not None else [{"out_ok": True}]
        self._status_code = status_code

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(self._status_code, json=self._response_json)

    @property
    def last_function_name(self) -> str:
        return str(self.requests[-1].url).rsplit("/", 1)[-1]

    @property
    def last_body(self) -> dict:
        return json.loads(self.requests[-1].content)


def make_client(handler) -> OrchestrationClient:
    return OrchestrationClient(SUPABASE_URL, SERVICE_ROLE_KEY, http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_uuid_arguments_are_json_encoded_as_strings_and_none_fields_are_omitted():
    transport = RecordingTransport()
    client = make_client(transport)
    job_id = uuid.uuid4()

    client.start_job(job_id, "noor-worker-test-1", LEASE_TOKEN)

    assert transport.last_function_name == "start_document_processing_job"
    assert transport.last_body == {
        "p_job_id": str(job_id),
        "p_worker_instance_id": "noor-worker-test-1",
        "p_lease_token": LEASE_TOKEN,
    }


def test_single_object_response_body_is_wrapped_into_one_row():
    transport = RecordingTransport(response_json={"out_status": "running"})
    client = make_client(transport)

    row = client.start_job(uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN)

    assert row == {"out_status": "running"}


def test_null_response_body_yields_an_empty_row():
    transport = RecordingTransport(response_json=[])
    client = make_client(transport)

    assert client.heartbeat_job(uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN) == {}


def test_non_json_error_body_falls_back_to_truncated_text():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(502, text="<html>bad gateway</html>")

    client = make_client(handler)
    with pytest.raises(OrchestrationError) as excinfo:
        client.start_job(uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN)

    assert "502" in str(excinfo.value)
    assert LEASE_TOKEN not in str(excinfo.value)


def test_claim_treats_a_row_with_a_null_job_id_as_no_work():
    transport = RecordingTransport(response_json=[{"out_job_id": None}])
    client = make_client(transport)

    assert client.claim_next_job("noor-worker-test-1") is None


def test_claim_parses_a_dataset_scoped_job_with_no_source_document():
    transport = RecordingTransport(
        response_json=[
            {
                "out_job_id": str(uuid.uuid4()),
                "out_organization_id": str(uuid.uuid4()),
                "out_source_document_id": None,
                "out_job_type": "retrieval_evaluation",
                "out_pipeline_version": "v1",
                "out_correlation_id": str(uuid.uuid4()),
                "out_attempt_number": 2,
                "out_lease_token": LEASE_TOKEN,
                "out_lease_expires_at": "2026-01-01T00:00:00Z",
            }
        ]
    )
    client = make_client(transport)

    job = client.claim_next_job("noor-worker-test-1", job_types=["retrieval_evaluation"], correlation_id=uuid.uuid4())

    assert job is not None
    assert job.source_document_id is None
    assert job.job_type == "retrieval_evaluation"
    assert transport.last_body["p_job_types"] == ["retrieval_evaluation"]
    assert "p_correlation_id" in transport.last_body


# -- extraction (migration 0008) --------------------------------------------


def test_create_extraction_run_sends_pinned_extractor_identity():
    transport = RecordingTransport(response_json=[{"out_extraction_run_id": str(uuid.uuid4())}])
    client = make_client(transport)
    job_id = uuid.uuid4()

    client.create_extraction_run(
        job_id, "noor-worker-test-1", LEASE_TOKEN,
        source_sha256="b" * 64, source_size_bytes=2048,
        pipeline_version="p1", configuration_version="c1",
        extractor_name="pypdf", extractor_version="4.2.0",
    )

    assert transport.last_function_name == "create_document_extraction_run"
    body = transport.last_body
    assert body["p_processing_job_id"] == str(job_id)
    assert body["p_extractor_name"] == "pypdf"
    assert body["p_source_size_bytes"] == 2048


def test_finalize_extraction_run_defaults_optional_collections_to_empty():
    transport = RecordingTransport(response_json=[{"out_status": "succeeded"}])
    client = make_client(transport)

    client.finalize_extraction_run(
        uuid.uuid4(), uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        expected_page_count=3,
        artifact_bucket="artifacts", artifact_path="a/b.json",
        artifact_sha256="c" * 64, artifact_size_bytes=10, artifact_media_type="application/json",
    )

    body = transport.last_body
    assert transport.last_function_name == "finalize_document_extraction_run"
    assert body["p_document_metadata"] == {}
    assert body["p_warnings"] == []
    assert body["p_pages_with_text"] == 0


def test_fail_extraction_run_sends_classification_fields():
    transport = RecordingTransport(response_json=[{"out_status": "failed"}])
    client = make_client(transport)

    client.fail_extraction_run(
        uuid.uuid4(), uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        error_code="pdf_encrypted", error_class="permanent", error_message_safe="encrypted",
    )

    assert transport.last_function_name == "fail_document_extraction_run"
    assert transport.last_body["p_error_class"] == "permanent"


def test_insert_extraction_pages_posts_rows_directly_to_the_table():
    transport = RecordingTransport(response_json=[])
    client = make_client(transport)
    pages = [{"extraction_run_id": str(uuid.uuid4()), "page_number": 1}]

    client.insert_extraction_pages(pages)

    assert str(transport.requests[-1].url).endswith("/rest/v1/document_extraction_pages")
    assert json.loads(transport.requests[-1].content) == pages


def test_insert_extraction_pages_skips_the_request_entirely_when_there_are_no_pages():
    transport = RecordingTransport(response_json=[])
    client = make_client(transport)

    client.insert_extraction_pages([])

    assert transport.requests == []


def test_insert_extraction_pages_raises_with_the_postgrest_message_on_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"message": "duplicate key value violates unique constraint"})

    client = make_client(handler)
    with pytest.raises(OrchestrationError, match="duplicate key"):
        client.insert_extraction_pages([{"page_number": 1}])


def test_insert_extraction_pages_wraps_transport_failures():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timed out", request=request)

    client = make_client(handler)
    with pytest.raises(OrchestrationError, match="transport error"):
        client.insert_extraction_pages([{"page_number": 1}])


# -- trusted table reads -----------------------------------------------------


def test_get_source_document_selects_the_storage_location_and_checksum():
    source_document_id = uuid.uuid4()
    transport = RecordingTransport(response_json=[{"id": str(source_document_id), "sha256": "d" * 64}])
    client = make_client(transport)

    row = client.get_source_document(source_document_id)

    request = transport.requests[-1]
    assert request.url.params["id"] == f"eq.{source_document_id}"
    assert "storage_path" in request.url.params["select"]
    assert row["sha256"] == "d" * 64


def test_get_source_document_raises_when_the_document_is_missing():
    transport = RecordingTransport(response_json=[])
    client = make_client(transport)

    with pytest.raises(OrchestrationError, match="source document not found"):
        client.get_source_document(uuid.uuid4())


def test_get_source_document_raises_on_error_status_and_on_transport_failure():
    client = make_client(RecordingTransport(response_json={"message": "nope"}, status_code=403))
    with pytest.raises(OrchestrationError, match="get_source_document failed"):
        client.get_source_document(uuid.uuid4())

    def failing(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadError("reset", request=request)

    with pytest.raises(OrchestrationError, match="transport error"):
        make_client(failing).get_source_document(uuid.uuid4())


def test_get_relevance_judgments_filters_by_dataset():
    dataset_id = uuid.uuid4()
    transport = RecordingTransport(response_json=[{"query_id": str(uuid.uuid4()), "relevance_grade": 2}])
    client = make_client(transport)

    rows = client.get_relevance_judgments(dataset_id)

    assert transport.requests[-1].url.params["dataset_id"] == f"eq.{dataset_id}"
    assert rows[0]["relevance_grade"] == 2


def test_get_relevance_judgments_raises_on_error_status_and_on_transport_failure():
    client = make_client(RecordingTransport(response_json={"message": "nope"}, status_code=500))
    with pytest.raises(OrchestrationError, match="get_relevance_judgments failed"):
        client.get_relevance_judgments(uuid.uuid4())

    def failing(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(OrchestrationError, match="transport error"):
        make_client(failing).get_relevance_judgments(uuid.uuid4())


# -- OCR (migration 0011) ----------------------------------------------------


def _ocr_context_handler(*, ocr_request_page_id: str | None, missing_table: str | None = None):
    page_id = str(uuid.uuid4())
    ocr_request_id = str(uuid.uuid4())
    extraction_page_id = str(uuid.uuid4())

    rows_by_table = {
        "document_processing_jobs": [{"ocr_request_page_id": ocr_request_page_id}],
        "document_ocr_request_pages": [
            {
                "id": page_id,
                "organization_id": str(uuid.uuid4()),
                "ocr_request_id": ocr_request_id,
                "source_document_id": str(uuid.uuid4()),
                "extraction_run_id": str(uuid.uuid4()),
                "extraction_page_id": extraction_page_id,
                "page_number": 4,
            }
        ],
        "document_ocr_requests": [{"provider_name": "tesseract", "language_hints": ["eng", "ara"]}],
        "document_extraction_pages": [{"page_checksum": "e" * 64}],
    }
    if missing_table is not None:
        rows_by_table[missing_table] = []

    def handler(request: httpx.Request) -> httpx.Response:
        table = str(request.url).rsplit("/", 1)[-1].split("?")[0]
        return httpx.Response(200, json=rows_by_table[table])

    return handler


def test_get_ocr_job_context_joins_page_request_and_native_checksum():
    client = make_client(_ocr_context_handler(ocr_request_page_id=str(uuid.uuid4())))

    context = client.get_ocr_job_context(uuid.uuid4())

    assert context["page_number"] == 4
    assert context["provider_name"] == "tesseract"
    assert context["language_hints"] == ["eng", "ara"]
    assert context["native_page_checksum"] == "e" * 64


def test_get_ocr_job_context_raises_when_the_job_is_not_linked_to_a_page():
    client = make_client(_ocr_context_handler(ocr_request_page_id=None))

    with pytest.raises(OrchestrationError, match="not linked to an OCR request page"):
        client.get_ocr_job_context(uuid.uuid4())


def test_get_ocr_job_context_raises_when_a_joined_row_is_missing():
    client = make_client(_ocr_context_handler(ocr_request_page_id=str(uuid.uuid4()), missing_table="document_ocr_requests"))

    with pytest.raises(OrchestrationError, match="no matching row"):
        client.get_ocr_job_context(uuid.uuid4())


def test_get_one_raises_on_error_status_and_on_transport_failure():
    client = make_client(RecordingTransport(response_json={"message": "nope"}, status_code=401))
    with pytest.raises(OrchestrationError, match="get_ocr_job_context failed"):
        client.get_ocr_job_context(uuid.uuid4())

    def failing(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(OrchestrationError, match="transport error"):
        make_client(failing).get_ocr_job_context(uuid.uuid4())


def test_create_ocr_run_sends_the_full_render_and_provider_identity():
    transport = RecordingTransport(response_json=[{"out_ocr_run_id": str(uuid.uuid4())}])
    client = make_client(transport)

    client.create_ocr_run(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        source_sha256="f" * 64, native_page_checksum="e" * 64,
        renderer_name="pypdfium2", renderer_version="4", render_configuration_version="r1",
        render_dpi=300, render_color_mode="grayscale", render_image_format="png",
        page_image_sha256="0" * 64, page_image_size_bytes=1234,
        provider_name="tesseract", provider_version="5.3.4",
        model_identifier="tesseract-ocr", model_version="4.1.0",
        ocr_configuration_version="o1", language_hints=("eng", "ara"),
    )

    body = transport.last_body
    assert transport.last_function_name == "create_document_ocr_run"
    assert body["p_render_dpi"] == 300
    assert body["p_language_hints"] == ["eng", "ara"]  # tuples are normalized to JSON arrays


def test_finalize_ocr_page_sends_text_metrics_and_artifact_pointer():
    transport = RecordingTransport(response_json=[{"out_status": "succeeded"}])
    client = make_client(transport)

    client.finalize_ocr_page(
        uuid.uuid4(), uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        raw_text="raw", normalized_text="raw", character_count=3, word_count=1,
        text_checksum="1" * 64, confidence_summary={"mean": 92.5}, warnings=[],
        provider_metadata_safe={"psm": 3},
        artifact_bucket="artifacts", artifact_path="ocr/p4.json",
        artifact_sha256="2" * 64, artifact_size_bytes=50, artifact_media_type="application/json",
    )

    body = transport.last_body
    assert transport.last_function_name == "finalize_document_ocr_page"
    assert body["p_confidence_summary"] == {"mean": 92.5}
    assert body["p_artifact_path"] == "ocr/p4.json"


def test_fail_ocr_run_sends_the_run_id_and_error_code():
    transport = RecordingTransport(response_json=[{"out_status": "failed"}])
    client = make_client(transport)
    ocr_run_id = uuid.uuid4()

    client.fail_ocr_run(
        ocr_run_id, uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        error_code="ocr_provider_unavailable", error_class="transient", error_message_safe="unavailable",
    )

    assert transport.last_function_name == "fail_document_ocr_run"
    assert transport.last_body["p_ocr_run_id"] == str(ocr_run_id)


# -- chunking (migration 0012) ----------------------------------------------


def test_get_chunking_job_context_returns_every_row_unwrapped():
    transport = RecordingTransport(response_json=[{"out_is_eligible": True}, {"out_is_eligible": True}])
    client = make_client(transport)

    rows = client.get_chunking_job_context(uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN)

    assert transport.last_function_name == "get_document_chunking_job_context"
    assert len(rows) == 2


def test_create_chunking_run_omits_optional_ocr_identifiers_when_absent():
    transport = RecordingTransport(response_json=[{"out_chunking_run_id": str(uuid.uuid4())}])
    client = make_client(transport)

    client.create_chunking_run(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        extraction_run_id=uuid.uuid4(), extraction_review_id=uuid.uuid4(),
        source_sha256="3" * 64, input_manifest={"pages": 2}, input_manifest_sha256="4" * 64,
        pipeline_version="p1", configuration_version="c1", normalization_version="n1",
        tokenizer_name="noor-whitespace", tokenizer_version="1",
    )

    body = transport.last_body
    assert transport.last_function_name == "create_document_chunking_run"
    assert "p_ocr_request_id" not in body
    assert "p_ocr_review_id" not in body
    assert body["p_input_manifest"] == {"pages": 2}


def test_create_chunking_run_includes_ocr_identifiers_when_present():
    transport = RecordingTransport(response_json=[{"out_chunking_run_id": str(uuid.uuid4())}])
    client = make_client(transport)
    ocr_request_id = uuid.uuid4()
    ocr_review_id = uuid.uuid4()

    client.create_chunking_run(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        extraction_run_id=uuid.uuid4(), extraction_review_id=uuid.uuid4(),
        source_sha256="3" * 64, input_manifest={}, input_manifest_sha256="4" * 64,
        pipeline_version="p1", configuration_version="c1", normalization_version="n1",
        tokenizer_name="noor-whitespace", tokenizer_version="1",
        ocr_request_id=ocr_request_id, ocr_review_id=ocr_review_id,
    )

    body = transport.last_body
    assert body["p_ocr_request_id"] == str(ocr_request_id)
    assert body["p_ocr_review_id"] == str(ocr_review_id)


def test_finalize_chunking_run_sends_chunks_metrics_and_artifact():
    transport = RecordingTransport(response_json=[{"out_chunk_count": 2}])
    client = make_client(transport)

    row = client.finalize_chunking_run(
        uuid.uuid4(), uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        chunks=[{"chunk_index": 0}, {"chunk_index": 1}], metrics={"chunk_count": 2}, warnings=["short_chunk"],
        artifact_bucket="artifacts", artifact_path="chunks.json",
        artifact_sha256="5" * 64, artifact_size_bytes=100, artifact_media_type="application/json",
    )

    body = transport.last_body
    assert transport.last_function_name == "finalize_document_chunking_run"
    assert len(body["p_chunks"]) == 2
    assert body["p_warnings"] == ["short_chunk"]
    assert row == {"out_chunk_count": 2}


def test_fail_chunking_run_sends_the_run_id_and_error_code():
    transport = RecordingTransport(response_json=[{"out_status": "failed"}])
    client = make_client(transport)

    client.fail_chunking_run(
        uuid.uuid4(), uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        error_code="chunking_no_eligible_pages", error_class="permanent", error_message_safe="none",
    )

    assert transport.last_function_name == "fail_document_chunking_run"
    assert transport.last_body["p_error_code"] == "chunking_no_eligible_pages"


# -- retrieval evaluation (migration 0015) -----------------------------------


def test_retrieval_evaluation_context_and_candidate_lookups_send_the_lease_token():
    transport = RecordingTransport(response_json=[{"out_query_id": str(uuid.uuid4())}])
    client = make_client(transport)
    job_id = uuid.uuid4()
    dataset_id = uuid.uuid4()

    client.get_retrieval_evaluation_job_context(job_id, "noor-worker-test-1", LEASE_TOKEN)
    assert transport.last_function_name == "get_retrieval_evaluation_job_context"
    assert transport.last_body["p_lease_token"] == LEASE_TOKEN

    client.get_retrieval_candidates(job_id, "noor-worker-test-1", LEASE_TOKEN, dataset_id, "blood pressure")
    assert transport.last_function_name == "get_retrieval_candidates"
    assert transport.last_body["p_dataset_id"] == str(dataset_id)
    assert transport.last_body["p_normalized_query_text"] == "blood pressure"


def test_finalize_retrieval_evaluation_run_sends_results_metrics_and_failures():
    transport = RecordingTransport(response_json=[{"out_status": "succeeded"}])
    client = make_client(transport)

    client.finalize_retrieval_evaluation_run(
        uuid.uuid4(), uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        results=[{"query_key": "q1"}], metrics=[{"metric_name": "recall_at_k"}], failures=[],
        artifact_bucket="artifacts", artifact_path="eval.json",
        artifact_sha256="6" * 64, artifact_size_bytes=20, artifact_media_type="application/json",
    )

    body = transport.last_body
    assert transport.last_function_name == "finalize_retrieval_evaluation_run"
    assert body["p_results"] == [{"query_key": "q1"}]
    assert body["p_failures"] == []


def test_fail_retrieval_evaluation_run_sends_the_run_id():
    transport = RecordingTransport(response_json=[{"out_status": "failed"}])
    client = make_client(transport)
    run_id = uuid.uuid4()

    client.fail_retrieval_evaluation_run(
        run_id, uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        error_code="retrieval_dataset_not_frozen", error_class="permanent", error_message_safe="not frozen",
    )

    assert transport.last_function_name == "fail_retrieval_evaluation_run"
    assert transport.last_body["p_run_id"] == str(run_id)


# -- embedding (migrations 0016/0017) ---------------------------------------


def test_document_embedding_context_lookup_uses_the_expected_function():
    transport = RecordingTransport(response_json=[{"out_chunk_id": str(uuid.uuid4())}])
    client = make_client(transport)

    rows = client.get_document_embedding_job_context(uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN)

    assert transport.last_function_name == "get_document_embedding_job_context"
    assert len(rows) == 1


def test_create_document_embedding_run_omits_a_null_chunking_review():
    transport = RecordingTransport(response_json=[{"out_embedding_run_id": str(uuid.uuid4())}])
    client = make_client(transport)

    client.create_document_embedding_run(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        chunking_run_id=uuid.uuid4(), chunking_review_id=None,
        embedding_configuration_id=uuid.uuid4(),
        chunk_manifest={"chunks": []}, chunk_manifest_sha256="7" * 64, total_chunk_count=0,
    )

    assert transport.last_function_name == "create_document_embedding_run"
    assert "p_chunking_review_id" not in transport.last_body


def test_record_document_chunk_embedding_sends_the_vector_literal_as_p_vector_value():
    transport = RecordingTransport(response_json=[{"out_chunk_embedding_id": str(uuid.uuid4())}])
    client = make_client(transport)
    chunk_id = uuid.uuid4()

    client.record_document_chunk_embedding(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        embedding_run_id=uuid.uuid4(), chunk_id=chunk_id,
        embedding_identity_sha256="8" * 64, input_text_checksum="9" * 64, input_token_count=12,
        vector_literal="[0.1,0.2]", vector_checksum="a" * 64, vector_norm=1.0,
    )

    body = transport.last_body
    assert transport.last_function_name == "record_document_chunk_embedding"
    assert body["p_vector_value"] == "[0.1,0.2]"
    assert body["p_chunk_id"] == str(chunk_id)
    assert body["p_provider_metadata_safe"] == {}


def test_finalize_and_fail_document_embedding_run_send_the_embedding_run_id():
    transport = RecordingTransport(response_json=[{"out_status": "succeeded"}])
    client = make_client(transport)
    embedding_run_id = uuid.uuid4()

    client.finalize_document_embedding_run(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        embedding_run_id=embedding_run_id,
        artifact_bucket="artifacts", artifact_path="embeddings.json",
        artifact_sha256="b" * 64, artifact_size_bytes=30, artifact_media_type="application/json",
    )
    assert transport.last_function_name == "finalize_document_embedding_run"
    assert transport.last_body["p_embedding_run_id"] == str(embedding_run_id)

    client.fail_document_embedding_run(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        embedding_run_id=embedding_run_id,
        error_code="embedding_provider_unavailable", error_class="transient", error_message_safe="unavailable",
    )
    assert transport.last_function_name == "fail_document_embedding_run"
    assert transport.last_body["p_error_class"] == "transient"


def test_query_embedding_wrappers_send_dataset_and_query_scope():
    transport = RecordingTransport(response_json=[{"out_query_embedding_id": str(uuid.uuid4())}])
    client = make_client(transport)
    dataset_id = uuid.uuid4()
    query_id = uuid.uuid4()

    client.get_query_embedding_job_context(uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN)
    assert transport.last_function_name == "get_query_embedding_job_context"

    client.record_query_embedding(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        dataset_id=dataset_id, query_id=query_id, embedding_configuration_id=uuid.uuid4(),
        embedding_identity_sha256="c" * 64, input_text_checksum="d" * 64, input_token_count=5,
        vector_literal="[1,0]", vector_checksum="e" * 64, vector_norm=1.0,
    )
    body = transport.last_body
    assert transport.last_function_name == "record_query_embedding"
    assert body["p_dataset_id"] == str(dataset_id)
    assert body["p_query_id"] == str(query_id)
    assert body["p_vector_value"] == "[1,0]"


def test_get_vector_search_candidates_sends_the_search_mode():
    transport = RecordingTransport(response_json=[{"out_corpus_item_id": str(uuid.uuid4())}])
    client = make_client(transport)

    rows = client.get_vector_search_candidates(
        uuid.uuid4(), "noor-worker-test-1", LEASE_TOKEN,
        dataset_id=uuid.uuid4(), query_id=uuid.uuid4(), search_mode="vector",
    )

    assert transport.last_function_name == "get_vector_search_candidates"
    assert transport.last_body["p_search_mode"] == "vector"
    assert len(rows) == 1


# -- lifecycle ---------------------------------------------------------------


def test_context_manager_closes_only_a_client_it_created():
    injected = httpx.Client(transport=httpx.MockTransport(RecordingTransport()))
    with OrchestrationClient(SUPABASE_URL, SERVICE_ROLE_KEY, http_client=injected) as client:
        assert client is not None
    assert injected.is_closed is False

    with OrchestrationClient(SUPABASE_URL, SERVICE_ROLE_KEY) as owning_client:
        internal = owning_client._client
    assert internal.is_closed is True


def test_trailing_slash_in_supabase_url_does_not_produce_a_double_slash():
    transport = RecordingTransport()
    client = OrchestrationClient(
        f"{SUPABASE_URL}/", SERVICE_ROLE_KEY, http_client=httpx.Client(transport=httpx.MockTransport(transport))
    )

    client.recover_expired_jobs()

    assert str(transport.requests[-1].url) == f"{SUPABASE_URL}/rest/v1/rpc/recover_expired_document_processing_jobs"
