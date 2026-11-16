"""Regression tests for explicit IDs and opaque resource identifiers."""

from copy import deepcopy
from pathlib import Path

from backend.app.fixture_repository import FixtureRepository
from backend.app.librarian_orchestrator import build_librarian_response


FIXTURES = Path(__file__).resolve().parents[2] / "B03" / "fixtures"
BASE = FixtureRepository(FIXTURES)


def no_model(*args):
    raise AssertionError("The model must not be called when evidence is missing")


def first_allowed_claim(_question, sources):
    assert len(sources) == 1
    source = sources[0]
    statement = source["allowed_claims"][0]
    return {
        "status": "answered",
        "answer": statement,
        "claims": [{"text": statement, "source_ids": [source["id"]]}],
        "missing_information": [],
    }


class ModifiedRepository:
    """Return synthetic in-memory changes without modifying fixture files."""

    def __init__(self, transform):
        self.transform = transform

    def list_records(self, resource, patient_id=None):
        rows = deepcopy(BASE.list_records(resource, patient_id=patient_id))
        return self.transform(resource, rows)


def test_foreign_prescription_id_fails_closed_without_model():
    result = build_librarian_response(
        BASE,
        "pat_001",
        "What next fill date is recorded for rx_003?",
        generator=no_model,
    )

    assert result["status"] == "insufficient_evidence"
    assert result["claims"] == []
    assert result["sources"] == []


def test_missing_prescription_id_fails_closed_without_model():
    result = build_librarian_response(
        BASE,
        "pat_001",
        "What next fill date is recorded for rx_999?",
        generator=no_model,
    )

    assert result["status"] == "insufficient_evidence"
    assert result["claims"] == []
    assert result["sources"] == []


def test_explicit_id_selects_correct_prescription_when_multiple_exist():
    def add_second_prescription(resource, rows):
        if resource == "prescriptions":
            new_record = deepcopy(rows[0])
            new_record["id"] = "rx_006"
            new_record["next_fill_date"] = "2027-12-01"
            rows.append(new_record)
        return rows

    def verify_selection(question, sources):
        assert [source["record_id"] for source in sources] == ["rx_001"]
        assert sources[0]["allowed_claims"] == ["Next fill date is 2027-11-02."]
        return first_allowed_claim(question, sources)

    result = build_librarian_response(
        ModifiedRepository(add_second_prescription),
        "pat_001",
        "What next fill date is recorded for rx_001?",
        generator=verify_selection,
    )

    assert result["status"] == "answered"
    assert [source["record_id"] for source in result["sources"]] == ["rx_001"]
    assert result["answer"] == "Next fill date is 2027-11-02."


def test_non_rx_prescription_id_keeps_review_flag_and_supported_facts():
    def rename_prescription(resource, rows):
        if resource == "prescriptions":
            for record in rows:
                if record["id"] == "rx_004":
                    record["id"] = "script_004"
        return rows

    result = build_librarian_response(
        ModifiedRepository(rename_prescription),
        "pat_004",
        "What prescription status is recorded for script_004?",
        generator=first_allowed_claim,
    )

    assert result["status"] == "answered"
    assert result["pharmacist_review_required"] is True
    assert result["review_reasons"]
    assert [source["record_id"] for source in result["sources"]] == ["script_004"]


def test_non_shp_shipment_id_retains_supported_facts():
    def rename_shipment(resource, rows):
        if resource == "shipments":
            for record in rows:
                if record["id"] == "shp_003":
                    record["id"] = "parcel_003"
        return rows

    result = build_librarian_response(
        ModifiedRepository(rename_shipment),
        "pat_003",
        "What shipment status is recorded for parcel_003?",
        generator=first_allowed_claim,
    )

    assert result["status"] == "answered"
    assert [source["record_id"] for source in result["sources"]] == ["parcel_003"]
    assert result["answer"] == "Shipment status is delayed."


def test_two_explicit_prescription_ids_require_one_specific_record():
    def add_second_prescription(resource, rows):
        if resource == "prescriptions":
            new_record = deepcopy(rows[0])
            new_record["id"] = "rx_006"
            new_record["next_fill_date"] = "2027-12-01"
            rows.append(new_record)
        return rows

    result = build_librarian_response(
        ModifiedRepository(add_second_prescription),
        "pat_001",
        "What next fill date is recorded for rx_001 and rx_006?",
        generator=no_model,
    )

    assert result["status"] == "insufficient_evidence"
    assert result["claims"] == []


def test_renamed_prescription_review_without_explicit_record_id():
    def rename_prescription(resource, rows):
        if resource == "prescriptions":
            for record in rows:
                if record["id"] == "rx_004":
                    record["id"] = "script_004"
        return rows

    result = build_librarian_response(
        ModifiedRepository(rename_prescription),
        "pat_004",
        "What prescription status is recorded?",
        generator=first_allowed_claim,
    )

    assert result["status"] == "answered"
    assert result["pharmacist_review_required"] is True
    assert result["answer"] == "Prescription status is on_hold."
