# Proposed REST API contracts

Version 0.1.1. Machine-readable source: `../contracts/openapi.json`. Base URL for local development: `http://localhost:8000/api/v1`. This contract is a proposal; no server is included.

## Endpoints

| Method | Path | Request | Successful response |
| --- | --- | --- | --- |
| GET | /patients | Optional q, limit, cursor | PatientList |
| GET | /patients/{id} | Patient ID | Patient |
| GET | /prescriptions | Required patient_id; optional limit, cursor | PrescriptionList |
| GET | /prescriptions/{id} | Prescription ID | Prescription |
| GET | /follow-up-tasks | Required patient_id; optional limit, cursor | FollowUpTaskList |
| GET | /follow-up-tasks/{id} | Task ID | FollowUpTask |
| PATCH | /follow-up-tasks/{id} | TaskUpdate | Updated FollowUpTask |
| GET | /shipments | Required patient_id; optional limit, cursor | ShipmentList |
| GET | /shipments/{id} | Shipment ID | Shipment |
| POST | /librarian/query | patient_id and question | LibrarianResponse |

All responses are JSON. Unknown properties are rejected on request bodies. IDs follow the schema and are opaque to consumers; prefixes in these fixtures aid readability only. Nullable fields are present with null values. UTC timestamps use RFC 3339; date-only values use YYYY-MM-DD. Domain records carry version, updated_at and is_fictional. Birth year intentionally avoids collecting full birth dates or contact details.

## Retrieval and pagination

`limit` defaults to 25 and accepts 1–100. Search `q` matches display_name case-insensitively by substring; whitespace is trimmed and blank means no filter. Sort lists by ID ascending for a deterministic prototype. An opaque cursor binds the last ID and query filters; changing filters requires a fresh request. Invalid or filter-mismatched cursors return 422. A valid related-resource filter with no matches returns 200 with an empty items array, including an unknown patient_id; use GET /patients/{id} to distinguish nonexistent patients. Single-record unknown IDs return 404. Lists return `{ "items": [...], "next_cursor": null }` when complete. Cursor encoding remains a backend implementation detail.

## Manual task updates

Body example: `{ "status": "in_progress", "expected_version": 1 }`. Allowed transitions are open → in_progress and in_progress → completed. Same-status requests with a current version return the unchanged task. Reopening completed tasks and skipping directly from open to completed return 409 INVALID_TRANSITION. Version checking occurs first; stale expected_version returns 409 VERSION_CONFLICT. Successful transitions atomically increment version and set updated_at. Entering completed sets completed_at to the server timestamp; otherwise it remains null. Clients never write completion timestamps. No changes to prescriptions, shipments or assignments are exposed. A retry after a lost response may receive a version conflict; refresh before deciding whether to retry.

## Librarian behavior

Backend retrieves the selected patient's records programmatically and supplies selected references. The client cannot provide trusted sources or arbitrary retrieval instructions. An answered, insufficient-evidence or conflicting-evidence result returns 200; these are domain outcomes. Unknown patient returns 404. Required retrieval failure returns 503 SERVICE_UNAVAILABLE and must stop generation. Missing facts in successfully retrieved records may return insufficient_evidence; an unavailable service must not be presented as an empty successful result. Provider timeout/unavailability returns 503 PROVIDER_UNAVAILABLE; malformed or unsafe output returns 502. The backend uses the common error envelope rather than exposing raw provider text. No streaming is proposed for v0.1.1. The query route has no domain write side effects.

## Errors

| HTTP | Code | Client response |
| --- | --- | --- |
| 404 | NOT_FOUND | Show resource not found |
| 422 | INVALID_REQUEST | Explain invalid input; preserve form values |
| 409 | VERSION_CONFLICT | Refresh and let staff review the current record |
| 409 | INVALID_TRANSITION | Explain permitted status flow |
| 502 | INVALID_AI_OUTPUT | Show librarian failure; preserve record panels |
| 503 | SERVICE_UNAVAILABLE | Preserve successful dashboard panels; stop generation if required retrieval failed; offer retry only when retryable is true |
| 503 | PROVIDER_UNAVAILABLE | Preserve record panels; offer explicit retry only when retryable is true |

`Error` includes a safe message, request_id and retryable flag. FastAPI's default validation errors should be normalized to this envelope. `UNAUTHORIZED` and `FORBIDDEN` are reserved error codes; authentication is not designed in this local fictional prototype. Before any hosted deployment, Charlie must specify authentication and role enforcement and extend endpoint responses accordingly. This proposal does not authorize public deployment.

Charlie approved SERVICE_UNAVAILABLE on November 15, 2026. Both retryable and non-retryable examples are included in `fixtures/service-unavailable*.json` and the OpenAPI 503 responses. Transient connection/interface failures may be retryable; missing configuration or invalid retrieval integrity is non-retryable. Messages must not disclose SQL, credentials or internal connection details. This additive error-code extension leaves the librarian response schema_version at 0.1.1.

## Consistency rules beyond schema

All related patient IDs and prescription IDs must exist and agree. A completed task requires completed_at, and other statuses require null. Delivered shipments require delivered_at; other statuses require null. No automatic release, dispensing, shipment booking or pharmacist approval endpoint exists. Runtime validation must enforce librarian source membership and patient scoping as described in AI_LIBRARIAN.md.

## Renewal display contract

Prescription now requires pending_refill_approval:boolean, renewal_note:string|null and renewal_follow_up_at:date-time|null, and accepts status pending_renewal. pending_refill_approval describes waiting for a new provider prescription and completion of patient contact to coordinate delivery. It is independent of clinical review_required. The S02 fixture has the renewal flag true and review_required false. When the renewal flag is true, this prototype requires status pending_renewal, a nonempty note and a follow-up timestamp; pending_renewal also requires the flag true. A false flag permits retained historical notes and dates or null values. No completion transition is inferred from an elapsed date.

The source workflow retains the flag after provider contact and clears it only after both prescription receipt and patient delivery coordination. This prototype only displays supplied state; it implements no renewal mutation, scheduler or automatic flag clearing. The optional task PATCH proposal does not alter renewal state and remains outside the initial read-only scope.
