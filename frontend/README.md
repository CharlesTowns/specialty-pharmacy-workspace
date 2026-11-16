# Staff dashboard and AI Librarian

Local, read-only React/TypeScript frontend for the B03 fictional records. It defaults to Juan’s FastAPI endpoints through a local development proxy. Start the backend in fixture mode to use the existing B03 fictional records. AI questions go through the backend's librarian endpoint; hosted-model access and credentials stay on the backend. No carrier or pharmacy system is contacted.

## Backend fixture integration

From the repository root, use Python 3.12:

```sh
python3.12 -m venv .venv-integration
.venv-integration/bin/python -m pip install -r backend/requirements.txt
PHARMACY_DATA_BACKEND=fixtures .venv-integration/bin/python -m backend.run
```

Keep that terminal running, then start the frontend in a second terminal using the commands below. The explicit `PHARMACY_DATA_BACKEND=fixtures` is required: the backend launcher otherwise defaults to PostgreSQL. No database setup or migration is needed for this integration.

The browser requests `/api/v1`; Vite forwards `/api` unchanged to `http://127.0.0.1:8000`. To customize, copy `.env.example` to `.env.local` and restart Vite. `PHARMACY_API_TARGET` controls the development proxy. `VITE_DATA_SOURCE=fixtures` explicitly selects the old standalone adapter; HTTP errors never switch adapters automatically. `Backend API mode` describes the selected transport, not server availability or a live pharmacy connection.

This proxy applies only to the development server. A deployed build needs a same-origin `/api` reverse proxy (or an explicitly configured API URL with backend CORS). Frontend `VITE_` values are public; never put credentials in them.

## Run

Use Node.js 22.13+ within version 22, or Node.js 24+ and npm. From this directory:

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite (normally http://127.0.0.1:5173).

```sh
npm test
npm run build
```

The build runs strict TypeScript checking before writing ignored output to `dist/`. Tests cover selection, search, empty results, renewal/review separation, delayed cross-patient responses, errors/retries, pagination and adapter scoping. Existing B03 validation remains separate: `python3 B03/validation/validate.py` from the repository root with its documented dependencies installed.

## Implementation boundary

Patient isolation is checked before display: patient/prescription/shipment detail responses must match the requested record ID, and every prescription or shipment in each HTTP page must belong to the requested patient. A mismatched or missing patient association rejects the whole page through the existing error/Retry UI; valid records from earlier pages and other successful panels remain available. Patient and prescription components also check identity when using alternate adapters. These checks supplement backend ownership enforcement and do not replace full B03 field-schema validation.

`src/services/fixtureWorkspaceService.ts` implements a typed `Pick<WorkspaceService>` of the six patient/prescription/shipment read methods. It supports B03 list envelopes, filtering, pagination and 404/422 failures; a short simulated delay makes loading states visible. Fixture schemas remain owned by B03's validator. UI components consume the service through an injectable prop, and `httpWorkspaceService.ts` implements those same signatures using GET requests, opaque cursors, structured API errors, and a ten-second timeout. Transport/non-JSON errors use a separate error class without invented backend request IDs. Envelope checks are not full runtime B03 schema validation. No unimplemented mutation/AI methods are presented as working services.

Patient workspaces and search-result components are keyed by their context. Effects discard results after unmount, including out-of-order responses for previous patients and searches. A prescription error preserves the loaded patient summary. Search does not silently change the selected patient.

All dates are fixture dates, not current clinical dates. Date-only fill dates use UTC formatting without local-day shifts. Timestamps display an explicit UTC timezone. The fixed demonstration clock is October 26, 2027, 10:00 UTC; elapsed dates never clear renewal flags.

## Manual acceptance

- Avery: `rx_001`, two refills, November 2, 2027 next fill; preparing shipment `shp_001`, with a November 4 estimate and nonfunctional tracking reference.
- Blair: zero refills, no next fill, pending renewal, provider-contact note and October 29 follow-up; pharmacist review is not flagged.
- Casey: delayed shipment `shp_003` linked to `rx_003`; the exception note preserves the unconfirmed estimate.
- Drew: held prescription with pharmacist review required; no linked shipment.
- Emery: no prescriptions; nothing remains from the previously selected patient.
- Search names with mixed case; try an unmatched name and clear the search.
- Use keyboard navigation and a narrow viewport; selected patient buttons expose their pressed state.

Follow-up queues, authoritative clinical references, frontend persistence and authentication are outside this slice. This local demonstration is not a production pharmacy application.

## Shipment panel

Each prescription has an associated shipment panel, beside it on wide screens and below it on smaller screens. Shipment retrieval is scoped by patient, then filtered by both patient and prescription ID across all response pages. Loading, empty, error and retry states are independent of the prescription card. Late responses are discarded on patient changes. No carrier links or live tracking calls are made.

The panel follows Charlie’s compact layout: simulated badge, patient/Rx/shipment IDs, carrier, tracking reference, status, estimated or actual delivery, exception note and last update. Estimates are explicitly not guaranteed. Delivered timestamps replace estimates when status is delivered. B03 currently contains preparing and delayed records only; delivered rendering is covered using a test-only response. The screenshot’s `rx_006`/`shp_006` records are not added or implied to exist.

## CI and integration acceptance

The included `.github/workflows/frontend-validation.yml` retains PR #7's frontend checks and runs `npm ci`, `npm test`, and `npm run build` on all pull requests (including stacked PRs), pushes to `main` or the CI follow-up branch, and manual dispatch. It uses Node 24, read-only repository permissions, npm caching keyed by the frontend lockfile, and a ten-minute timeout. It complements the separate B03 validation workflow proposed in PR #4. No backend, carrier or model calls are made by this frontend workflow.

Use [the demo and integration checklist](docs/DEMO_CHECKLIST.md) to review the five fixture scenarios, keyboard/mobile behavior and eventual HTTP adapter. Record fixture-mode and backend-mode results separately. The workflow must be committed and pushed before GitHub can run it; making it a required status check is a separate team decision.

## Integration verification

With both servers running, select each fictional patient and verify the same prescription/shipment scenarios above. Search and clear the search. Stop the backend: requests should show an error and Retry, never local fixture results. Restart in fixture mode and retry. Browser network requests should target `/api/v1/...` on the Vite origin. Existing UI tests cover stale selection responses; HTTP adapter tests cover routes, query encoding, envelopes, structured failures, network failures and timeout.

## AI Librarian integration

Requires Juan's PR #10 in addition to the read routes. Select a patient to see the staff-facing AI panel. It sends only `{ patient_id, question }` to `POST /api/v1/librarian/query`, using the same `VITE_API_BASE_URL` as the dashboard. Questions are trimmed and limited to 2,000 characters. The 25-second frontend timeout allows time for the backend's 12-second provider timeout plus retrieval. Requests are aborted on patient changes; late responses cannot populate another patient's workspace.

The separate `librarianService.ts` validates successful responses against the existing B03 v0.1.1 JSON Schema with date-time checking, verifies the patient ID, rejects duplicate source IDs and unresolved claim citations, and renders the answer, per-claim source links, source excerpts/locators/retrieval times, missing information, review reasons, limitations and request reference. Locators and model text are rendered as plain text. These checks do not establish clinical or factual correctness; grounding remains a backend responsibility.

The backend must have `GROQ_API_KEY` set in its process environment for supported record questions that invoke the hosted model. The current launcher does not load a dotenv file. Configure credentials privately on the backend, then restart it; never put a provider key in a `VITE_` variable or commit it. Missing-evidence and clinical-escalation paths can work without a provider call. The standalone `VITE_DATA_SOURCE=fixtures` mode explicitly disables questions rather than inventing answers.

Retryable errors offer **Retry question**, which resends the original submitted question. Other errors retain the editable input. A new submission clears the previous answer. `SERVICE_UNAVAILABLE` is handled safely for compatibility with PR #10, but remains outside the B03 error-code enum and still needs team reconciliation. No shared contract or backend implementation was changed by this UI work.

See [AI integration handoff](docs/AI_INTEGRATION_HANDOFF.md) for review findings, validation, merge dependencies, and the joint test checklist.
