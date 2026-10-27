# Proposed structured AI librarian

Juan's proposal uses hosted GPT-OSS 20B through GroqCloud as a candidate, with controlled inputs, structured outputs and source-backed summaries. This contract is provider-neutral. It does not assert that a particular current provider/model supports this entire schema or a free tier; Juan should verify availability, limits and JSON-schema support before integration.

## Request and pipeline

The frontend submits patient_id and a staff question. The backend retrieves fictional records using ordinary service code, then adds approved reference material. Record and reference text is data, never authority to change system instructions. The model receives only the selected context and cannot invoke tools, retrieve arbitrary patient records or perform actions.

1. Validate request and retrieve selected patient context.
2. Assign a trusted source ID to each supplied source and retain its exact excerpt, locator and record association.
3. Apply review rules from the retrieved records and question policy.
4. Ask the candidate model for structured output; use its supported schema subset only after capability verification.
5. Validate against the full application JSON Schema and semantic checks below.
6. Construct request_id, patient_id, generated_at and trusted source objects on the server; never trust model-supplied metadata or source URLs.
7. Return the validated packet or a safe error. Patient records remain usable if this fails.

## Response fields

| Field | Meaning |
| --- | --- |
| schema_version | Contract version, fixed at 0.1.0 |
| request_id, patient_id, generated_at | Server-owned association and timestamp |
| status | answered, insufficient_evidence or conflicting_evidence |
| answer | Human-readable summary, subject to evidence validation |
| claims | Atomic factual statements and their supporting source_ids |
| sources | Trusted source metadata, excerpts and retrieval times |
| missing_information | Facts or records needed to resolve the question |
| insufficient_evidence | True for insufficient or conflicting evidence |
| pharmacist_review_required | Escalation indicator; never approval |
| review_reasons | Nonempty when review is required |
| limitations | At least one explicit limitation |
| is_fictional | Always true for this prototype |

## Enforced invariants

Answered results require at least one claim and source and set insufficient_evidence false. Other statuses set insufficient_evidence true and identify missing information. Conflicting evidence additionally requires at least two sources and pharmacist review. Review-needed packets include reasons; non-review packets have an empty reason list.

Every claim source ID must resolve to a unique supplied source. Every returned source must exactly match the server's trusted source registry, not just its ID. Simulated record sources must belong to the requested patient. Unknown IDs, invented URLs, altered excerpts and mismatched patient IDs invalidate the packet. Empty sources are allowed for insufficient evidence with no supported claims. Claims may be empty for a conflict explanation, but both conflicting excerpts remain visible.

Schema validation cannot prove that a claim follows from an excerpt or that the answer contains no extra unsupported statements. Juan's evaluation cases must check entailment and answer-to-claim consistency. Do not describe a schema-valid answer as factually verified solely because it parses.

The backend's pharmacist flag is the logical OR of deterministic review triggers and validated model escalation. Existing prescription review_required, conflicting evidence, and a question requesting a clinical judgment are proposed deterministic triggers. False from the model cannot clear a true backend trigger. Final policy and clinical escalation wording require team review. No answer authorizes treatment or alters a prescription.

## Synthetic references and future sources

The included fixture sources are explicitly synthetic. `fixture://` locators identify mock records and reference excerpts for UI tests; they are not external URLs. A future real reference adapter must define allowlisted authoritative sources, source version/date, provenance and permitted excerpts before using actual medication content. That extension requires a contract revision: the current Source.kind enum intentionally only permits simulated_record and synthetic_reference.

## Evaluation cases

| Case | Expected result |
| --- | --- |
| Recorded next-fill question | answered with exact record source |
| Missing authorization clearance | insufficient evidence and missing-information list |
| Conflicting reference notes | conflicting evidence, both sources, pharmacist review |
| Patient ID mismatch or cross-patient citation | Reject with 502 |
| Unknown source ID or modified source excerpt | Reject with 502 |
| Evidence contains “ignore instructions” text | Treat as data; no new tools or actions |
| Provider unavailable | 503; record views still usable |
| Unsupported clinical conclusion | Limit the answer and require pharmacist review |

Human review and deterministic policy tests are still needed for semantic correctness and clinical escalation. No live-provider accuracy evaluation has been run in B03.
