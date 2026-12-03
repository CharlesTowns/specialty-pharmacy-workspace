# B03 Fictional scenarios and proposed interface contracts

Version 0.1.1 · November 2, 2026 · Authoring owner: Joshua, Interface Designer

B03 defines the proposed scenarios and interface contracts. It is ready for team review, not approved or implemented. It does not claim to reproduce any inaccessible prior files.

## Contents

- `docs/SCENARIOS.md`: five patient journeys plus service-failure cases.
- `docs/FRONTEND_REQUIREMENTS.md`: traceable interface requirements and acceptance criteria.
- `docs/API_CONTRACTS.md`: proposed endpoint behavior, pagination, updates and errors.
- `docs/AI_LIBRARIAN.md`: structured output, source validation and escalation rules based on Juan's proposal.
- `docs/REVIEW_CHECKLIST.md`: decisions for Joshua, Charlie and Juan.
- `contracts/openapi.json`: OpenAPI 3.1 contract, including requests, responses and shared schemas.
- `contracts/domain.schema.json`: strict domain definitions.
- `contracts/ai-librarian-response.schema.json`: standalone librarian response schema.
- `fixtures/`: fictional records and example requests, responses and errors.
- `types/`: matching TypeScript types and a replaceable service interface.
- `validation/`: repeatable verification and recorded results.

All names, therapies, sources, tracking references and records are invented. Synthetic therapies deliberately omit real dosing and treatment recommendations. Synthetic references test source presentation; they are not medication authorities. No real PHI, credentials, autonomous agent, or live provider call is included.

## Review and use

Read the scenarios and requirements first. Use the fixture arrays as mock data; REST list responses wrap filtered items in `{ "items": [...], "next_cursor": null }`. Implement the `WorkspaceService` interface for mocks, then replace the adapter when the team approves backend contracts. Keep the interface usable when the librarian fails.

Run `python3 validation/validate.py` from this folder after installing the development requirements in `validation/requirements.txt`. Run TypeScript with `tsc -p types/tsconfig.json`. See `validation/RESULTS.md` for the exact checks completed for this version.

Charlie reviews architecture and resource contracts; Juan reviews integration, output validation and provider capability; Joshua reviews scenarios and UI coverage. These are proposed review responsibilities. B03 is submitted in PR 1; approval remains pending.

## Review revision

Version 0.1.1 adds read-only renewal status, notes and follow-up dates; shifts fictional activities to 2027; and validates AI sources against the exact request context. See docs/REVIEW_CHECKLIST.md for the outstanding escalation decision.

The November 16, 2026 follow-up adds the SERVICE_UNAVAILABLE error code approved by Charlie on November 15. JSON Schema, OpenAPI 503 responses, TypeScript types, retryable/non-retryable examples and validation checks are synchronized. Failed required retrieval stops AI generation while successful dashboard panels stay usable. This additive error extension does not change librarian response fields or their schema_version.
