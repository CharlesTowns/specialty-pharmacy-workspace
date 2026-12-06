import json
from pathlib import Path
from typing import Any


class FixtureRepository:
    """Read-only access to approved B03 fictional records."""

    ALLOWED_RESOURCES = frozenset({
        "patients",
        "prescriptions",
        "shipments",
    })

    def __init__(self, fixture_directory: Path):
        self.fixture_directory = fixture_directory

    def list_records(
        self,
        resource: str,
        patient_id: str | None = None,
    ) -> list[dict[str, Any]]:
        if resource not in self.ALLOWED_RESOURCES:
            raise ValueError(f"Unsupported resource: {resource}")

        path = self.fixture_directory / f"{resource}.json"
        records = json.loads(
            path.read_text(encoding="utf-8-sig")
        )

        if not isinstance(records, list) or any(
            not isinstance(record, dict) for record in records
        ):
            raise ValueError(f"Invalid fixture structure: {resource}")

        if patient_id is not None:
            if resource == "patients":
                raise ValueError("Resource cannot filter by patient")

            return [
                record for record in records
                if record.get("patient_id") == patient_id
            ]

        return records
