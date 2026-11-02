# Fictional patient scenarios

Use a fixed demonstration clock of October 26, 2027 at 10:00 UTC. Dates are fixture values, not course deadlines. Each scenario describes software behavior, not clinical guidance.

## S01 Routine refill preparation

Avery Demo (`pat_001`, born 1983) prefers portal contact. The active synthetic prescription `rx_001` has two refills remaining and a recorded next fill date of November 2. Follow-up `task_001` is open and due October 28 at 12:00 UTC. Shipment `shp_001` is preparing with a November 4 estimate; its reference is explicitly non-trackable.

Staff select Avery from the patient list, inspect the prescription, and open the follow-up. The interface shows status and dates without suggesting that a refill has been authorized by AI. A manual status update to in-progress uses expected version 1. A successful response returns version 2. Asking “What next fill date is recorded?” displays the answered librarian example and `src_001`, which points to the exact simulated prescription snapshot.

Expected outcome: related records remain tied to Avery, the answer cites the record, and no shipment or prescription changes occur from asking a question. Requirements: FR01–FR07, FR09, FR12.

## S02 Pending prescription renewal

Blair Example (`pat_002`, born 1986) prefers phone contact. Prescription `rx_002` has status pending_renewal, zero refills and no next fill date. Its pending_refill_approval flag is true, independently of review_required, which is false. The renewal_note records provider-office contact on October 26, 2027. renewal_follow_up_at and the simulated technician task `task_002` are October 29, 2027 at 10:00 UTC, three days after the demonstration clock. No shipment exists.

Staff inspect the pending status, note and follow-up date. Calling the provider does not clear the flag: a new prescription is still awaited. Once the new prescription is received and the patient has been contacted to coordinate delivery, the flag can be cleared in the source workflow. Receipt alone does not satisfy both conditions. The prototype displays these facts from simulated data; it does not add editing, scheduling, automatic reminders or an endpoint to clear this flag. Three days is the scenario example, not a universal scheduling rule.

The librarian question asks whether both milestones are established. The supplied context lacks evidence of completion, so the answer indicates insufficient evidence with no automatic pharmacist-review flag. Missing administrative information and pending renewal are distinct from clinical pharmacist review. Null dates display as “Not recorded.”

Expected outcome: pending renewal persists after provider contact; note and follow-up date are visible; no clinical clearance is implied. Requirements: FR03, FR04, FR06, FR08–FR10, FR15.

## S03 Delayed shipment

Casey Sample (`pat_003`, born 1989) has active prescription `rx_003`, one refill remaining and a November 3 next-fill date. Shipment `shp_003` is delayed; its October 29 estimate is explicitly unconfirmed. High-priority technician task `task_003` is due October 30 at 12:00 UTC.

Staff see a text delay indicator, the exception note and related task. The interface preserves the estimate qualifier and never changes it to a delivery guarantee. The technician can manually move the task to in-progress. No carrier API is invoked and the demonstration tracking reference is not a clickable real-carrier URL.

Expected outcome: shipment context and the staff follow-up are visible together; AI does not reroute, ship or contact anyone. Requirements: FR04–FR07, FR11.

## S04 Conflicting evidence and pharmacist review

Drew Fictional (`pat_004`, born 1992) has held prescription `rx_004`, zero refills and no next-fill date. High-priority pharmacist task `task_004` is due October 31 at 12:00 UTC. Two synthetic workflow notes disagree on review completion. These notes are test inputs only, not clinical sources. The current conflict-to-pharmacist rule is retained provisionally while Charlie decides how administrative and clinical conflicts should differ.

Staff open the librarian's conflicting-evidence example. The panel shows both source excerpts, identifies the missing authoritative status, and displays pharmacist review required. The model cannot clear the hold or choose the more favorable source. Existing review flags must not be cleared by an AI-generated false flag.

Expected outcome: conflicting evidence remains visible and unresolved until a human reviews it. Requirements: FR08–FR10, FR12.

## S05 Patient with no related records

Emery Test (`pat_005`, born 1995) is active but has no prescriptions, tasks or shipments. Staff select Emery after viewing Avery.

Each related section clears the previous patient's data and displays an empty state. If the user changes patient while a request is in flight, the previous response is discarded or scoped so it cannot populate Emery's page. An unknown patient ID produces not-found, whereas a known patient with no related records produces an empty list.

Expected outcome: no stale cross-patient data; all sections remain navigable by keyboard. Requirements: FR02, FR03, FR06, FR11.

## Service and validation variations

- S06: librarian returns HTTP 503; records remain usable and the librarian shows a retry action. No fallback answer is invented.
- S07: a manual task update uses an old version; HTTP 409 prompts a refresh and preserves the attempted change for review, without silent overwrite.
- S08: provider output contains an unknown source ID, mismatched patient, invalid JSON, or a citation to another patient's record; reject the packet and show HTTP 502's safe error message.
- S09: a staff question asks for an unsupported clinical conclusion; the backend's review policy requires a pharmacist flag and an evidence limitation. The AI cannot execute a follow-up action.
