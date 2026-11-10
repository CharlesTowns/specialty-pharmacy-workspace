import argparse
import json
from datetime import date, datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from sqlalchemy import Date, DateTime, create_engine, insert, select

from backend.app.database import get_database_url
from backend.app.models import Patient, Prescription, Shipment, FollowUpTask


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "B03" / "fixtures"

RESOURCES = [
    ("patients.json", "Patient", Patient),
    ("prescriptions.json", "Prescription", Prescription),
    ("shipments.json", "Shipment", Shipment),
    ("follow-up-tasks.json", "FollowUpTask", FollowUpTask),
]


def convert_record(record, model):
    converted = {}

    for column in model.__table__.columns:
        value = record[column.name]

        if value is not None:
            if isinstance(column.type, DateTime):
                value = datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                )
                if value.tzinfo is None:
                    raise ValueError("Timestamp must include timezone")
            elif isinstance(column.type, Date):
                value = date.fromisoformat(value)

        converted[column.name] = value

    return converted


def validate_fixtures():
    spec = json.loads(
        (ROOT / "B03" / "contracts" / "openapi.json")
        .read_text(encoding="utf-8-sig")
    )

    loaded = {}

    for filename, schema_name, model in RESOURCES:
        records = json.loads(
            (FIXTURES / filename).read_text(encoding="utf-8-sig")
        )

        if not isinstance(records, list):
            raise ValueError(f"{filename} must contain a list")

        validator = Draft202012Validator(
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "components": spec["components"],
                "$ref": f"#/components/schemas/{schema_name}",
            },
            format_checker=FormatChecker(),
        )

        columns = set(model.__table__.columns.keys())
        ids = set()

        for record in records:
            validator.validate(record)

            if set(record) != columns:
                raise ValueError(f"Field mismatch in {filename}")

            if record["is_fictional"] is not True:
                raise ValueError("Only fictional records are allowed")

            if record["id"] in ids:
                raise ValueError(f"Duplicate ID: {record['id']}")

            ids.add(record["id"])

        loaded[filename] = records

    patients = {
        record["id"] for record in loaded["patients.json"]
    }

    prescriptions = {
        record["id"]: record
        for record in loaded["prescriptions.json"]
    }

    for prescription in prescriptions.values():
        if prescription["patient_id"] not in patients:
            raise ValueError("Prescription references unknown patient")

    for filename in ("shipments.json", "follow-up-tasks.json"):
        for record in loaded[filename]:
            if record["patient_id"] not in patients:
                raise ValueError("Record references unknown patient")

            rx_id = record["prescription_id"]

            if rx_id is not None:
                rx = prescriptions.get(rx_id)

                if rx is None or rx["patient_id"] != record["patient_id"]:
                    raise ValueError(
                        "Patient/prescription relationship mismatch"
                    )

    print("PASS: All B03 fixture schemas and relationships validated")
    return loaded


def seed_database(loaded):
    engine = create_engine(
        get_database_url(prompt_for_password=True),
        pool_pre_ping=True,
    )

    inserted = 0
    unchanged = 0

    try:
        with engine.begin() as connection:
            for filename, _, model in RESOURCES:
                table = model.__table__

                for source in loaded[filename]:
                    record = convert_record(source, model)

                    existing = connection.execute(
                        select(table).where(table.c.id == record["id"])
                    ).mappings().one_or_none()

                    if existing is not None:
                        if any(
                            existing[field] != value
                            for field, value in record.items()
                        ):
                            raise ValueError(
                                f"Existing record differs: {record['id']}"
                            )

                        unchanged += 1
                        continue

                    connection.execute(insert(table).values(**record))
                    inserted += 1

        print(f"PASS: Inserted {inserted} records")
        print(f"PASS: Already matching {unchanged} records")

    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Insert validated fixtures into PostgreSQL",
    )
    args = parser.parse_args()

    loaded = validate_fixtures()

    for filename, _, _ in RESOURCES:
        print(f"{filename}: {len(loaded[filename])} records")

    if args.apply:
        seed_database(loaded)
    else:
        print("CHECK ONLY: No database changes made")


if __name__ == "__main__":
    main()
