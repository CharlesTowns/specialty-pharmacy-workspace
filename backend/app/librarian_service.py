"""Patient-scoped evidence retrieval for the fictional AI Librarian."""

import json
import re
from datetime import datetime, timezone


class UnknownPatient(LookupError):
    """The selected fictional patient does not exist."""


class RetrievalIntegrityError(ValueError):
    """Retrieved records violate patient or relationship boundaries."""


SOURCE_FIELDS = {
    "prescriptions": (
        "id",
        "patient_id",
        "medication_label",
        "status",
        "refills_remaining",
        "next_fill_date",
        "pending_refill_approval",
        "renewal_note",
        "renewal_follow_up_at",
        "review_required",
        "updated_at",
    ),
    "shipments": (
        "id",
        "patient_id",
        "prescription_id",
        "carrier_label",
        "tracking_reference",
        "status",
        "estimated_delivery_date",
        "delivered_at",
        "exception_note",
        "updated_at",
    ),
}


def collect_patient_sources(
    repository, patient_id: str, *, patient_directory=None
) -> list[dict]:
    """Build trusted evidence from one selected fictional patient."""

    if not isinstance(patient_id, str) or not re.fullmatch(
        r"[a-z]+_[0-9]{3}", patient_id
    ):
        raise ValueError("Invalid patient ID")

    patients = (
        repository.list_records("patients")
        if patient_directory is None else patient_directory
    )

    matching_patients = [
        patient for patient in patients
        if patient.get("id") == patient_id
    ]

    if not matching_patients:
        raise UnknownPatient("Patient not found")

    if (
        len(matching_patients) != 1
        or matching_patients[0].get("is_fictional") is not True
    ):
        raise RetrievalIntegrityError(
            "Invalid selected patient record"
        )

    prescriptions = repository.list_records(
        "prescriptions", patient_id=patient_id
    )
    shipments = repository.list_records(
        "shipments", patient_id=patient_id
    )

    selected_prescriptions = [
        item for item in prescriptions
        if item.get("patient_id") == patient_id
    ]

    selected_shipments = [
        item for item in shipments
        if item.get("patient_id") == patient_id
    ]

    prescription_ids = set()

    for prescription in selected_prescriptions:
        record_id = prescription.get("id")

        if (
            prescription.get("is_fictional") is not True
            or not isinstance(record_id, str)
            or not re.fullmatch(r"[a-z]+_[0-9]{3}", record_id)
            or record_id in prescription_ids
        ):
            raise RetrievalIntegrityError(
                "Invalid selected prescription"
            )

        prescription_ids.add(record_id)

    shipment_ids = set()

    for shipment in selected_shipments:
        record_id = shipment.get("id")

        if (
            shipment.get("is_fictional") is not True
            or not isinstance(record_id, str)
            or not re.fullmatch(r"[a-z]+_[0-9]{3}", record_id)
            or record_id in shipment_ids
            or shipment.get("prescription_id") not in prescription_ids
        ):
            raise RetrievalIntegrityError(
                "Shipment relationship does not match selected patient"
            )

        shipment_ids.add(record_id)

    selected_records = [
        ("prescriptions", record)
        for record in sorted(
            selected_prescriptions,
            key=lambda item: item["id"],
        )
    ] + [
        ("shipments", record)
        for record in sorted(
            selected_shipments,
            key=lambda item: item["id"],
        )
    ]

    if len(selected_records) > 999:
        raise RetrievalIntegrityError(
            "Too many records for demo source identifiers"
        )

    retrieved_at = (
        datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )

    sources = []

    for index, (resource, record) in enumerate(
        selected_records, start=1
    ):
        record_id = record["id"]

        excerpt = "; ".join(
            f"{field}: {json.dumps(record.get(field), ensure_ascii=False)}"
            for field in SOURCE_FIELDS[resource]
        )

        sources.append({
            "id": f"rec_{index:03d}",
            "kind": "simulated_record",
            "title": (
                f"{'Prescription' if resource == 'prescriptions' else 'Shipment'} "
                f"{record_id}"
            ),
            "locator": f"simulated://{resource}/{record_id}",
            "record_id": record_id,
            "excerpt": excerpt,
            "retrieved_at": retrieved_at,
            "is_fictional": True,
        })

    return sources



class UnsupportedClaim(ValueError):
    """The generated statement is not proven by trusted evidence."""


def _source_resource(source: dict) -> str:
    """Identify the source by its trusted locator, never an opaque ID prefix."""
    record_id = source.get("record_id")
    locator = source.get("locator")

    if not isinstance(record_id, str):
        raise UnsupportedClaim("Invalid evidence record identifier")

    for resource in SOURCE_FIELDS:
        if locator == f"simulated://{resource}/{record_id}":
            return resource

    raise UnsupportedClaim("Unknown evidence resource")


def _parse_evidence_fields(excerpt: str) -> dict:
    """Parse fields serialized by collect_patient_sources."""
    if not isinstance(excerpt, str):
        raise UnsupportedClaim("Invalid evidence")

    decoder = json.JSONDecoder()
    fields = {}
    position = 0

    try:
        while position < len(excerpt):
            separator = excerpt.find(": ", position)

            if separator < 0:
                raise ValueError("Missing field separator")

            name = excerpt[position:separator]

            if (
                not re.fullmatch(r"[a-z_]+", name)
                or name in fields
            ):
                raise ValueError("Invalid evidence field")

            value, consumed = decoder.raw_decode(
                excerpt[separator + 2:]
            )

            fields[name] = value
            position = separator + 2 + consumed

            if position < len(excerpt):
                if excerpt[position:position + 2] != "; ":
                    raise ValueError("Invalid field delimiter")
                position += 2

    except (ValueError, TypeError) as exc:
        raise UnsupportedClaim("Invalid evidence structure") from exc

    return fields


def _supported_facts(source: dict) -> set[str]:
    """Construct exact factual statements from a trusted record."""
    fields = _parse_evidence_fields(source["excerpt"])

    record_id = source.get("record_id")

    if fields.get("id") != record_id:
        raise UnsupportedClaim("Evidence record mismatch")

    resource = _source_resource(source)
    facts = set()

    if resource == "prescriptions":
        fill_date = fields.get("next_fill_date")

        if isinstance(fill_date, str):
            facts.add(f"Next fill date is {fill_date}.")

        refills = fields.get("refills_remaining")

        if type(refills) is int:
            facts.add(f"Refills remaining: {refills}.")

        status = fields.get("status")

        if isinstance(status, str):
            facts.add(f"Prescription status is {status}.")

        pending = fields.get("pending_refill_approval")

        if type(pending) is bool:
            value = "yes" if pending else "no"
            facts.add(f"Renewal pending: {value}.")

        review = fields.get("review_required")

        if type(review) is bool:
            value = "yes" if review else "no"
            facts.add(f"Pharmacist review required: {value}.")

    elif resource == "shipments":
        status = fields.get("status")

        if isinstance(status, str):
            facts.add(f"Shipment status is {status}.")

        estimate = fields.get("estimated_delivery_date")

        if isinstance(estimate, str):
            facts.add(
                f"Estimated delivery date is {estimate} "
                "(not guaranteed)."
            )

    return facts


def validate_supported_claims(
    draft: dict,
    sources: list[dict],
) -> None:
    """Accept only exact, source-supported Alpha record statements."""

    if not isinstance(draft, dict):
        raise UnsupportedClaim("Invalid model draft")

    if draft.get("status") != "answered":
        raise UnsupportedClaim(
            "Only grounded answered drafts are supported here"
        )

    claims = draft.get("claims")

    if not isinstance(claims, list) or not claims:
        raise UnsupportedClaim("No grounded claims")

    source_map = {
        source["id"]: source
        for source in sources
    }

    if len(source_map) != len(sources):
        raise UnsupportedClaim("Duplicate evidence identifiers")

    verified_text = []

    for claim in claims:
        if not isinstance(claim, dict):
            raise UnsupportedClaim("Invalid claim")

        statement = claim.get("text")
        citation_ids = claim.get("source_ids")

        if (
            not isinstance(statement, str)
            or not isinstance(citation_ids, list)
            or not citation_ids
            or len(citation_ids) != len(set(citation_ids))
        ):
            raise UnsupportedClaim("Invalid claim citation")

        for source_id in citation_ids:
            source = source_map.get(source_id)

            if source is None:
                raise UnsupportedClaim("Unknown evidence reference")

            if statement not in _supported_facts(source):
                raise UnsupportedClaim("Claim not supported by source")

        verified_text.append(statement)

    expected_answer = " ".join(verified_text)

    if draft.get("answer") != expected_answer:
        raise UnsupportedClaim(
            "Answer contains unverified information"
        )
