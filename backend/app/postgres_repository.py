from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import create_engine, select

from backend.app.models import (
    Patient,
    Prescription,
    Shipment,
    FollowUpTask,
)


MODELS = {
    "patients": Patient,
    "prescriptions": Prescription,
    "shipments": Shipment,
    "follow_up_tasks": FollowUpTask,
}


def to_json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            raise ValueError("Database timestamp has no timezone")
        return (
            value.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )

    if isinstance(value, date):
        return value.isoformat()

    return value


class PostgresRepository:
    """Read-only PostgreSQL adapter for fictional B03 records."""

    def __init__(self, database_url):
        self.engine = create_engine(
            database_url,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )

    def list_records(
        self,
        resource: str,
        patient_id: str | None = None,
    ) -> list[dict[str, Any]]:
        model = MODELS.get(resource)

        if model is None:
            raise ValueError(f"Unsupported resource: {resource}")

        table = model.__table__
        statement = select(table).order_by(table.c.id)

        if patient_id is not None:
            if "patient_id" not in table.c:
                raise ValueError("Resource cannot filter by patient")
            statement = statement.where(
                table.c.patient_id == patient_id
            )

        with self.engine.connect() as connection:
            rows = connection.execute(statement).mappings().all()

        return [
            {
                column.name: to_json_value(row[column.name])
                for column in table.columns
            }
            for row in rows
        ]

    def close(self):
        self.engine.dispose()
