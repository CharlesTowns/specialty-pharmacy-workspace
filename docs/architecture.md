# Preliminary Architecture

Status: Proposed — pending team review.

This document establishes component responsibilities and the initial
integration approach. Detailed API contracts will build on Joshua’s
B03 package after team review.

## Components

| Component | Responsibility |
|---|---|
| React/TypeScript frontend | Patient selection, dashboard panels, staff questions, source display, and loading/error states |
| FastAPI backend | Request validation, authorized retrieval, response normalization, and AI request coordination |
| PostgreSQL database | Store fictional patients and linked demonstration records |
| Simulated service adapters | Provide prescription, follow-up, and shipment information through consistent interfaces |
| Medication reference collection | Supply curated informational content with source metadata |
| Hosted model adapter | Submit approved context to the selected model and return a structured response |

The simulated services may initially run within the same backend.
Separate deployments are not required.

## Component Relationships

```mermaid
flowchart TD
    UI["React staff workspace"] --> API["FastAPI backend"]
    API --> DB["PostgreSQL: fictional records"]
    API --> SERVICES["Simulated service adapters"]
    API --> REFERENCES["Curated medication references"]
    API --> ADAPTER["Hosted model adapter"]
    ADAPTER --> MODEL["Hosted language model"]
```

## Patient Overview Flow

1. Staff select a fictional patient.
2. The frontend requests the patient overview from the backend.
3. The backend validates the request and retrieves linked records.
4. Service adapters normalize results into the agreed response format.
5. The frontend displays available information and identifies missing
   or unavailable sections.

Patient identifiers must remain consistent across all linked records.

Frontend code must prevent a delayed response for a previously selected
patient from replacing the current patient’s information.

## AI Question Flow

1. Staff submit a question associated with the selected patient.
2. The backend validates the request and retrieves relevant context.
3. The backend supplies permitted records and references to the model.
4. The model returns an answer using the agreed response structure.
5. The backend checks response structure and verifies that returned
   source identifiers belong to the supplied context.
6. The frontend displays the answer, sources, missing information,
   and any pharmacist-review indication.

Source identifier validation does not prove factual correctness.
Evaluation must also check whether the cited material supports the answer.

## Initial Boundaries

- Use fictional patient records exclusively.
- Keep model credentials and provider calls in the backend.
- Backend code controls retrieval.
- AI responses provide informational assistance.
- AI does not modify records or independently select service endpoints.
- Questions requiring clinical judgment prompt pharmacist review.
- Manual follow-up updates remain pending team agreement.

## Failure Handling

- Distinguish empty results from unavailable services.
- Preserve available dashboard information when another service fails.
- Identify incomplete or conflicting information.
- Handle model timeouts, unavailable providers, and invalid responses
  with clear messages.
- Do not present a mock AI response as a successful live-model response.

## Incremental Integration

First connect one simulated service through the backend and frontend.
Use agreed mock responses for the remaining panels while their
integrations are developed.

The team will select the first service during contract review.

## Decisions Still Open

- Final endpoint paths and request/response schemas.
- First service to integrate.
- Authentication and authorization implementation.
- Hosted model/provider selection.
- Medication reference selection and retrieval method.
- Manual follow-up update scope.
- AI timeout and response-time targets.

## Review Responsibilities

- Charlie: component boundaries, workflow accuracy, and diagrams.
- Joshua: frontend behavior and API contract suitability.
- Juan: backend feasibility, data relationships, and AI integration.

Changes affecting multiple components require review by the affected
teammates before implementation.
