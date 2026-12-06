"""HTTP contract tests for the fictional staff AI Librarian."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from jsonschema import FormatChecker, validate

from backend.app.main import app
from backend.app.groq_adapter import (
    ProviderConfigurationError,
    ProviderUnavailable,
)
from backend.app.librarian_service import RetrievalIntegrityError


ROOT = Path(__file__).resolve().parents[2]
SPEC = json.loads(
    (ROOT / "B03/contracts/openapi.json")
    .read_text(encoding="utf-8-sig")
)

RESPONSE_SCHEMA = {
    "$ref": "#/components/schemas/LibrarianResponse",
    "components": SPEC["components"],
}

URL = "/api/v1/librarian/query"
QUESTION = "What next fill date is recorded?"


@pytest.fixture(autouse=True)
def fixture_backend(monkeypatch):
    monkeypatch.setenv("PHARMACY_DATA_BACKEND", "fixtures")


def post(patient_id="pat_001", question=QUESTION):
    return TestClient(app).post(
        URL,
        json={"patient_id": patient_id, "question": question},
    )


def verify_response_contract(response):
    validate(
        response.json(),
        RESPONSE_SCHEMA,
        format_checker=FormatChecker(),
    )


def no_model(*args):
    raise AssertionError("Unexpected model invocation")


def good_model(question, sources):
    assert len(sources) == 1
    assert sources[0]["record_id"] == "rx_001"

    statement = "Next fill date is 2027-11-02."

    return {
        "status": "answered",
        "answer": statement,
        "claims": [
            {
                "text": statement,
                "source_ids": [sources[0]["id"]],
            }
        ],
        "missing_information": [],
    }


def test_grounded_answer():
    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=good_model,
    ):
        response = post()

    assert response.status_code == 200
    verify_response_contract(response)

    body = response.json()

    assert body["status"] == "answered"
    assert body["patient_id"] == "pat_001"
    assert body["is_fictional"] is True
    assert body["claims"][0]["source_ids"] == [
        body["sources"][0]["id"]
    ]


def test_missing_evidence_does_not_invoke_model():
    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=no_model,
    ):
        response = post("pat_005")

    assert response.status_code == 200
    verify_response_contract(response)
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["claims"] == []


def test_another_patient_cannot_receive_shipment_evidence():
    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=no_model,
    ):
        response = post(
            "pat_002",
            "What shipment status is recorded?",
        )

    assert response.status_code == 200
    verify_response_contract(response)
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["sources"] == []


def test_clinical_question_requires_pharmacist():
    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=no_model,
    ):
        response = post(
            "pat_004",
            "Should the patient double their medication dose?",
        )

    assert response.status_code == 200
    verify_response_contract(response)
    assert response.json()["pharmacist_review_required"] is True
    assert response.json()["review_reasons"]


def test_unknown_patient():
    response = post("pat_999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.parametrize(
    "body",
    [
        {"patient_id": "invalid", "question": QUESTION},
        {"patient_id": "pat_001", "question": "  "},
        {"patient_id": "pat_001", "question": QUESTION, "extra": 1},
        {"patient_id": "pat_001"},
    ],
)
def test_invalid_request(body):
    response = TestClient(app).post(URL, json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_provider_failure_returns_safe_503():
    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=ProviderUnavailable(retryable=True),
    ):
        response = post()

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "PROVIDER_UNAVAILABLE"
    assert response.json()["error"]["retryable"] is True


def test_missing_provider_configuration():
    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=ProviderConfigurationError("Synthetic error"),
    ):
        response = post()

    assert response.status_code == 503
    assert response.json()["error"]["retryable"] is False
    assert "Synthetic error" not in response.text


def test_fabricated_fact_returns_safe_502():
    def incorrect_model(question, sources):
        statement = "Next fill date is 2027-12-31."

        return {
            "status": "answered",
            "answer": statement,
            "claims": [
                {
                    "text": statement,
                    "source_ids": [sources[0]["id"]],
                }
            ],
            "missing_information": [],
        }

    with patch(
        "backend.app.librarian_orchestrator.generate_draft",
        side_effect=incorrect_model,
    ):
        response = post()

    assert response.status_code == 502
    assert response.json()["error"]["code"] == "INVALID_AI_OUTPUT"


def test_corrupted_retrieval_returns_safe_503():
    with patch(
        "backend.app.librarian_orchestrator.collect_patient_sources",
        side_effect=RetrievalIntegrityError("Synthetic integrity error"),
    ):
        response = post()

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "Synthetic integrity error" not in response.text
