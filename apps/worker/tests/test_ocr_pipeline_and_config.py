"""
Pipeline-level tests for app/ocr/pipeline.py and the pinned-identity guards
in app/ocr/config.py. tests/test_ocr_processor.py monkeypatches both pipeline
phases out to test orchestration; this file tests the phases themselves with a
fake renderer/provider and httpx.MockTransport standing in for Storage — so the
error-taxonomy translation (ExtractionError -> OcrError) and the artifact
construction/upload/verify sequence are covered without pypdfium2 rendering or
a real Tesseract subprocess.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import subprocess
import uuid
from pathlib import Path

import httpx
import pytest

from app.ocr import config as ocr_config
from app.ocr.config import (
    OCR_PROVIDER_VERSION,
    RENDERER_VERSION,
    TESSDATA_MODEL_SIZES,
    OcrConfiguration,
    assert_pinned_provider_version,
    assert_pinned_renderer_version,
    assert_pinned_tessdata_models,
)
from app.ocr.errors import OcrError
from app.ocr.models import OcrPageResult, RenderedPage
from app.ocr.pipeline import recognize_and_build_artifact, render_source_page

SUPABASE_URL = "https://example.supabase.co"
SERVICE_ROLE_KEY = "test-service-role-key"
PDF_BYTES = b"%PDF-1.7\nsynthetic fixture\n%%EOF\n"
PDF_SHA256 = hashlib.sha256(PDF_BYTES).hexdigest()

RENDERED = RenderedPage(image_bytes=b"fake-png-bytes", width_px=2481, height_px=3508, checksum="c" * 64)


class _FakeRenderer:
    name = "pypdfium2"
    version = RENDERER_VERSION

    def __init__(self) -> None:
        self.calls: list[dict] = []

    def render_page(self, pdf_path: Path, page_number: int, *, dpi: int, color_mode: str, image_format: str) -> RenderedPage:
        self.calls.append({
            "exists": pdf_path.is_file(),
            "page_number": page_number,
            "dpi": dpi,
            "color_mode": color_mode,
            "image_format": image_format,
        })
        return RENDERED


class _FakeProvider:
    name = "tesseract"
    version = OCR_PROVIDER_VERSION

    def __init__(self, result: OcrPageResult | None = None, error: Exception | None = None) -> None:
        self._result = result or _make_result()
        self._error = error
        self.calls: list[dict] = []

    def recognize(self, image_bytes: bytes, *, language_hints, configuration, tessdata_dir) -> OcrPageResult:
        self.calls.append({"image_bytes": image_bytes, "language_hints": list(language_hints), "tessdata_dir": tessdata_dir})
        if self._error is not None:
            raise self._error
        return self._result


def _make_result(confidence_summary: dict | None = None) -> OcrPageResult:
    return OcrPageResult(
        raw_text="Noor synthetic fixture\x0c",
        normalized_text="Noor synthetic fixture",
        character_count=22,
        word_count=3,
        text_checksum="d" * 64,
        confidence_summary=confidence_summary if confidence_summary is not None else {"average_confidence": 95.0},
        warnings=[],
        provider_metadata_safe={"oem": 3, "psm": 3},
    )


def _render(renderer: _FakeRenderer, handler, *, source_sha256: str = PDF_SHA256, source_size_bytes: int | None = None) -> RenderedPage:
    return render_source_page(
        supabase_url=SUPABASE_URL,
        service_role_key=SERVICE_ROLE_KEY,
        source_storage_bucket="guideline-originals",
        source_storage_path="org/doc.pdf",
        source_sha256=source_sha256,
        source_size_bytes=len(PDF_BYTES) if source_size_bytes is None else source_size_bytes,
        page_number=4,
        renderer=renderer,
        render_dpi=300,
        render_color_mode="rgb",
        render_image_format="png",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


def test_render_source_page_downloads_verifies_and_renders_the_requested_page():
    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == f"{SUPABASE_URL}/storage/v1/object/guideline-originals/org/doc.pdf"
        assert request.headers["apikey"] == SERVICE_ROLE_KEY
        return httpx.Response(200, content=PDF_BYTES)

    renderer = _FakeRenderer()
    rendered = _render(renderer, handler)

    assert rendered is RENDERED
    assert renderer.calls == [
        {"exists": True, "page_number": 4, "dpi": 300, "color_mode": "rgb", "image_format": "png"}
    ]


@pytest.mark.parametrize(
    ("handler_kwargs", "expected_error_code"),
    [
        ({"status_code": 404}, "source_object_missing"),
        ({"status_code": 500}, "source_object_missing"),
        ({"content": b"not-a-pdf"}, "invalid_pdf_signature"),
    ],
)
def test_render_source_page_translates_download_failures_into_ocr_errors(handler_kwargs, expected_error_code):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(handler_kwargs.get("status_code", 200), content=handler_kwargs.get("content", b""))

    with pytest.raises(OcrError) as excinfo:
        _render(_FakeRenderer(), handler)

    assert excinfo.value.error_code == expected_error_code


def test_render_source_page_translates_a_checksum_mismatch_into_a_terminal_ocr_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=PDF_BYTES)

    with pytest.raises(OcrError) as excinfo:
        _render(_FakeRenderer(), handler, source_sha256="f" * 64)

    assert excinfo.value.error_code == "source_checksum_mismatch"
    assert excinfo.value.retryable is False


def test_render_source_page_translates_a_size_mismatch_into_a_terminal_ocr_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=PDF_BYTES)

    with pytest.raises(OcrError) as excinfo:
        _render(_FakeRenderer(), handler, source_size_bytes=len(PDF_BYTES) + 1)

    assert excinfo.value.error_code == "source_size_mismatch"


class _StorageDouble:
    """Accepts one artifact upload and serves it back for verification."""

    def __init__(self, *, upload_status: int = 200, verify_status: int = 200, corrupt: bool = False) -> None:
        self.uploaded: bytes | None = None
        self.upload_path: str | None = None
        self._upload_status = upload_status
        self._verify_status = verify_status
        self._corrupt = corrupt

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            self.uploaded = request.content
            self.upload_path = request.url.path
            assert request.headers["x-upsert"] == "true"
            return httpx.Response(self._upload_status, json={})
        body = b'{"tampered":true}' if self._corrupt else (self.uploaded or b"")
        return httpx.Response(self._verify_status, content=body)


def _recognize(provider: _FakeProvider, storage: _StorageDouble, *, organization_id: str, source_document_id: str):
    return recognize_and_build_artifact(
        rendered=RENDERED,
        source_document_id=source_document_id,
        source_sha256=PDF_SHA256,
        organization_id=organization_id,
        extraction_run_id=str(uuid.uuid4()),
        page_number=4,
        native_page_checksum="b" * 64,
        pipeline_version="controlled-page-ocr-v1",
        renderer_name="pypdfium2",
        renderer_version=RENDERER_VERSION,
        render_configuration_version="1",
        render_dpi=300,
        render_color_mode="rgb",
        render_image_format="png",
        provider=provider,
        model_identifier="tessdata_fast",
        model_version="87416418657359cb625c412a48b6e1d6d41c29bd",
        ocr_configuration_version="1",
        language_hints=["eng", "ara"],
        configuration=OcrConfiguration(),
        tessdata_dir=Path("/nonexistent/tessdata"),
        supabase_url=SUPABASE_URL,
        service_role_key=SERVICE_ROLE_KEY,
        http_client=httpx.Client(transport=httpx.MockTransport(storage)),
    )


def test_recognize_and_build_artifact_uploads_a_content_addressed_artifact():
    organization_id = str(uuid.uuid4())
    source_document_id = str(uuid.uuid4())
    provider = _FakeProvider()
    storage = _StorageDouble()

    outcome = _recognize(provider, storage, organization_id=organization_id, source_document_id=source_document_id)

    assert provider.calls[0]["image_bytes"] == RENDERED.image_bytes
    assert storage.uploaded == outcome.artifact_bytes
    assert outcome.artifact_sha256 == hashlib.sha256(outcome.artifact_bytes).hexdigest()
    assert outcome.storage_bucket == "guideline-processed"
    assert outcome.storage_path == (
        f"{organization_id}/guideline-ocr/{source_document_id}/page-4/"
        f"controlled-page-ocr-v1/tesseract-{OCR_PROVIDER_VERSION}/{outcome.artifact_sha256}.json"
    )
    assert storage.upload_path is not None and storage.upload_path.endswith(outcome.storage_path)


def test_the_uploaded_artifact_records_render_identity_but_never_the_image_bytes_or_raw_text():
    provider = _FakeProvider()
    storage = _StorageDouble()

    outcome = _recognize(provider, storage, organization_id=str(uuid.uuid4()), source_document_id=str(uuid.uuid4()))
    artifact = json.loads(outcome.artifact_bytes)

    assert artifact["render"]["page_image_sha256"] == RENDERED.checksum
    assert artifact["render"]["render_dpi"] == 300
    assert artifact["ocr"]["language_hints"] == ["eng", "ara"]
    assert artifact["result"]["normalized_text"] == "Noor synthetic fixture"
    assert "raw_text" not in artifact["result"]
    assert b"fake-png-bytes" not in outcome.artifact_bytes


def test_a_provider_error_propagates_unchanged_and_nothing_is_uploaded():
    storage = _StorageDouble()
    provider = _FakeProvider(error=OcrError("ocr_provider_error", "the OCR provider failed"))

    with pytest.raises(OcrError) as excinfo:
        _recognize(provider, storage, organization_id=str(uuid.uuid4()), source_document_id=str(uuid.uuid4()))

    assert excinfo.value.error_code == "ocr_provider_error"
    assert storage.uploaded is None


def test_an_unserializable_confidence_summary_is_reported_as_artifact_serialization_failed():
    provider = _FakeProvider(result=_make_result(confidence_summary={"per_word": {1, 2, 3}}))
    storage = _StorageDouble()

    with pytest.raises(OcrError) as excinfo:
        _recognize(provider, storage, organization_id=str(uuid.uuid4()), source_document_id=str(uuid.uuid4()))

    assert excinfo.value.error_code == "artifact_serialization_failed"
    assert storage.uploaded is None


def test_an_upload_rejection_is_reported_as_artifact_upload_failed():
    storage = _StorageDouble(upload_status=507)

    with pytest.raises(OcrError) as excinfo:
        _recognize(_FakeProvider(), storage, organization_id=str(uuid.uuid4()), source_document_id=str(uuid.uuid4()))

    assert excinfo.value.error_code == "artifact_upload_failed"
    assert excinfo.value.retryable is True


def test_stored_bytes_that_differ_from_what_was_sent_are_reported_as_a_checksum_mismatch():
    storage = _StorageDouble(corrupt=True)

    with pytest.raises(OcrError) as excinfo:
        _recognize(_FakeProvider(), storage, organization_id=str(uuid.uuid4()), source_document_id=str(uuid.uuid4()))

    assert excinfo.value.error_code == "artifact_checksum_mismatch"


# -- pinned identity guards (app/ocr/config.py) ------------------------------


def test_assert_pinned_renderer_version_accepts_the_pinned_version_and_rejects_any_other(monkeypatch):
    monkeypatch.setattr(importlib.metadata, "version", lambda name: RENDERER_VERSION)
    assert_pinned_renderer_version()

    monkeypatch.setattr(importlib.metadata, "version", lambda name: "9.9.9")
    with pytest.raises(RuntimeError, match="does not match the pinned"):
        assert_pinned_renderer_version()


def _completed(stdout: str) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=["tesseract", "--version"], returncode=0, stdout=stdout, stderr="")


def test_assert_pinned_provider_version_accepts_both_tesseract_version_spellings(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: _completed(f"tesseract {OCR_PROVIDER_VERSION}\n"))
    assert_pinned_provider_version()

    monkeypatch.setattr(subprocess, "run", lambda *a, **k: _completed(f"tesseract v{OCR_PROVIDER_VERSION}\n"))
    assert_pinned_provider_version()


def test_assert_pinned_provider_version_rejects_a_different_version_and_a_missing_binary(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: _completed("tesseract 4.1.1\n"))
    with pytest.raises(RuntimeError, match="does not match the pinned"):
        assert_pinned_provider_version()

    def missing_binary(*args, **kwargs):
        raise FileNotFoundError("tesseract")

    monkeypatch.setattr(subprocess, "run", missing_binary)
    with pytest.raises(RuntimeError, match="not installed or not on PATH"):
        assert_pinned_provider_version()


def test_assert_pinned_provider_version_handles_a_version_reported_on_stderr(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr=f"tesseract {OCR_PROVIDER_VERSION}\n"),
    )
    assert_pinned_provider_version()


def _write_models(directory: Path, checksums: dict[str, str]) -> None:
    for language, content in checksums.items():
        (directory / f"{language}.traineddata").write_bytes(content.encode("utf-8"))


def test_assert_pinned_tessdata_models_accepts_models_matching_the_pinned_size_and_checksum(monkeypatch, tmp_path):
    contents = {"eng": "eng-model-bytes", "ara": "ara-model-bytes"}
    _write_models(tmp_path, contents)
    monkeypatch.setattr(ocr_config, "TESSDATA_MODEL_SIZES", {lang: len(body) for lang, body in contents.items()})
    monkeypatch.setattr(
        ocr_config,
        "TESSDATA_MODEL_CHECKSUMS",
        {lang: hashlib.sha256(body.encode("utf-8")).hexdigest() for lang, body in contents.items()},
    )

    assert_pinned_tessdata_models(tmp_path)


def test_assert_pinned_tessdata_models_rejects_a_missing_model(tmp_path):
    with pytest.raises(RuntimeError, match="pinned tessdata model missing"):
        assert_pinned_tessdata_models(tmp_path)


def test_assert_pinned_tessdata_models_rejects_a_wrong_size_model(tmp_path):
    for language in TESSDATA_MODEL_SIZES:
        (tmp_path / f"{language}.traineddata").write_bytes(b"too-short")

    with pytest.raises(RuntimeError, match="size does not match"):
        assert_pinned_tessdata_models(tmp_path)


def test_assert_pinned_tessdata_models_rejects_a_right_size_wrong_content_model(monkeypatch, tmp_path):
    contents = {"eng": "eng-model-bytes", "ara": "ara-model-bytes"}
    _write_models(tmp_path, contents)
    monkeypatch.setattr(ocr_config, "TESSDATA_MODEL_SIZES", {lang: len(body) for lang, body in contents.items()})
    monkeypatch.setattr(ocr_config, "TESSDATA_MODEL_CHECKSUMS", {lang: "0" * 64 for lang in contents})

    with pytest.raises(RuntimeError, match="checksum does not match"):
        assert_pinned_tessdata_models(tmp_path)
