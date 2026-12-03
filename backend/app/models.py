from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    birth_year: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_contact: Mapped[str] = mapped_column(String, nullable=False)
    care_program: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    is_fictional: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "id ~ '^[a-z]+_[0-9]{3}$'",
            name="ck_patients_id",
        ),
        CheckConstraint(
            "birth_year BETWEEN 1900 AND 2027",
            name="ck_patients_birth_year",
        ),
        CheckConstraint(
            "preferred_contact IN ('portal', 'phone')",
            name="ck_patients_contact",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive')",
            name="ck_patients_status",
        ),
        CheckConstraint(
            "is_fictional = true",
            name="ck_patients_fictional",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_patients_version",
        ),
    )


class Prescription(Base):
    __tablename__ = "prescriptions"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    patient_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("patients.id", name="fk_prescriptions_patient"),
        nullable=False,
    )
    medication_label: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    refills_remaining: Mapped[int] = mapped_column(Integer, nullable=False)
    next_fill_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    review_required: Mapped[bool] = mapped_column(Boolean, nullable=False)
    is_fictional: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    pending_refill_approval: Mapped[bool] = mapped_column(
        Boolean, nullable=False
    )
    renewal_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    renewal_follow_up_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint(
            "patient_id", "id", name="uq_prescriptions_patient_id"
        ),
        CheckConstraint(
            "pending_refill_approval = (status = 'pending_renewal')",
            name="ck_prescriptions_renewal_status",
        ),
        CheckConstraint(
            "NOT pending_refill_approval OR "
            "(renewal_note IS NOT NULL AND "
            "char_length(renewal_note) >= 1 AND "
            "renewal_follow_up_at IS NOT NULL)",
            name="ck_prescriptions_pending_evidence",
        ),
        CheckConstraint(
            "id ~ '^[a-z]+_[0-9]{3}$'",
            name="ck_prescriptions_id",
        ),
        CheckConstraint(
            "status IN ('pending_review', 'active', 'on_hold', "
            "'discontinued', 'pending_renewal')",
            name="ck_prescriptions_status",
        ),
        CheckConstraint(
            "refills_remaining >= 0",
            name="ck_prescriptions_refills",
        ),
        CheckConstraint(
            "renewal_note IS NULL OR char_length(renewal_note) >= 1",
            name="ck_prescriptions_note",
        ),
        CheckConstraint(
            "is_fictional = true",
            name="ck_prescriptions_fictional",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_prescriptions_version",
        ),
    )


class Shipment(Base):
    __tablename__ = "shipments"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    patient_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("patients.id", name="fk_shipments_patient"),
        nullable=False,
    )
    prescription_id: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    carrier_label: Mapped[str] = mapped_column(Text, nullable=False)
    tracking_reference: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_delivery_date: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    exception_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_fictional: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "(status = 'delivered' AND delivered_at IS NOT NULL) OR "
            "(status <> 'delivered' AND delivered_at IS NULL)",
            name="ck_shipments_delivery_timestamp",
        ),
        ForeignKeyConstraint(
            ["patient_id", "prescription_id"],
            ["prescriptions.patient_id", "prescriptions.id"],
            name="fk_shipments_patient_prescription",
        ),
        CheckConstraint(
            "id ~ '^[a-z]+_[0-9]{3}$'",
            name="ck_shipments_id",
        ),
        CheckConstraint(
            "status IN ('preparing', 'in_transit', 'delayed', "
            "'delivered', 'cancelled')",
            name="ck_shipments_status",
        ),
        CheckConstraint(
            "exception_note IS NULL OR char_length(exception_note) >= 1",
            name="ck_shipments_note",
        ),
        CheckConstraint(
            "is_fictional = true",
            name="ck_shipments_fictional",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_shipments_version",
        ),
    )


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    patient_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("patients.id", name="fk_tasks_patient"),
        nullable=False,
    )
    prescription_id: Mapped[str | None] = mapped_column(
        String, nullable=True
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    priority: Mapped[str] = mapped_column(String, nullable=False)
    due_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    assigned_role: Mapped[str] = mapped_column(String, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_fictional: Mapped[bool] = mapped_column(Boolean, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        ForeignKeyConstraint(
            ["patient_id", "prescription_id"],
            ["prescriptions.patient_id", "prescriptions.id"],
            name="fk_tasks_patient_prescription",
        ),
        CheckConstraint(
            "id ~ '^[a-z]+_[0-9]{3}$'",
            name="ck_tasks_id",
        ),
        CheckConstraint(
            "reason IN ('refill', 'missing_information', "
            "'shipment_exception', 'pharmacist_review')",
            name="ck_tasks_reason",
        ),
        CheckConstraint(
            "status IN ('open', 'in_progress', 'completed')",
            name="ck_tasks_status",
        ),
        CheckConstraint(
            "priority IN ('routine', 'high')",
            name="ck_tasks_priority",
        ),
        CheckConstraint(
            "assigned_role IN ('technician', 'pharmacist')",
            name="ck_tasks_role",
        ),
        CheckConstraint(
            "is_fictional = true",
            name="ck_tasks_fictional",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_tasks_version",
        ),
    )
