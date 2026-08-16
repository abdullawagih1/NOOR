"""
Startup-wiring tests for app/main.py's lifespan: which processor each
WORKER_PROCESSING_MODE selects, that the pinned-identity guards run before
any job is claimed, that the polling loop only starts when Supabase
credentials are present, and that shutdown stops the loop and closes the
client. tests/test_main.py covers the HTTP surface; nothing covered the
mode-selection wiring, which is where a mis-wired deployment would surface
as "the wrong pipeline silently processed the queue".

Every factory, the model provider, and WorkerLoop itself are replaced with
recording doubles — no model is loaded, no thread does real work, and no
request reaches Supabase.
"""
from __future__ import annotations

import threading

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.settings import Settings

FACTORY_NAMES_BY_MODE = {
    "extraction": "make_extraction_processor",
    "ocr": "make_ocr_processor",
    "chunking": "make_chunking_processor",
    "retrieval_evaluation": "make_retrieval_evaluation_processor",
    "document_embedding": "make_embedding_processor",
    "query_embedding_generation": "make_query_embedding_processor",
}


class _FakeWorkerLoop:
    instances: list["_FakeWorkerLoop"] = []

    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.stopped = threading.Event()
        self.entered = threading.Event()
        _FakeWorkerLoop.instances.append(self)

    def run_forever(self) -> None:
        self.entered.set()
        self.stopped.wait(timeout=10)

    def stop(self) -> None:
        self.stopped.set()


class _FakeEmbeddingProvider:
    def __init__(self, *, provider_version: str) -> None:
        self.provider_version = provider_version


@pytest.fixture
def wiring(monkeypatch):
    """Replaces every processor factory, the guards, the model provider and
    WorkerLoop with doubles, and records which of them the lifespan used."""
    _FakeWorkerLoop.instances = []
    used: dict[str, object] = {"factories": [], "guards": []}

    for mode, factory_name in FACTORY_NAMES_BY_MODE.items():
        def record_factory(*args, _name=factory_name, **kwargs):
            used["factories"].append(_name)
            return lambda job, heartbeat: None

        monkeypatch.setattr(main_module, factory_name, record_factory)

    for guard_name in (
        "assert_pinned_extractor_version",
        "assert_pinned_renderer_version",
        "assert_pinned_provider_version",
        "assert_pinned_tessdata_models",
    ):
        def record_guard(*args, _name=guard_name, **kwargs):
            used["guards"].append(_name)

        monkeypatch.setattr(main_module, guard_name, record_guard)

    monkeypatch.setattr(main_module, "SentenceTransformerProvider", _FakeEmbeddingProvider)
    monkeypatch.setattr(main_module, "_sentence_transformers_version", lambda: "5.1.2")
    monkeypatch.setattr(main_module, "WorkerLoop", _FakeWorkerLoop)
    return used


def _use_settings(monkeypatch, **overrides) -> Settings:
    settings = Settings(
        worker_internal_token="x" * 32,
        worker_instance_id="noor-worker-lifespan-test",
        **overrides,
    )
    monkeypatch.setattr(main_module, "settings", settings)
    return settings


def _run_lifespan() -> None:
    with TestClient(main_module.app) as client:
        assert client.get("/ready").status_code == 200


@pytest.mark.parametrize(("mode", "factory_name"), sorted(FACTORY_NAMES_BY_MODE.items()))
def test_each_processing_mode_wires_its_own_processor(monkeypatch, wiring, mode, factory_name):
    _use_settings(
        monkeypatch,
        worker_processing_mode=mode,
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="test-service-role-key",
    )

    _run_lifespan()

    assert wiring["factories"] == [factory_name]
    assert len(_FakeWorkerLoop.instances) == 1
    loop = _FakeWorkerLoop.instances[0]
    assert callable(loop.kwargs["processor"])
    assert loop.kwargs["worker_instance_id"] == "noor-worker-lifespan-test"
    assert loop.stopped.is_set()  # shutdown stopped the loop


def test_noop_mode_starts_the_loop_with_the_default_processor(monkeypatch, wiring):
    _use_settings(
        monkeypatch,
        worker_processing_mode="noop",
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="test-service-role-key",
    )

    _run_lifespan()

    assert wiring["factories"] == []
    assert "processor" not in _FakeWorkerLoop.instances[0].kwargs


def test_ocr_mode_runs_every_pinned_identity_guard_before_starting(monkeypatch, wiring):
    _use_settings(
        monkeypatch,
        worker_processing_mode="ocr",
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="test-service-role-key",
        worker_enabled_job_types="document_ocr",
    )

    _run_lifespan()

    assert wiring["guards"] == [
        "assert_pinned_renderer_version",
        "assert_pinned_provider_version",
        "assert_pinned_tessdata_models",
    ]
    assert _FakeWorkerLoop.instances[0].kwargs["job_types"] == ["document_ocr"]


def test_extraction_mode_runs_the_extractor_guard(monkeypatch, wiring):
    _use_settings(
        monkeypatch,
        worker_processing_mode="extraction",
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="test-service-role-key",
    )

    _run_lifespan()

    assert wiring["guards"] == ["assert_pinned_extractor_version"]


def test_a_failing_pinned_identity_guard_prevents_startup(monkeypatch, wiring):
    _use_settings(
        monkeypatch,
        worker_processing_mode="extraction",
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="test-service-role-key",
    )

    def failing_guard() -> None:
        raise RuntimeError("Installed pypdf version does not match the pinned PDF_EXTRACTOR_VERSION")

    monkeypatch.setattr(main_module, "assert_pinned_extractor_version", failing_guard)

    with pytest.raises(RuntimeError, match="does not match the pinned"):
        _run_lifespan()

    assert _FakeWorkerLoop.instances == []


def test_missing_supabase_credentials_leave_the_loop_stopped(monkeypatch, wiring, caplog):
    _use_settings(monkeypatch, worker_processing_mode="chunking")

    with caplog.at_level("WARNING", logger="noor.worker"):
        _run_lifespan()

    assert _FakeWorkerLoop.instances == []
    assert wiring["factories"] == []
    assert "the orchestration polling loop will not start" in caplog.text


def test_disabled_mode_never_touches_supabase_even_when_credentials_are_present(monkeypatch, wiring):
    _use_settings(
        monkeypatch,
        worker_processing_mode="disabled",
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="test-service-role-key",
    )

    _run_lifespan()

    assert _FakeWorkerLoop.instances == []
    assert wiring["factories"] == []


def test_ready_reports_the_configured_mode_and_a_live_loop_while_running(monkeypatch, wiring):
    _use_settings(
        monkeypatch,
        worker_processing_mode="chunking",
        supabase_url="https://example.supabase.co",
        supabase_service_role_key="test-service-role-key",
        worker_enabled_job_types="document_chunking",
    )

    with TestClient(main_module.app) as client:
        body = client.get("/ready").json()

    assert body["orchestration_processing_mode"] == "chunking"
    assert body["orchestration_loop_running"] is True
