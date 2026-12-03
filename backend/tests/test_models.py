import json
from pathlib import Path

import pytest
from sqlalchemy import CheckConstraint, Date, DateTime
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from backend.app.models import Base


ROOT = Path(__file__).resolve().parents[2]

SPEC = json.loads(
    (ROOT / "B03" / "contracts" / "openapi.json")
    .read_text(encoding="utf-8-sig")
)

TABLES = {
    "Patient": "patients",
    "Prescription": "prescriptions",
    "Shipment": "shipments",
    "FollowUpTask": "follow_up_tasks",
}


def test_all_four_tables_defined():
    assert set(Base.metadata.tables) == set(TABLES.values())


@pytest.mark.parametrize("schema_name,table_name", TABLES.items())
def test_model_fields_match_b03(schema_name, table_name):
    contract = SPEC["components"]["schemas"][schema_name]
    columns = Base.metadata.tables[table_name].columns

    assert set(columns.keys()) == set(contract["properties"])

    for field_name, definition in contract["properties"].items():
        nullable = any(
            option.get("type") == "null"
            for option in definition.get("anyOf", [])
        )
        assert columns[field_name].nullable == nullable


def test_patient_scoped_prescription_relationships():
    for table_name in ("shipments", "follow_up_tasks"):
        table = Base.metadata.tables[table_name]

        assert any(
            tuple(fk.column_keys)
            == ("patient_id", "prescription_id")
            and tuple(
                element.target_fullname for element in fk.elements
            ) == (
                "prescriptions.patient_id",
                "prescriptions.id",
            )
            for fk in table.foreign_key_constraints
        )

    assert Base.metadata.tables[
        "follow_up_tasks"
    ].c.prescription_id.nullable

    assert not Base.metadata.tables[
        "shipments"
    ].c.prescription_id.nullable


def test_date_and_timestamp_types():
    prescriptions = Base.metadata.tables["prescriptions"].c
    shipments = Base.metadata.tables["shipments"].c

    assert isinstance(prescriptions.next_fill_date.type, Date)
    assert isinstance(
        prescriptions.renewal_follow_up_at.type, DateTime
    )
    assert isinstance(shipments.estimated_delivery_date.type, Date)
    assert isinstance(shipments.updated_at.type, DateTime)
    assert shipments.updated_at.type.timezone is True


def test_postgresql_table_definitions_compile():
    for table in Base.metadata.sorted_tables:
        sql = str(
            CreateTable(table).compile(
                dialect=postgresql.dialect()
            )
        )
        assert f"CREATE TABLE {table.name}" in sql



@pytest.mark.parametrize(
    "table_name,constraint_name",
    [
        (
            "prescriptions",
            "ck_prescriptions_renewal_status",
        ),
        (
            "prescriptions",
            "ck_prescriptions_pending_evidence",
        ),
        (
            "shipments",
            "ck_shipments_delivery_timestamp",
        ),
    ],
)
def test_database_consistency_constraint_declared(
    table_name, constraint_name
):
    table = Base.metadata.tables[table_name]

    constraints = [
        constraint
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
    ]

    assert any(
        constraint.name == constraint_name
        for constraint in constraints
    ), f"Missing database constraint: {constraint_name}"
