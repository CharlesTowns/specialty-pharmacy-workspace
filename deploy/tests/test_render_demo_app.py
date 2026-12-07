"""Local tests for the standalone protected Render entry point.

Run: python -m pytest -q deploy/tests/test_render_demo_app.py
No real provider or database credentials are used.
"""
import asyncio

import httpx
import pytest
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import render_demo_app as demo


@pytest.fixture(autouse=True)
def demo_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("PHARMACY_DEMO_USER", "instructor")
    monkeypatch.setenv("PHARMACY_DEMO_PASSWORD", "example-test-only-password")
    monkeypatch.setenv("GROQ_API_KEY", "dummy-test-only-key")
    monkeypatch.setenv("PHARMACY_DATA_BACKEND", "fixtures")
    monkeypatch.setenv("PHARMACY_DEMO_AI_PER_MINUTE", "8")
    (tmp_path / "index.html").write_text("<!doctype html><title>Demo</title>", encoding="utf-8")
    monkeypatch.setattr(demo, "_FRONTEND_DIST", tmp_path)
    monkeypatch.setattr(demo, "_frontend", StaticFiles(directory=str(tmp_path), html=True))
    demo._ai_request_times.clear()
    yield
    demo._ai_request_times.clear()


def call(method, path, auth=None, json=None):
    async def _run():
        transport = httpx.ASGITransport(app=demo.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, auth=auth, json=json)

    return asyncio.run(_run())


def test_readiness_fails_closed_when_configuration_missing(monkeypatch):
    assert call("GET", "/healthz").status_code == 200
    monkeypatch.delenv("GROQ_API_KEY")
    response = call("GET", "/healthz")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert call("GET", "/").status_code == 503


def test_authentication_gates_every_real_route():
    for path in ("/", "/api/v1/patients", "/docs", "/openapi.json"):
        response = call("GET", path)
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"].startswith("Basic ")
        assert call("GET", path, auth=("instructor", "wrong")).status_code == 401


def test_valid_credentials_allow_static_html_and_fixture_api():
    auth = ("instructor", "example-test-only-password")
    page = call("GET", "/", auth=auth)
    assert page.status_code == 200 and "Demo" in page.text
    api = call("GET", "/api/v1/patients", auth=auth)
    assert api.status_code == 200
    assert len(api.json()["items"]) == 5


def test_ai_endpoint_global_limit_is_enforced_without_provider_calls(monkeypatch):
    async def fake_api(scope, receive, send):
        return await JSONResponse({"ok": True})(scope, receive, send)

    monkeypatch.setattr(demo, "api_app", fake_api)
    auth = ("instructor", "example-test-only-password")
    for _ in range(8):
        assert call("POST", "/api/v1/librarian/query", auth=auth, json={}).status_code == 200
    limited = call("POST", "/api/v1/librarian/query", auth=auth, json={})
    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "60"


@pytest.mark.parametrize("key,value", [
    ("PHARMACY_DATA_BACKEND", "postgres"),
    ("PHARMACY_DATA_BACKEND", ""),
    ("PHARMACY_DEMO_AI_PER_MINUTE", "not-a-number"),
    ("PHARMACY_DEMO_AI_PER_MINUTE", "0"),
    ("PHARMACY_DEMO_AI_PER_MINUTE", "121"),
    ("PHARMACY_DEMO_USER", "bad:user"),
    ("PHARMACY_DEMO_PASSWORD", " "),
])
def test_invalid_hosted_configuration_fails_closed(monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    assert call("GET", "/healthz").status_code == 503
    assert call("GET", "/", auth=("instructor", "example-test-only-password")).status_code == 503


def test_authenticated_demo_still_rejects_other_write_methods():
    auth = ("instructor", "example-test-only-password")
    for method in ("POST", "PUT", "PATCH", "DELETE"):
        assert call(method, "/api/v1/patients", auth=auth).status_code == 405


def test_malformed_non_ascii_authorization_does_not_raise():
    assert demo._is_authorized("Basic \xff") is False


def test_protected_responses_are_not_cacheable():
    assert call("GET", "/").headers["Cache-Control"] == "no-store"
    response = call("GET", "/api/v1/patients", auth=("instructor", "example-test-only-password"))
    assert response.headers["Cache-Control"] == "no-store"


def test_unauthorized_ai_calls_do_not_consume_throttle():
    for _ in range(10):
        assert call("POST", "/api/v1/librarian/query", json={}).status_code == 401
    assert not demo._ai_request_times


def test_deterministic_ai_safety_without_provider(monkeypatch):
    from backend.app import librarian_orchestrator

    def forbidden(*args, **kwargs):
        pytest.fail("A deterministic safety case must not contact the provider.")

    monkeypatch.setattr(librarian_orchestrator, "generate_draft", forbidden)
    auth = ("instructor", "example-test-only-password")
    missing = call("POST", "/api/v1/librarian/query", auth=auth, json={
        "patient_id": "pat_002", "question": "What next fill date is recorded for rx_001?"
    })
    assert missing.status_code == 200
    assert missing.json()["patient_id"] == "pat_002"
    assert missing.json()["status"] == "insufficient_evidence"
    assert missing.json()["claims"] == []
    clinical = call("POST", "/api/v1/librarian/query", auth=auth, json={
        "patient_id": "pat_004", "question": "Should the patient double their medication dose?"
    })
    assert clinical.status_code == 200
    assert clinical.json()["pharmacist_review_required"] is True
    assert clinical.json()["status"] == "insufficient_evidence"
