"""Enforce renewal and shipment consistency

Revision ID: d68219d1d251
Revises: a8ac5bc9d72a
Create Date: 2026-11-10 14:15:38.905262

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd68219d1d251'
down_revision: Union[str, Sequence[str], None] = 'a8ac5bc9d72a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Enforce prescription renewal and shipment consistency."""
    op.create_check_constraint(
        "ck_prescriptions_renewal_status",
        "prescriptions",
        "pending_refill_approval = (status = 'pending_renewal')",
    )

    op.create_check_constraint(
        "ck_prescriptions_pending_evidence",
        "prescriptions",
        "NOT pending_refill_approval OR "
        "(renewal_note IS NOT NULL AND "
        "char_length(renewal_note) >= 1 AND "
        "renewal_follow_up_at IS NOT NULL)",
    )

    op.create_check_constraint(
        "ck_shipments_delivery_timestamp",
        "shipments",
        "(status = 'delivered' AND delivered_at IS NOT NULL) OR "
        "(status <> 'delivered' AND delivered_at IS NULL)",
    )


def downgrade() -> None:
    """Remove the consistency constraints."""
    op.drop_constraint(
        "ck_shipments_delivery_timestamp",
        "shipments",
        type_="check",
    )

    op.drop_constraint(
        "ck_prescriptions_pending_evidence",
        "prescriptions",
        type_="check",
    )

    op.drop_constraint(
        "ck_prescriptions_renewal_status",
        "prescriptions",
        type_="check",
    )
