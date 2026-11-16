# Dashboard acceptance and integration checklist

Use this checklist for the fixture dashboard and repeat it in HTTP mode against Juan’s backend. A passing fixture run does not establish that the backend works. Use fictional records only; the fixed demonstration clock is October 26, 2027 at 10:00 UTC.

## Run record

Copy these fields into the review or test notes for each run. Unchecked items are not claims of completed testing.

- Commit / branch:
- Reviewer / date:
- Mode: fixture adapter / HTTP adapter
- Backend revision and base URL, if applicable:
- Browser and viewport:
- Outcome and issue links:

## Start the demonstration

From `frontend/`, run `npm ci`, `npm test`, `npm run build`, then `npm run dev`. Open the URL printed by Vite. The default HTTP adapter contacts the backend. Start it explicitly in fixture mode using the frontend README. Set VITE_DATA_SOURCE=fixtures to run the standalone browser adapter. Neither mode contacts a carrier.

- [ ] The fictional-data banner is visible, including while scrolling.
- [ ] No patient is selected initially; the workspace asks the user to select one.
- [ ] Search for `aVeRy` and for a name with leading/trailing spaces. Avery is found.
- [ ] Search for an unmatched name, verify the empty directory message, then clear the search.
- [ ] Changing search alone does not silently switch the selected patient.

## Five-patient walkthrough

| Patient | Prescription expectation | Shipment expectation |
| --- | --- | --- |
| Avery Demo (`pat_001`) | `rx_001`, active, 2 refills, next fill November 2, 2027; renewal not pending and pharmacist review not flagged | `shp_001`, preparing, Demo Carrier, `DEMO-NOT-TRACKABLE-001`, November 4 estimate labeled not guaranteed |
| Blair Example (`pat_002`) | `rx_002`, pending renewal, 0 refills, next fill “Not recorded”; provider-contact note and October 29, 2027 10:00 UTC follow-up; pharmacist review not flagged | No shipment recorded for this prescription |
| Casey Sample (`pat_003`) | `rx_003`, active, 1 refill, next fill November 3, 2027 | `shp_003`, delayed; October 29 estimate and exact exception note: “Simulated sorting delay; revised estimate is unconfirmed.” |
| Drew Fictional (`pat_004`) | `rx_004`, on hold, 0 refills, no next fill; pharmacist review required; renewal not pending | No shipment recorded for this prescription |
| Emery Test (`pat_005`) | No prescriptions recorded; no previous patient's prescription remains | No prescription-linked shipment panel is rendered |

- [ ] Verify each row against the displayed record IDs and values.
- [ ] Select Avery, then Emery; Avery's records disappear immediately.
- [ ] Select Casey, then Blair; Casey's tracking reference and delay note disappear.
- [ ] Tracking references are plain text, not real carrier links.
- [ ] Date-only values do not shift with the device timezone; timestamps explicitly show UTC.
- [ ] Provider contact is not presented as completed renewal or clinical clearance.

There is no delivered shipment in the existing fixtures. Delivered-time rendering is covered by a test-only response in `src/test/shipments.test.tsx`; do not claim `rx_006` or `shp_006` exists in the demo.

## Keyboard and layout review

- [ ] Use Tab and Shift+Tab through the page; focus remains visible and follows a logical order.
- [ ] Use the skip link to reach the patient workspace.
- [ ] Select patients with keyboard controls; the selected button exposes its pressed state.
- [ ] At a narrow mobile viewport, there is no horizontal page overflow and every patient remains reachable in the directory.
- [ ] On wide screens, shipment details fit beside their prescription; on smaller screens they stack without clipped content.
- [ ] At 200% browser zoom, labels, tracking references, notes and retry controls remain readable and usable.
- [ ] Status and review indicators remain understandable without relying on color.

## Failure and backend integration review

The standalone fixture adapter does not provide interactive fault switches. Existing automated tests inject service failures and delayed promises. For HTTP-mode manual checks, use a controlled local backend failure/delay or browser request blocking; do not disrupt a shared service.

- [ ] Confirm backend startup instructions, base URL and development proxy/CORS configuration.
- [ ] Confirm the app is using the HTTP adapter; observe actual patient, prescription and shipment requests in browser network tools.
- [ ] Confirm list envelopes contain `items` and `next_cursor`; patient filters and search match B03.
- [ ] Verify pagination with enough test records to span more than one page. No duplicate records appear, and search changes reset the directory pagination.
- [ ] Delay a response, switch patients, then allow it to finish. The old response cannot populate the new workspace.
- [ ] A patient-directory failure offers retry; it is not shown as an empty directory.
- [ ] A prescription failure preserves the patient summary and offers retry.
- [ ] A shipment failure preserves prescription details and offers retry; it is not shown as “No shipment recorded.”
- [ ] Restore service availability and confirm retries recover.
- [ ] An unknown single-record patient returns the agreed 404 error, distinct from a known patient with empty related records.
- [ ] Backend relationship validation rejects a shipment whose prescription belongs to another patient. UI filtering is not a substitute for backend enforcement.

## Automated evidence

- [ ] Deliberately return another patient's prescription or shipment from a patient-filtered HTTP request. Show a load error, never the mismatched record or an empty-success state. Mixed valid/invalid pages must be rejected as a whole.
- [ ] Repeat on a later prescription page: previously accepted records remain available, no records from the rejected page appear, and Retry requests that same page.
- [ ] Return the wrong patient ID from a patient-detail request. Show a patient error and do not load related panels. Correct the response and Retry to recover.

Run `npm test` and `npm run build` from `frontend/`. The proposed `Frontend tests and build` GitHub Actions job runs those commands after `npm ci`, using Node 24 and the committed lockfile. It complements Charlie's separate B03 workflow; it does not replace schema/fixture validation.

The frontend suite currently covers selection, search, renewal/review separation, empty results, patient/request failures, retries, stale responses, pagination, shipment association and delivered rendering. It does not establish backend correctness, full accessibility conformance, clinical accuracy or live carrier/model behavior.

Before declaring integration complete, record the HTTP-mode checklist results and link the corresponding CI run. Required status checks are a separate repository-settings decision for Charlie; this workflow does not configure branch protection.

## Local integration evidence — November 10, 2026

Branch: `feature/dashboard-http-integration`, based on backend `cfc7398`, with uncommitted dashboard integration changes.

- Frontend: 24 tests passed; strict TypeScript check and production build passed.
- Backend: 46 tests passed in fixture mode (one upstream Starlette test-client deprecation warning).
- Real HTTP requests through Vite verified all five patients, their prescription/shipment detail and list routes, patient/prescription associations, and opaque cursor pagination with limit 1.
- Browser: backend-mode directory loaded; Casey’s delayed shipment rendered; stopping the backend produced a patient error; restarting and Retry restored Avery’s prescription and preparing shipment.
- Database mode, migrations, deployed hosting, full accessibility review, and GitHub CI for these uncommitted changes were not exercised. Existing automated UI tests cover selection races and the other error/empty states.

## Patient-isolation follow-up — November 16, 2026

- Reproduced the mismatched-record behavior with failing regression tests before the fix.
- Dashboard branch: 37 frontend tests passed; strict TypeScript and production build passed.
- HTTP responses reject mismatched patient ownership (including mixed/later pages and missing ownership) and incorrect requested detail IDs. Screen-level patient/prescription checks also cover alternate adapters.
- UI regression tests verify invalid data is not rendered, valid earlier pages/panels remain available, and Retry recovers. Failures do not silently become empty results or fall back to fixtures.
- Duplicate shipment retrieval, cancelled-shipment wording and a latest-shipment/45-day display policy remain separate follow-ups; no shipment redesign is included.
