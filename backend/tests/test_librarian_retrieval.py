"""Patient-scoped retrieval tests for the staff AI Librarian."""

from copy import deepcopy
from pathlib import Path

import pytest

from backend.app.fixture_repository import FixtureRepository
from backend.app.librarian_service import (
    RetrievalIntegrityError,
    UnknownPatient,
    collect_patient_sources,
)


FIXTURES = Path(__file__).resolve().parents[2] / "B03" / "fixtures"


def sources_for(patient_id):
    return collect_patient_sources(
        FixtureRepository(FIXTURES),
        patient_id,
    )


def test_avery_has_own_prescription_and_shipment():
    sources = sources_for("pat_001")

    record_ids = {source["record_id"] for source in sources}

    assert record_ids == {"rx_001", "shp_001"}
    assert all(source["kind"] == "simulated_record" for source in sources)
    assert all(source["is_fictional"] is True for source in sources)

    assert len({source["id"] for source in sources}) == len(sources)

    for source in sources:
        assert source["id"].startswith("rec_")
        assert source["title"]
        assert source["locator"]
        assert source["excerpt"]
        assert source["retrieved_at"]

    prescription = next(
        source for source in sources
        if source["record_id"] == "rx_001"
    )

    assert "2027-11-02" in prescription["excerpt"]


def test_blair_cannot_receive_avery_evidence():
    sources = sources_for("pat_002")

    assert {source["record_id"] for source in sources} == {"rx_002"}

    excerpts = " ".join(source["excerpt"] for source in sources)

    assert "rx_001" not in excerpts
    assert "shp_001" not in excerpts


def test_emery_has_no_prescription_or_shipment_evidence():
    assert sources_for("pat_005") == []


def test_unknown_patient_is_rejected():
    with pytest.raises(UnknownPatient):
        sources_for("pat_999")


def test_cross_patient_shipment_relationship_is_rejected():
    original = FixtureRepository(FIXTURES)

    class CorruptedRepository:
        def list_records(self, resource, patient_id=None):
            records = original.list_records(resource)

            if resource == "shipments":
                inconsistent = deepcopy(
                    next(
                        item for item in records
                        if item["id"] == "shp_001"
                    )
                )
                inconsistent["patient_id"] = "pat_002"

                records = records + [inconsistent]

            if patient_id is not None:
                return [
                    record for record in records
                    if record.get("patient_id") == patient_id
                ]

            return records

    with pytest.raises(RetrievalIntegrityError):
        collect_patient_sources(
            CorruptedRepository(),
            "pat_002",
        )
