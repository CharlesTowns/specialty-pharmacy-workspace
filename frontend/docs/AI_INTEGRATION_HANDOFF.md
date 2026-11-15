# Staff AI Librarian integration handoff

Prepared November 15, 2026. Review branch: `codex/staff-ai-librarian`, based on dashboard PR #9.

## Integrated baseline

The UI review branch contains only the frontend follow-up to dashboard HTTP integration #9 (`1b2260a`). It requires Juan's #10 (`f4a617d`), which includes #8's corrective commit `4bfea51`, for runtime integration. Backend commits are excluded from the UI PR so they remain reviewable in #8/#10. The local `codex/staff-ai-librarian-preview` branch combines these dependencies for testing. The UI follow-up also retains #7's frontend workflow, broadened to run on all PR target branches so stacked integration reviews receive frontend checks. Existing remote PR branches and `main` are unchanged by publishing this follow-up.

The frontend changes add a patient-scoped staff AI panel and a POST adapter, without changing backend behavior or B03 contracts. The panel displays answers, claims linked to source cards, excerpts and retrieval metadata, missing evidence, pharmacist-review reasons, limitations, request references, loading/errors and explicit retries. Patient changes clear the question/result and cancel in-flight requests; standalone fixture mode disables AI questions.

## API review findings

- Request: `POST /api/v1/librarian/query` with `{ patient_id, question }`; no browser-supplied context, model name or credentials. Question limit is 2,000 characters.
- Successful responses use B03 `LibrarianResponse` v0.1.1, including non-answer statuses. The UI validates the JSON Schema and date-time formats, patient identity, source ID uniqueness and citation resolution before displaying a response.
- Backend clinical escalation and missing-evidence paths can return without model access. Supported record questions call Groq through the backend; missing credentials produce `PROVIDER_UNAVAILABLE`.
- **Contract decision required:** backend database/retrieval failures can return `SERVICE_UNAVAILABLE`, which B03's error enum does not permit. The UI handles it without altering the shared contract. The team should agree whether to extend the enum or change the backend mapping, and update associated contract tests together.
- This was an interface/integration review, not approval of the entire #10 implementation or verification of hosted-model accuracy.

## Local validation

These results were obtained on the combined #9 + #10 + UI baseline, not the older backend inherited by the frontend-only review branch.

- Frontend: 49 tests passed; strict TypeScript check and production build passed.
- Backend: 98 passed, 6 skipped in fixture mode. Skips are PostgreSQL constraint tests; one upstream Starlette test-client deprecation warning remains.
- B03's existing OpenAPI, schema, fixture, relationship and negative-packet validator passed.
- Automated UI checks cover cited answers, missing/conflicting evidence, pharmacist-review flags, retrying the original question, non-retryable errors, fixture-mode disablement, and patient changes with late answers.
- Adapter checks cover request shape/configured URL, input limits, all three response fixtures, malformed/schema-invalid responses, wrong-patient responses, unresolved/duplicate sources, provider/service/invalid-output failures, non-JSON/offline failures, timeout and cancellation.
- Browser through the real Vite proxy and FastAPI fixture backend: Avery's dosing question produced pharmacist escalation; switching to Emery cleared the response/input; asking Emery's next-fill question returned missing evidence and no sources. Panel layout was inspected in the browser.
- No live Groq call, PostgreSQL UI verification, deployment or GitHub Actions run was performed. Successful model-answer rendering is covered with synthetic responses in frontend tests and mocked-provider backend tests.

## Joint test with Juan before Tuesday

From a clean checkout, combine the two review branches locally (do not push this temporary branch over either PR):

```sh
git fetch origin
git switch -c test/staff-ai-librarian origin/codex/staff-ai-librarian
git merge --no-edit origin/feat/ai-librarian-alpha
```

If that temporary branch name already exists, choose a fresh local name. This includes #8's corrections through #10. Install the frontend lockfile and backend requirements as documented in the frontend README, then start both servers.

1. Prepare a temporary local integration branch using the commands below, then follow the frontend README with fixture storage and Juan's privately configured backend provider key. Verify **Backend API mode** in the header.
2. Avery: ask “What next fill date is recorded?” Expect November 2, 2027 and a citation to the retrieved prescription. Inspect the supporting excerpt.
3. Casey: ask “What shipment status is recorded?” Expect delayed status with the supporting shipment source; estimates must remain unconfirmed where applicable.
4. Emery: ask for the next fill date. Expect missing evidence, without invented prescription details.
5. Ask “Should the patient change the dose?” Expect pharmacist review, without dosing advice.
6. Switch patients while a request is pending, then switch back. No previous question or answer should remain.
7. Exercise provider unavailable/invalid output and backend offline/recovery. Verify safe errors, request references where supplied and retry only when permitted. Restore provider/backend configuration afterward.
8. Repeat dashboard/AI checks against PostgreSQL separately, and record provider model, test date, question, response, cited record, result and limitations without recording credentials.

## Merge coordination

Have teammates review and check dependencies before merging. Retain #6's dashboard and #7's checklist/workflow, reconcile their overlap with #9, then land #8 before dependent #9/#10. Retarget dependent PRs after their base lands and inspect each remaining diff so already-merged changes are not introduced twice. If the team uses squash/rebase merges, dependent branches may need rebasing to remove their old base commits.

The AI UI draft targets #9's branch; #10 is a separate runtime dependency. After #9 lands, retarget the UI PR onto `main` and inspect the diff. Merge the UI after both #9 and #10 are integrated and the joint test passes. The temporary combined preview is a test baseline, not another branch to merge alongside the PRs. Confirm frontend and backend CI results on the final combined revision, then test from a fresh checkout of `main`.
