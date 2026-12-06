"""Tests for factual support of AI-generated record claims."""

from pathlib import Path

import pytest

from backend.app.fixture_repository import FixtureRepository
from backend.app.librarian_service import (
    UnsupportedClaim,
    collect_patient_sources,
    validate_supported_claims,
)


FIXTURES = Path(__file__).resolve().parents[2] / "B03" / "fixtures"


def get_avery_source():
    repository = FixtureRepository(FIXTURES)
    sources = collect_patient_sources(repository, "pat_001")

    return next(
        source for source in sources
        if source["record_id"] == "rx_001"
    )


def make_draft(claim_text, source_id):
    return {
        "status": "answered",
        "answer": claim_text,
        "claims": [
            {
                "text": claim_text,
                "source_ids": [source_id],
            }
        ],
        "missing_information": [],
    }


def test_correct_fill_date_is_supported():
    source = get_avery_source()

    draft = make_draft(
        "Next fill date is 2027-11-02.",
        source["id"],
    )

    validate_supported_claims(draft, [source])


def test_incorrect_fill_date_is_rejected():
    source = get_avery_source()

    draft = make_draft(
        "Next fill date is 2027-12-31.",
        source["id"],
    )

    with pytest.raises(UnsupportedClaim):
        validate_supported_claims(draft, [source])


def test_unsupported_clinical_advice_is_rejected():
    source = get_avery_source()

    draft = make_draft(
        "The patient should double their medication dose.",
        source["id"],
    )

    with pytest.raises(UnsupportedClaim):
        validate_supported_claims(draft, [source])
