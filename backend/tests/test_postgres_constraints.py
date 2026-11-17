import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from backend.app.database import get_database_url


pytestmark = pytest.mark.skipif(
    os.environ.get("PHARMACY_POSTGRES_CONSTRAINT_TESTS") != "1",
    reason="Requires explicit local PostgreSQL test opt-in",
)


CASES = [
    (
        "pending_renewal_flag_cleared",
        "SELECT id FROM prescriptions "
        "WHERE status = 'pending_renewal' LIMIT 1",
        "UPDATE prescriptions "
        "SET pending_refill_approval = FALSE WHERE id = :id",
        "ck_prescriptions_renewal_status",
    ),
    (
        "nonpending_renewal_flag_set",
        "SELECT id FROM prescriptions "
        "WHERE status <> 'pending_renewal' LIMIT 1",
        "UPDATE prescriptions "
        "SET pending_refill_approval = TRUE, "
        "renewal_note = 'Test evidence', "
        "renewal_follow_up_at = CURRENT_TIMESTAMP "
        "WHERE id = :id",
        "ck_prescriptions_renewal_status",
    ),
    (
        "pending_renewal_missing_note",
        "SELECT id FROM prescriptions "
        "WHERE status = 'pending_renewal' LIMIT 1",
        "UPDATE prescriptions "
        "SET renewal_note = NULL WHERE id = :id",
        "ck_prescriptions_pending_evidence",
    ),
    (
        "pending_renewal_missing_followup",
        "SELECT id FROM prescriptions "
        "WHERE status = 'pending_renewal' LIMIT 1",
        "UPDATE prescriptions "
        "SET renewal_follow_up_at = NULL WHERE id = :id",
        "ck_prescriptions_pending_evidence",
    ),
    (
        "delivered_without_timestamp",
        "SELECT id FROM shipments "
        "WHERE status <> 'delivered' LIMIT 1",
        "UPDATE shipments "
        "SET status = 'delivered', delivered_at = NULL "
        "WHERE id = :id",
        "ck_shipments_delivery_timestamp",
    ),
    (
        "nondelivered_with_timestamp",
        "SELECT id FROM shipments "
        "WHERE status <> 'delivered' LIMIT 1",
        "UPDATE shipments "
        "SET delivered_at = CURRENT_TIMESTAMP WHERE id = :id",
        "ck_shipments_delivery_timestamp",
    ),
]


@pytest.mark.parametrize(
    "name,selector,mutation,expected_constraint",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_postgres_rejects_inconsistent_records(
    name, selector, mutation, expected_constraint
):
    engine = create_engine(get_database_url())

    try:
        with engine.connect() as conn:
            database = conn.execute(
                text("SELECT current_database()")
            ).scalar_one()

            assert database == "specialty_pharmacy_dev", (
                "STOP: Database integration tests only run "
                "against specialty_pharmacy_dev"
            )

            conn.rollback()
            transaction = conn.begin()

            try:
                row_id = conn.execute(
                    text(selector)
                ).scalar_one_or_none()

                assert row_id is not None, (
                    f"Missing fictional fixture for {name}"
                )

                savepoint = conn.begin_nested()

                try:
                    conn.execute(
                        text(mutation),
                        {"id": row_id},
                    )

                except IntegrityError as exc:
                    savepoint.rollback()

                    actual = getattr(
                        getattr(exc.orig, "diag", None),
                        "constraint_name",
                        None,
                    )

                    assert actual == expected_constraint, (
                        f"Expected {expected_constraint}, got {actual}"
                    )

                else:
                    savepoint.rollback()
                    pytest.fail(
                        f"PostgreSQL accepted invalid record: {name}"
                    )

            finally:
                transaction.rollback()

    finally:
        engine.dispose()
