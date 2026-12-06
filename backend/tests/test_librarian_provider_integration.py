"""Exercise FastAPI through the real adapter with mocked HTTP."""

import json
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.app.groq_adapter import generate_draft
from backend.app.main import app


URL = "/api/v1/librarian/query"
QUESTION = "What next fill date is recorded?"
VALID_CLAIM = "Next fill date is 2027-11-02."


def call_api(monkeypatch, handler):
    monkeypatch.setenv("PHARMACY_DATA_BACKEND", "fixtures")

    transport = httpx.MockTransport(handler)

    def send_to_adapter(question, sources):
        return generate_draft(
            question,
            sources,
            api_key="synthetic-test-key",
            transport=transport,
        )

    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=send_to_adapter,
    ):
        return TestClient(app).post(
            URL,
            json={
                "patient_id": "pat_001",
                "question": QUESTION,
            },
        )


def provider_response(statement, source_id):
    draft = {
        "status": "answered",
        "answer": statement,
        "claims": [
            {
                "text": statement,
                "source_ids": [source_id],
            }
        ],
        "missing_information": [],
    }

    return httpx.Response(
        200,
        json={
            "choices": [
                {
                    "message": {
                        "content": json.dumps(draft),
                    }
                }
            ]
        },
    )


def test_real_adapter_mocked_http_success(monkeypatch):
    calls = []

    def handler(request):
        payload = json.loads(request.content)
        data = json.loads(payload["messages"][1]["content"])

        assert payload["model"] == "openai/gpt-oss-20b"
        assert payload["reasoning_effort"] == "low"
        assert payload["response_format"]["json_schema"]["strict"]

        assert len(data["sources"]) == 1

        source = data["sources"][0]

        assert source["allowed_claims"] == [VALID_CLAIM]
        assert source["id"] == "rec_001"
        assert "rx_002" not in json.dumps(data)
        assert "shp_003" not in json.dumps(data)

        calls.append(request)

        return provider_response(VALID_CLAIM, source["id"])

    response = call_api(monkeypatch, handler)

    assert len(calls) == 1
    assert response.status_code == 200, response.text

    result = response.json()

    assert result["status"] == "answered"
    assert result["answer"] == VALID_CLAIM
    assert result["sources"][0]["record_id"] == "rx_001"
    assert result["is_fictional"] is True


def test_real_adapter_mocked_http_incorrect_fact(monkeypatch):
    def handler(request):
        payload = json.loads(request.content)
        data = json.loads(payload["messages"][1]["content"])

        source_id = data["sources"][0]["id"]

        return provider_response(
            "Next fill date is 2027-12-31.",
            source_id,
        )

    response = call_api(monkeypatch, handler)

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "INVALID_AI_OUTPUT"
    assert "2027-12-31" not in response.text


def test_real_adapter_mocked_http_rate_limit(monkeypatch):
    def handler(request):
        return httpx.Response(
            429,
            json={"error": "Synthetic rate limit"},
        )

    response = call_api(monkeypatch, handler)

    assert response.status_code == 503

    error = response.json()["error"]

    assert error["code"] == "PROVIDER_UNAVAILABLE"
    assert error["retryable"] is True
    assert "Synthetic rate limit" not in response.text
