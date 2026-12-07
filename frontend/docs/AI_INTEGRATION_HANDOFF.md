# Staff AI Librarian integration handoff

Prepared November 15, 2026. Review branch: `codex/staff-ai-librarian`, based on dashboard PR #9.

## Current status — December 7, 2026

PRs #9 and #10 have merged. This branch incorporates current `main` (`ba3ba87`), including the synchronized SERVICE_UNAVAILABLE contract, and is being retargeted to `main` for review. The dashboard startup/proxy instructions and AI setup instructions are both retained. Frontend CI remains included. The November notes below are historical evidence, not outstanding contract dependencies or current test results. Final hosted/PostgreSQL/live-provider verification must be tied to the integrated submission commit. Extra startup tests, full HTTP record-field validation, coverage changes and hosted-demo preparation remain separate.

## Historical integrated baseline

The UI review branch contains only the frontend follow-up to dashboard HTTP integration #9 (`5d09818`, including the patient-isolation correction). It requires Juan's #10 (`f4a617d`), which includes #8's corrective commit `4bfea51`, for runtime integration. Backend commits are excluded from the UI PR so they remain reviewable in #8/#10. The local `codex/staff-ai-librarian-preview` branch combines these dependencies for testing. The UI follow-up also retains #7's frontend workflow, broadened to run on all PR target branches so stacked integration reviews receive frontend checks. Existing remote PR branches and `main` are unchanged by publishing this follow-up.

The frontend changes add a patient-scoped staff AI panel and a POST adapter, without changing backend behavior or B03 contracts. The panel displays answers, claims linked to source cards, excerpts and retrieval metadata, missing evidence, pharmacist-review reasons, limitations, request references, loading/errors and explicit retries. Patient changes clear the question/result and cancel in-flight requests; standalone fixture mode disables AI questions.

## API review findings

- Request: `POST /api/v1/librarian/query` with `{ patient_id, question }`; no browser-supplied context, model name or credentials. Question limit is 2,000 characters.
- Successful responses use B03 `LibrarianResponse` v0.1.1, including non-answer statuses. The UI validates the JSON Schema and date-time formats, patient identity, source ID uniqueness and citation resolution before displaying a response.
- Backend clinical escalation and missing-evidence paths can return without model access. Supported record questions call Groq through the backend; missing credentials produce `PROVIDER_UNAVAILABLE`.
- **Contract update pending:** Charlie approved adding `SERVICE_UNAVAILABLE` to B03 on November 15 and assigned synchronization of schemas, OpenAPI, TypeScript types, examples and validation tests to Juan across #8/#10. Failed required retrieval must stop AI generation while successful dashboard panels remain usable. The UI already handles this code; this follow-up does not modify the shared contract. Re-review #8 after Juan publishes the synchronized update.
- This was an interface/integration review, not approval of the entire #10 implementation or verification of hosted-model accuracy.

## Local validation

These results were obtained on the combined #9 + #10 + UI baseline, not the older backend inherited by the frontend-only review branch.

- Initial frontend baseline: 49 tests passed; strict TypeScript check and production build passed. The November 16 follow-up is recorded below.
- Backend: 98 passed, 6 skipped in fixture mode. Skips are PostgreSQL constraint tests; one upstream Starlette test-client deprecation warning remains.
- B03's existing OpenAPI, schema, fixture, relationship and negative-packet validator passed.
- Automated UI checks cover cited answers, missing/conflicting evidence, pharmacist-review flags, retrying the original question, non-retryable errors, fixture-mode disablement, and patient changes with late answers.
- Adapter checks cover request shape/configured URL, input limits, all three response fixtures, malformed/schema-invalid responses, wrong-patient responses, unresolved/duplicate sources, provider/service/invalid-output failures, non-JSON/offline failures, timeout and cancellation.
- Browser through the real Vite proxy and FastAPI fixture backend: Avery's dosing question produced pharmacist escalation; switching to Emery cleared the response/input; asking Emery's next-fill question returned missing evidence and no sources. Panel layout was inspected in the browser.
- No live Groq call, PostgreSQL UI verification, deployment or GitHub Actions run was performed. Successful model-answer rendering is covered with synthetic responses in frontend tests and mocked-provider backend tests.

## Patient-isolation follow-up — November 16, 2026

Charlie reproduced a wrong-patient prescription displayed under another patient's heading. The fix is committed in #9 (`5d09818`) and carried into #12. Detail responses must match the requested record ID; all prescription/shipment HTTP page items must match the requested patient. Mixed/later pages are rejected as a whole. Patient/prescription components also guard alternate adapters. Valid earlier pages and other successful panels remain available; Retry recovers without accepting the invalid records.

Thirteen added regression cases cover the missing defenses, with eleven failing before the fix and two confirming valid ownership is still accepted. The dashboard suite now has 37 tests and the combined AI frontend suite has 62. Duplicate shipment retrieval, cancelled-shipment wording and latest-shipment/45-day filtering remain separate follow-ups, per Charlie's MVP priorities.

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
