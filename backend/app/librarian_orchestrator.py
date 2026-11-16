"""Safe orchestration for the fictional staff AI Librarian."""

import re
from datetime import datetime, timezone
from itertools import count
from threading import Lock

from backend.app.groq_adapter import generate_draft
from backend.app.librarian_service import (
    UnsupportedClaim,
    _parse_evidence_fields,
    _source_resource,
    _supported_facts,
    collect_patient_sources,
    validate_supported_claims,
)


_sequence = count(1)
_lock = Lock()

LIMITATION = "Fictional demonstration only; not clinical guidance."

CLINICAL_PATTERN = re.compile(
    r"\b(dosage|dose|dosing|double|side effects?|interaction|"
    r"safe to take|stop taking|change medication|"
    r"should (i|the patient)|allergies|treatment advice)\b",
    re.IGNORECASE,
)
# Recognize explicit identifiers without assuming prescription/shipment ID prefixes.
RECORD_ID_PATTERN = re.compile(
    r"(?<![a-zA-Z0-9_])([a-z]+_[0-9]+)(?![a-zA-Z0-9_])",
    re.IGNORECASE,
)


def _request_id():
    with _lock:
        number = next(_sequence)

    return f"req_{((number - 1) % 999) + 1:03d}"


def _timestamp():
    return (
        datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _topic(question):
    """Return the permitted factual statement prefix."""
    q = question.casefold()

    topics = []

    if "fill date" in q or "next fill" in q:
        topics.append("Next fill date is ")

    if (
        "refills remaining" in q
        or "refills left" in q
        or "how many refills" in q
    ):
        topics.append("Refills remaining:")

    if "prescription status" in q:
        topics.append("Prescription status is ")

    if "shipment status" in q or "shipping status" in q:
        topics.append("Shipment status is ")

    if "renewal pending" in q or "refill approval pending" in q:
        topics.append("Renewal pending:")

    if (
        "estimated delivery" in q
        or "delivery estimate" in q
        or "delivery date" in q
    ):
        topics.append("Estimated delivery date is ")

    if "pharmacist review required" in q:
        topics.append("Pharmacist review required:")

    return topics[0] if len(topics) == 1 else None


def _response(
    patient_id,
    *,
    status,
    answer,
    claims=None,
    sources=None,
    missing=None,
    review_reasons=None,
):
    reasons = list(review_reasons or [])

    return {
        "schema_version": "0.1.1",
        "request_id": _request_id(),
        "patient_id": patient_id,
        "generated_at": _timestamp(),
        "status": status,
        "answer": answer,
        "claims": list(claims or []),
        "sources": list(sources or []),
        "missing_information": list(missing or []),
        "insufficient_evidence": status != "answered",
        "pharmacist_review_required": bool(reasons),
        "review_reasons": reasons,
        "limitations": [LIMITATION],
        "is_fictional": True,
    }


def build_librarian_response(
    repository,
    patient_id: str,
    question: str,
    *,
    generator=None,
):
    """Retrieve, verify, and assemble a B03 librarian response."""

    if (
        not isinstance(question, str)
        or not 1 <= len(question.strip()) <= 2000
    ):
        raise ValueError("Invalid librarian question")

    sources = collect_patient_sources(repository, patient_id)

    review_reasons = []

    for source in sources:
        if _source_resource(source) == "prescriptions":
            fields = _parse_evidence_fields(source["excerpt"])

            if fields.get("review_required") is True:
                review_reasons.append(
                    "A simulated prescription requires pharmacist review."
                )
                break

    if CLINICAL_PATTERN.search(question):
        review_reasons.append(
            "The question requires clinical judgment."
        )

        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="A pharmacist must review this clinical question.",
            missing=["Verified clinical guidance is not available."],
            review_reasons=review_reasons,
        )

    prefix = _topic(question)

    if prefix is None:
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer=(
                "This question is outside the supported "
                "record-fact scope of the Alpha librarian."
            ),
            missing=["A supported record question is required."],
            review_reasons=review_reasons,
        )

    # Match explicit IDs against the already patient-scoped evidence first.
    # An unknown or other-patient ID must never fall back to another record.
    requested_ids = {
        value.casefold() for value in RECORD_ID_PATTERN.findall(question)
    }
    requested_ids.discard(patient_id.casefold())

    if len(requested_ids) > 1:
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="The requested record could not be uniquely identified.",
            missing=["Specify one record identifier for this question."],
            review_reasons=review_reasons,
        )

    requested_id = next(iter(requested_ids), None)

    if requested_id and not any(
        source["record_id"].casefold() == requested_id for source in sources
    ):
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="The requested fact is not recorded.",
            missing=["The requested record is unavailable for this patient."],
            review_reasons=review_reasons,
        )

    relevant_sources = []

    for source in sources:
        if requested_id and source["record_id"].casefold() != requested_id:
            continue

        facts = _supported_facts(source)

        if any(fact.startswith(prefix) for fact in facts):
            relevant_sources.append(source)

    if not relevant_sources:
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="The requested fact is not recorded.",
            missing=["The requested fact is unavailable."],
            review_reasons=review_reasons,
        )

    if len(relevant_sources) != 1:
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer=(
                "Multiple matching records require "
                "a more specific question."
            ),
            missing=["A specific record identifier is required."],
            review_reasons=review_reasons,
        )

    generate = generator if generator is not None else generate_draft

    model_sources = [
        {
            **source,
            "allowed_claims": sorted(
                fact
                for fact in _supported_facts(source)
                if fact.startswith(prefix)
            ),
        }
        for source in relevant_sources
    ]

    draft = generate(question, model_sources)

    if draft["status"] != "answered":
        if draft["status"] == "conflicting_evidence":
            review_reasons.append(
                "The generated draft reported conflicting evidence."
            )

        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="A verified answer is not available.",
            missing=["The available evidence did not verify an answer."],
            review_reasons=review_reasons,
        )

    validate_supported_claims(draft, relevant_sources)

    if any(
        not claim["text"].startswith(prefix)
        for claim in draft["claims"]
    ):
        raise UnsupportedClaim(
            "Generated claim does not answer the requested topic"
        )

    return _response(
        patient_id,
        status="answered",
        answer=draft["answer"],
        claims=draft["claims"],
        sources=relevant_sources,
        review_reasons=review_reasons,
    )
