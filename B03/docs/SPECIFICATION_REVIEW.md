# Interface designer review of the system specification

Prepared for Joshua Wilson's contribution review, November 2, 2026. Reviewed Charlie's 15-page November 1 rough draft in PR #2 against B03 revision 0.1.1 (commit c5f93e9) and the supplied assignment criteria. Recommendations below are not team approval.

## Assignment coverage

| Required deliverable | Evidence in team draft | Interface designer review |
| --- | --- | --- |
| Architecture model with modules, boundaries, external connections and data flow | Pages 2–5: component model and patient/librarian interaction sequences | Supports the mock-first frontend boundary. No direct UI/provider or model/database access. Preserve independent panel loading and patient association. |
| Endpoint requests and responses | Pages 6, 8–9; B03/contracts/openapi.json | Update baseline to 0.1.1 and replace S02 response. Include machine-readable contracts with the submission. |
| Component method signatures | Page 10; B03/types/service-contract.ts | Read methods align. Manual task mutation remains a deferred proposal, not an accepted alpha feature. |
| Typed data and validation | Pages 7–8, 11; B03/contracts/domain.schema.json and types/contracts.ts | Add renewal fields and request-context binding. The PDF's abbreviated field lists alone do not specify every constraint. |
| Error handling | Pages 5, 11–12 | Existing 404/422/502/503 mappings align for their defined cases. Required-record failure mapping and partial-context behavior need a decision below. |
| 500-word design rationale and authoritative source | Page 13 rationale; page 14 Fowler reference | Covers separation of concerns, cohesion/coupling, modular-monolith tradeoff and controlled AI integration. Final editor should preserve the required word count after edits. |
| Meaningful collaboration | PR #1 revisions, Charlie/Juan feedback, this review of PR #2 | Cite the actual PRs and final decisions in the contribution table; do not imply team approval or completed implementation. |

## Corrections for the final team document

1. **Pages 6–9 and 14:** replace the B03 v0.1.0 baseline with proposed v0.1.1, commit c5f93e9. Include OpenAPI, domain schema, standalone librarian schema and both TypeScript files as implementation references. Their status remains proposed until accepted.
2. **Page 7:** add Prescription.status value `pending_renewal` and three required properties: `pending_refill_approval: boolean`, `renewal_note: string | null` (nonempty when a string), and `renewal_follow_up_at: string | null` (date-time when a string). The pending flag is true if and only if status is pending_renewal. While true, the note and follow-up time cannot be null. When false, historical note/time values may remain. `review_required` is independent.
3. **Pages 7 and 9:** provider contact does not clear a renewal. The source workflow clears it only after prescription receipt and patient contact to coordinate delivery. S02 supplies a provider-contact note and an October 29, 2027 10:00 UTC follow-up, three days after the fixed demo clock. Display only; no renewal editing, scheduling or automatic clearance endpoint.
4. **Page 9:** replace the insufficient-evidence example with the `req_002` object in `fixtures/librarian-responses.json`. It uses schema_version 0.1.1, identifies missing evidence for both milestones, sets pharmacist_review_required false and review_reasons to an empty array. The old true flag describes the superseded fixture. Other clinical triggers still require review.
5. **Pages 8, 10 and 12:** retain a trusted immutable context for each request containing request ID, patient ID, exact question, sources actually supplied and deterministic review triggers. Pass it separately into validation; never select it using IDs supplied by the model. Every returned source must be in that request's allowlist and match trusted metadata. Existing registry membership alone is insufficient. Include these fields in RetrievalContext's proposed definition.
6. **Pages 9 and 15:** B03's fixed demonstration clock is October 26, 2027 at 10:00 UTC; sample activity dates now consistently use 2027. Publication and authorship dates remain 2026. Team acceptance is still pending, but implementation of this proposal in B03 is complete.
7. **Pages 11 and 15:** clearly label the task PATCH endpoint and updateFollowUpTask as excluded from the recommended read-only alpha. Do not conflate optional task mutation with renewal clearance. If the team accepts this scope, remove mutation controls from alpha acceptance criteria while retaining the separate future proposal.
8. **Pages 3, 14 and 15:** update integration status using Juan's PR #3. He reports initial feasibility testing, not a completed FastAPI integration. Six original requests succeeded; three initially passed the application contract, with the three failures passing targeted retests after prompt changes. The entire revised six-case suite has not passed in one run. The report used B03 v0.1.0; rerun against v0.1.1 and 2027 fixtures before claiming compatibility with the revised baseline.

## Proposed resolution of the six open decisions

| Draft decision | Interface recommendation | Remaining approval |
| --- | --- | --- |
| 1 Manual task updates | Read-only alpha; display simulated task states. Defer PATCH/editing/scheduling. | Team scope approval; Juan also recommends read-only in PR #2. |
| 2 Renewal fields | Adopt the v0.1.1 fields and S02 behavior above. | Charlie confirms workflow; Juan confirms storage mapping. |
| 3 Demonstration dates | Adopt B03's October 26, 2027 fixed clock and revised fixtures. | Team acceptance; Juan updates evaluation expectations. |
| 4 Shared PostgreSQL | Compatible with the interface: keep logical adapters and stable JSON contracts. | Charlie and Juan decide persistence implementation. |
| 5 Model and references | Preserve application/provider format separation and synthetic sources until curated sources and the source-contract extension are approved. | Juan and Charlie; B13 establishes initial feasibility only. |
| 6 Failure handling | Adopt the proposed rules below after backend review. | Juan confirms implementation, Charlie confirms workflow; synchronize schemas before acceptance. |

## Failure handling proposal for approval

These are proposed additions, not errors already supported by B03 v0.1.1.

- A known patient's successfully retrieved empty collection remains HTTP 200 with empty items. An unavailable record service must never produce a successful empty collection.
- Propose HTTP 503 with `SERVICE_UNAVAILABLE` in the existing error envelope for unavailable required record retrieval. This code must be added to the Error schema, OpenAPI responses, TypeScript definitions, fixtures and checks together if approved. Use a safe resource-specific message and retryable=true for transient failure; do not expose internal errors.
- For the first alpha, propose conservative librarian behavior: if any record/reference retrieval selected as necessary for the question fails, do not invoke the model; return the safe service error. Missing facts in successfully retrieved records may produce HTTP 200 insufficient_evidence. A service not selected as necessary for the question does not block it. Juan must define and test deterministic context selection; the model does not decide which failures to ignore.
- Retain HTTP 502 INVALID_AI_OUTPUT for invalid generated packets and HTTP 503 PROVIDER_UNAVAILABLE for provider failure. For an initial, testable proposal, use a 20-second total provider deadline with no automatic server retry; expose an explicit user retry. Juan should validate or replace the deadline with measured evidence before acceptance. A client timeout should exceed that server deadline, proposed 25 seconds. These values are not measured provider guarantees.
- Preserve successful panels when another panel fails. Show a separate loading, empty, success or error state per resource. On patient change, clear prior data and cancel or disregard responses for the old selection. Do not show a previous patient's answer or present cached data as current evidence.

Administrative-versus-clinical conflict escalation is an additional open policy decision. Keep the current all-conflicts pharmacist flag until Charlie approves a replacement. Pending renewal alone is neither a conflict nor a clinical-review trigger.

## Suggested contribution to Charlie's evaluation work

Charlie can prepare questions, expected outcomes and exact source excerpts using the revised fixtures. Juan owns the integration and evaluation harness; Joshua supplies the response/display contract. Useful cases include the next recorded fill date, S02's two unverified renewal milestones, conflicting notes, no shipment records, required-service failure, an unrelated but existing source, and a clinical question with a deterministic review trigger. Test factual support separately from schema compliance. Do not fabricate clinical expected answers from synthetic therapy labels.

## Completion and handoff

Joshua's interface package and this review provide the required endpoint definitions, method signatures, typed records, validation rules, workflow mapping and documented feedback. B03 validation results are recorded in validation/RESULTS.md; live endpoint behavior remains untested. The separate Design Specification version 0.2 provides a complete architecture/interface/rationale reference for Joshua's review, but Charlie's team draft should remain the coordinated final submission.

Before Tuesday submission, Charlie should incorporate the corrections, record decisions or explicit deferrals, cite PR #1 and this review, and confirm final document formatting and rationale word count. Juan should confirm backend signatures and failure rules and update the feasibility baseline. Joshua should check the reconciled interface section after those decisions. This review does not mark the team submission approved or the application implemented.

Sources: [team draft and discussion](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/2), [B03 package and review](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/1), [Juan's feasibility report](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/3).
