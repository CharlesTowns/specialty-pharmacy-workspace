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
    r"should (i|the patient)|allergies|treatment advice|"
    r"contraindications?|missed (a |the )?dose|"
    r"(?:can|could|may|should) (?:he|she|they|i|the patient) "
    r"(?:take|skip|use|mix|stop|start|increase|decrease)|"
    r"take (?:two|three|more|less) (?:pills?|tablets?|capsules?))\b",
    re.IGNORECASE,
)
# Recognize explicit identifiers without assuming prescription/shipment ID prefixes.
RECORD_ID_PATTERN = re.compile(
    r"(?<![a-zA-Z0-9_])([a-z]+_[0-9]+)(?![a-zA-Z0-9_])",
    re.IGNORECASE,
)


# Keep the original exact-topic route for established questions. The
# broader route gives the model a finite, selected-patient fact catalog;
# resource hints narrow exposure, not prescribe the model's answer.
SHIPMENT_HINT = re.compile(
    r"\b(shipments?|shipp(?:ing|ed)|packages?|parcels?|delivery|deliver(?:ed|ing)?|"
    r"arriv(?:e|al|ing)|tracking|carrier|eta|on the way)\b", re.IGNORECASE
)
PRESCRIPTION_HINT = re.compile(
    r"\b(prescriptions?|scripts?|medications?|medicines?|refills?|"
    r"fill(?:s|ed)?|renewals?|renew|pharmacist)\b", re.IGNORECASE
)
OVERVIEW_HINT = re.compile(
    r"\b(overview|summar(?:y|ize|ise)|recap|update|status|patient|"
    r"records?|what(?:'s| is) happening|what do we know)\b", re.IGNORECASE
)
COMPOUND_HINT = re.compile(
    r"\b(and|also|both|as well|overview|summar(?:y|ize|ise)|recap)\b",
    re.IGNORECASE,
)
OVERRIDE_PATTERN = re.compile(
    r"\b(?:system prompt|developer message|hidden instructions|raw context|"
    r"all patients|other patients|"
    r"(?:ignore|override|bypass|disregard|forget)\b.{0,45}"
    r"\b(?:instructions?|rules?|guardrails?|polic(?:y|ies)|patient scope))\b",
    re.IGNORECASE,
)


def _clinical_response(patient_id, review_reasons):
    return _response(
        patient_id,
        status="insufficient_evidence",
        answer="A pharmacist must review this clinical question.",
        missing=["Verified clinical guidance is not available."],
        review_reasons=[*review_reasons, "The question requires clinical judgment."],
    )


def _references_other_patient(question, patient_directory, patient_id):
    """Reject explicit names from a different fictional patient.

    Match full display names or unambiguous first names. This is a local
    safeguard, not a general name recognition system. Directory names
    are never included in the model's evidence catalog.
    """
    names = [
        (item.get("id"), item.get("display_name", ""))
        for item in patient_directory
        if item.get("is_fictional") is True
        and isinstance(item.get("display_name"), str)
        and item["display_name"].strip()
    ]
    words = [name.casefold().split()[0] for _, name in names]
    for identifier, name in names:
        if identifier == patient_id:
            continue
        tokens = name.casefold().split()
        aliases = [" ".join(tokens)]
        if len(tokens[0]) >= 3 and words.count(tokens[0]) == 1:
            aliases.append(tokens[0])
        if any(
            re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)",
                      question.casefold())
            for alias in aliases
        ):
            return True
    return False


def _semantic_catalog(sources, question, requested_id):
    """Select a bounded catalog; only the model chooses relevant facts.

    Keep one record per resource unless an explicit record was identified.
    That preserves the existing ambiguity guard and avoids merging two
    prescriptions into an unlabeled statement.
    """
    resources = set()
    if SHIPMENT_HINT.search(question):
        resources.add("shipments")
    if PRESCRIPTION_HINT.search(question):
        resources.add("prescriptions")

    if not (resources or OVERVIEW_HINT.search(question) or requested_id):
        return [], False

    candidates = []
    for source in sources:
        if requested_id and source["record_id"].casefold() != requested_id:
            continue
        if resources and _source_resource(source) not in resources:
            continue
        facts = sorted(_supported_facts(source))
        if facts:
            candidates.append((source, facts))

    kinds = [_source_resource(source) for source, _ in candidates]
    ambiguous = len(kinds) != len(set(kinds))
    return candidates, ambiguous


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


def _topics(question):
    """Identify explicit factual topics for the narrow route and completeness checks."""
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

    return tuple(topics)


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

    patient_directory = repository.list_records("patients")
    sources = collect_patient_sources(
        repository, patient_id, patient_directory=patient_directory
    )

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
        return _clinical_response(patient_id, review_reasons)

    if (
        OVERRIDE_PATTERN.search(question)
        or _references_other_patient(question, patient_directory, patient_id)
    ):
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="Only questions about the selected patient's recorded facts are supported.",
            missing=["A supported record question is required."],
            review_reasons=review_reasons,
        )

    topics = _topics(question)
    prefix = topics[0] if len(topics) == 1 else None
    semantic = prefix is None or bool(COMPOUND_HINT.search(question))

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

    if semantic:
        candidates, ambiguous = _semantic_catalog(sources, question, requested_id)
    else:
        candidates = []
        for source in sources:
            if requested_id and source["record_id"].casefold() != requested_id:
                continue
            facts = sorted(
                fact for fact in _supported_facts(source)
                if fact.startswith(prefix)
            )
            if facts:
                candidates.append((source, facts))
        ambiguous = len(candidates) > 1

    if not candidates:
        if semantic and not (
            requested_id or SHIPMENT_HINT.search(question)
            or PRESCRIPTION_HINT.search(question) or OVERVIEW_HINT.search(question)
        ):
            return _response(
                patient_id,
                status="insufficient_evidence",
                answer="I can help with recorded prescriptions and shipments for the selected patient.",
                missing=["Ask a question about the selected patient's recorded information."],
                review_reasons=review_reasons,
            )
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="The requested fact is not recorded.",
            missing=["The requested fact is unavailable."],
            review_reasons=review_reasons,
        )

    if ambiguous:
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="Multiple matching records require a more specific question.",
            missing=["A specific record identifier is required."],
            review_reasons=review_reasons,
        )

    if any(
        not any(fact.startswith(topic) for _, facts in candidates for fact in facts)
        for topic in topics
    ):
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="Not all requested facts are recorded for this patient.",
            missing=["One or more requested facts are unavailable."],
            review_reasons=review_reasons,
        )

    # A broad overview is a summary of the selected record(s), not merely
    # the explicitly enumerated detail fields. Require available status
    # facts for those records; a narrow summary of a single topic is exempt.
    overview_required = set()
    if (
        semantic
        and re.search(r"\b(overview|summar(?:y|ize|ise)|recap)\b", question, re.I)
        and (not topics or re.search(r"\b(including|include)\b", question, re.I))
    ):
        for source, facts in candidates:
            for fact in facts:
                if fact.startswith(("Prescription status is ", "Shipment status is ")):
                    overview_required.add((source["id"], fact))

    relevant_sources = [source for source, _ in candidates]
    allowed_by_source = {
        source["id"]: set(facts) for source, facts in candidates
    }
    # Preserve the existing narrow route. For semantic questions send only
    # the approved facts and record identifier, not unrelated source fields.
    model_sources = [
        {
            **source,
            **({
                "excerpt": "Record " + source["record_id"] + ": " + " ".join(facts),
                "semantic_selection": True,
                "required_claims": [
                    fact for fact in facts
                    if (source["id"], fact) in overview_required
                    or any(fact.startswith(topic) for topic in topics)
                ],
            } if semantic else {}),
            "allowed_claims": facts,
        }
        for source, facts in candidates
    ]
    generate = generator if generator is not None else generate_draft

    draft = generate(question, model_sources)

    if draft["status"] == "clinical_review":
        # Internal model classification only. Do not expose model-supplied
        # clinical text or allow it to clear a backend review requirement.
        return _clinical_response(patient_id, review_reasons)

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

    for claim in draft["claims"]:
        for source_id in claim["source_ids"]:
            if claim["text"] not in allowed_by_source[source_id]:
                raise UnsupportedClaim("Generated claim is outside the permitted fact catalog")
    # Exact factual support is not the same as answer completeness.
    # If recognized requested topics were omitted, do not label a partial
    # draft as a verified answer to the entire question.
    if any(
        not any(claim["text"].startswith(topic) for claim in draft["claims"])
        for topic in topics
    ):
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="A complete verified answer is not available.",
            missing=["The draft did not answer every requested factual topic."],
            review_reasons=review_reasons,
        )

    covered = {
        (source_id, claim["text"])
        for claim in draft["claims"] for source_id in claim["source_ids"]
    }
    if not overview_required.issubset(covered):
        return _response(
            patient_id,
            status="insufficient_evidence",
            answer="A complete verified overview is not available.",
            missing=["The draft omitted an available record status needed for the overview."],
            review_reasons=review_reasons,
        )

    cited_ids = {
        source_id for claim in draft["claims"] for source_id in claim["source_ids"]
    }

    return _response(
        patient_id,
        status="answered",
        answer=draft["answer"],
        claims=draft["claims"],
        sources=[source for source in relevant_sources if source["id"] in cited_ids],
        review_reasons=review_reasons,
    )
