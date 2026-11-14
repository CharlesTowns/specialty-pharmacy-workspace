"""Verify patient-scoped retrieval without a live database."""

from pathlib import Path

import pytest

from backend.app.fixture_repository import FixtureRepository
from backend.app.librarian_service import collect_patient_sources
from backend.app.postgres_repository import PostgresRepository


FIXTURES = Path(__file__).resolve().parents[2] / "B03" / "fixtures"


def test_fixture_repository_supports_patient_filter():
    repo = FixtureRepository(FIXTURES)

    prescriptions = repo.list_records(
        "prescriptions", patient_id="pat_001"
    )

    assert {record["id"] for record in prescriptions} == {
        "rx_001"
    }

    shipments = repo.list_records(
        "shipments", patient_id="pat_002"
    )

    assert shipments == []

    with pytest.raises(ValueError):
        repo.list_records("patients", patient_id="pat_001")


def test_librarian_requests_only_patient_scoped_records():
    original = FixtureRepository(FIXTURES)
    calls = []

    class RecordingRepository:
        def list_records(self, resource, patient_id=None):
            calls.append((resource, patient_id))
            return original.list_records(
                resource, patient_id=patient_id
            )

    sources = collect_patient_sources(
        RecordingRepository(), "pat_001"
    )

    assert calls == [
        ("patients", None),
        ("prescriptions", "pat_001"),
        ("shipments", "pat_001"),
    ]

    assert {source["record_id"] for source in sources} == {
        "rx_001",
        "shp_001",
    }


def test_postgres_query_contains_patient_filter():
    class FakeResult:
        def mappings(self):
            return self

        def all(self):
            return []

    class FakeConnection:
        def __init__(self):
            self.statement = None

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, statement):
            self.statement = statement
            return FakeResult()

    class FakeEngine:
        def __init__(self):
            self.connection = FakeConnection()

        def connect(self):
            return self.connection

    repo = object.__new__(PostgresRepository)
    repo.engine = FakeEngine()

    records = repo.list_records(
        "prescriptions", patient_id="pat_001"
    )

    statement = repo.engine.connection.statement

    assert records == []
    assert statement is not None
    assert "WHERE" in str(statement)
    assert "pat_001" in statement.compile().params.values()
