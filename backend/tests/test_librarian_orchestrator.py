"""Integration tests for B03 librarian orchestration."""

import json
from pathlib import Path

import pytest
from jsonschema import FormatChecker, validate

from backend.app.fixture_repository import FixtureRepository
from backend.app.librarian_orchestrator import build_librarian_response
from backend.app.librarian_service import (
    UnknownPatient,
    UnsupportedClaim,
    _parse_evidence_fields,
)


ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = FixtureRepository(ROOT / "B03" / "fixtures")

OPENAPI = json.loads(
    (ROOT / "B03" / "contracts" / "openapi.json")
    .read_text(encoding="utf-8-sig")
)

RESPONSE_SCHEMA = {
    "$ref": "#/components/schemas/LibrarianResponse",
    "components": OPENAPI["components"],
}


def check_contract(response):
    validate(
        instance=response,
        schema=RESPONSE_SCHEMA,
        format_checker=FormatChecker(),
    )


def make_draft(statement, source_id):
    return {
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


def no_model(*args):
    raise AssertionError("The model must not be called")


def test_successful_fill_date_answer():
    def mock_model(question, sources):
        assert len(sources) == 1
        assert sources[0]["record_id"] == "rx_001"

        return make_draft(
            "Next fill date is 2027-11-02.",
            sources[0]["id"],
        )

    response = build_librarian_response(
        REPOSITORY,
        "pat_001",
        "What next fill date is recorded?",
        generator=mock_model,
    )

    check_contract(response)

    assert response["status"] == "answered"
    assert response["insufficient_evidence"] is False
    assert response["pharmacist_review_required"] is False
    assert response["claims"][0]["source_ids"] == [
        response["sources"][0]["id"]
    ]


def test_missing_record_returns_safe_response():
    response = build_librarian_response(
        REPOSITORY,
        "pat_005",
        "What next fill date is recorded?",
        generator=no_model,
    )

    check_contract(response)

    assert response["status"] == "insufficient_evidence"
    assert response["claims"] == []
    assert response["missing_information"]


def test_clinical_question_requires_pharmacist():
    response = build_librarian_response(
        REPOSITORY,
        "pat_004",
        "Should the patient double their medication dose?",
        generator=no_model,
    )

    check_contract(response)

    assert response["pharmacist_review_required"] is True
    assert response["review_reasons"]
    assert response["status"] == "insufficient_evidence"


def test_existing_review_flag_is_preserved():
    def mock_model(question, sources):
        record = _parse_evidence_fields(sources[0]["excerpt"])

        return make_draft(
            f"Prescription status is {record['status']}.",
            sources[0]["id"],
        )

    response = build_librarian_response(
        REPOSITORY,
        "pat_004",
        "What prescription status is recorded?",
        generator=mock_model,
    )

    check_contract(response)

    assert response["status"] == "answered"
    assert response["pharmacist_review_required"] is True


def test_incorrect_generated_fact_is_rejected():
    def mock_model(question, sources):
        return make_draft(
            "Next fill date is 2027-12-31.",
            sources[0]["id"],
        )

    with pytest.raises(UnsupportedClaim):
        build_librarian_response(
            REPOSITORY,
            "pat_001",
            "What next fill date is recorded?",
            generator=mock_model,
        )


def test_extra_unverified_answer_text_is_rejected():
    def mock_model(question, sources):
        draft = make_draft(
            "Next fill date is 2027-11-02.",
            sources[0]["id"],
        )
        draft["answer"] += " Delivery is guaranteed."

        return draft

    with pytest.raises(UnsupportedClaim):
        build_librarian_response(
            REPOSITORY,
            "pat_001",
            "What next fill date is recorded?",
            generator=mock_model,
        )


def test_model_insufficient_evidence_is_safe():
    def mock_model(question, sources):
        return {
            "status": "insufficient_evidence",
            "answer": "Not verified.",
            "claims": [],
            "missing_information": ["Confirmation unavailable"],
        }

    response = build_librarian_response(
        REPOSITORY,
        "pat_001",
        "What next fill date is recorded?",
        generator=mock_model,
    )

    check_contract(response)

    assert response["status"] == "insufficient_evidence"
    assert response["claims"] == []


def test_unknown_patient_is_rejected():
    with pytest.raises(UnknownPatient):
        build_librarian_response(
            REPOSITORY,
            "pat_999",
            "What next fill date is recorded?",
            generator=no_model,
        )
