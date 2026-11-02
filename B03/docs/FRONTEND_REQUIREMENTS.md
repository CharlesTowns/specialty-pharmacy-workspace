# Frontend requirements matrix

All requirements below are proposed for the mock-first frontend. “Alpha” identifies proposed Week 5 scope, not a new backlog estimate. IDs are B03 requirement IDs, not replacements for B01–B25.

| ID | Priority | View and behavior | Contract/data | Scenario | Acceptance criterion |
| --- | --- | --- | --- | --- | --- |
| FR01 | Alpha | Persistent fictional-data banner | is_fictional | All | Banner remains visible on all patient views; synthetic therapies and sources are labeled |
| FR02 | Alpha | Patient list and search | GET /patients; id, display_name, birth_year | S01, S05 | Search is case-insensitive; selecting a result sets one explicit patient context |
| FR03 | Alpha | Patient summary and related-record scoping | Patient; patient_id on related resources | S02, S05 | Switching patients clears stale records; null dates read “Not recorded”; missing patient shows not-found |
| FR04 | Alpha | Prescription status | Prescription status, refills_remaining, review_required, pending_refill_approval | S01–S04 | Zero refills displays as zero; hold/pending states use text; renewal and pharmacist-review flags are separately labeled |
| FR05 | Alpha | Follow-up queue | FollowUpTask; due_at, priority, assigned_role | S01, S03 | Task order and due time are understandable; keyboard users can open each task |
| FR06 | Alpha | Loading, empty, partial and error states | Per-resource requests and Error | S02, S05, S06 | A failed shipment request leaves successful patient and prescription sections visible |
| FR07 | Proposed alpha | Manual follow-up status changes | PATCH /follow-up-tasks/{id}; expected_version | S01, S03, S07 | Disable duplicate submit; update only on success; show 409 without overwriting newer state |
| FR08 | Alpha | Librarian answer panel | LibrarianResponse status, answer, claims | S02, S04, S08 | Invalid output is never rendered as an answer; clear loading and error states exist |
| FR09 | Alpha | Supporting source detail | sources, claims.source_ids | S01, S02, S04 | Every claim's source IDs resolve; source title, excerpt and retrieval time are available; fixture locators are not web links |
| FR10 | Alpha | Evidence and review indicators | insufficient_evidence, missing_information, pharmacist_review_required, review_reasons | S02, S04, S09 | Flags use text and accessible labels; missing evidence and required review cannot be dismissed as approval |
| FR11 | Alpha | Accessible responsive layout | Presentation requirement | S03, S05 | Logical tab order, visible focus, semantic headings, labeled controls and narrow-screen usable sections |
| FR12 | Alpha | Safe service separation | WorkspaceService | S01, S04, S06 | Records load without provider availability; librarian queries cannot mutate clinical or shipment state |
| FR13 | Alpha | Consistent time display | UTC timestamps, date-only fields | All | Timestamp includes display timezone; date-only values are not shifted by timezone conversion |
| FR14 | Alpha | Pagination | items, next_cursor | S01 | Load-more appends without duplicate IDs; changing search resets pagination; empty page stops when cursor is null |
| FR15 | Alpha | Read-only renewal information | pending_refill_approval, renewal_note, renewal_follow_up_at | S02 | Provider contact keeps the flag active; note and follow-up time display from fixtures; no editing or scheduling is added |

## B05 handoff

Prepare wireframes for patient list, patient workspace and librarian panel. Include a state matrix covering FR06, FR08 and FR10, plus S05 patient-switch behavior. Keep task mutation visibly provisional until the team accepts FR07. Use exact field names from this proposal, labeled pending approval. B05's original backlog wording remains unknown; these are concrete inputs for the next design session.
