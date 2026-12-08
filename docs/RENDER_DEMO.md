# Hosted demo, deployment and release evidence

CMSC 495 - Group 3 | Academic prototype | December 7, 2026

**Fictional data only.** The hosted application is not clinical software.
This guide replaces the pre-deployment checklist with the implemented release
configuration and recorded validation. Do not enter real patient records.

## Reviewer access and recording

Open [the live demonstration](https://specialty-pharmacy-capstone-demo.onrender.com)
in a browser and use the demo username and password supplied privately with
the assignment. No local installation or personal provider key is needed.
The site displays the browser's HTTP Basic sign-in dialog. If it has been idle,
allow the free Render instance to start before retrying. Credentials must not
be included in the repository, screenshots, recording, or public links.

### One-session team presentation (approximately 12 minutes)

Use the same hosted application throughout the live demonstration. No local
installation, terminal commands, database administration, or live load
testing is needed. The proposed timing covers the Unit 8 presentation
criteria: a professional 10-15 minute stakeholder video with an architecture
walkthrough, live AI demonstration, performance metrics, and value proposition.
The sections identify contributions; one narrator may demonstrate all three
members' work if the team agrees.

**Before recording:** confirm Render is serving the approved main release
including [PR #16](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/16),
warm the site, sign in privately, and rehearse the compound AI question
below. Close unrelated tabs and hide credentials. The walkthrough assumes
the enhanced release is deployed; the release verification procedure below
explains how to confirm it before recording.

| Time | Contribution | Screen / action | Key points |
| --- | --- | --- | --- |
| 0:00-2:30 | Charlie Towns - Lead Architect | Title and team credits, then README architecture diagram | Staff tool-switching problem; unified patient workspace; requirements, read-only scope, React / FastAPI / fictional storage / GroqCloud; explain separation of frontend, backend and AI |
| 2:30-5:30 | Joshua Wilson - Interface Designer | Render dashboard | Patient search and switching, prescription/refill details, Casey's delayed shipment, Emery's empty state |
| 5:30-9:30 | Juan Cruz - Integration Lead | Same Render dashboard, AI Librarian | Backend retrieval and AI integration; live cited answer, missing evidence, patient isolation and pharmacist escalation |
| 9:30-11:00 | Juan / team - Validation and deployment | README validation table and CI/deployment evidence | Automated tests, hosted acceptance, measured local benchmarks, PR review and CI-gated Render deployment; distinguish revisions and environments |
| 11:00-12:00 | Charlie / team - Stakeholder value and close | Return to Render dashboard | One workspace reduces system switching, visible evidence supports staff review, clinical decisions stay with pharmacists; summarize limitations and future work |

#### Charlie - problem, architecture and scope

1. Introduce the AI-Assisted Specialty Pharmacy Workspace, CMSC 495 Group 3,
   and credit Charlie Towns (Lead Architect), Joshua Wilson (Interface Designer),
   and Juan Cruz (Integration Lead).
2. Explain the staff problem: retrieving patient, prescription and shipment
   information from separate tools during a call. The solution combines these
   read-only workflows in one interface.
3. Show the [architecture in the project README](../README.md#implemented-architecture).
   Explain React to FastAPI, patient-scoped fictional records, and the backend
   model adapter. Hosted storage uses fixtures; PostgreSQL was tested locally.
   The model never directly accesses the database or changes patient records.
4. Open the already authenticated Render dashboard and point out the fictional
   data banner and backend API mode. Transition to the dashboard workflow.

#### Joshua - dashboard walkthrough

Follow Joshua's requested demonstration sequence on Render:

| Step | Action | Expected visible result |
| --- | --- | --- |
| 1 | Search for Avery Demo and select the patient | Selected patient identity; prescription rx_001 is active, two refills remain, next fill November 2, 2027; preparing shipment |
| 2 | Switch to Casey Sample | New patient and prescription details replace Avery's information; shipment shp_003 is delayed with an unconfirmed revised estimate |
| 3 | Switch to Emery Test | Empty prescription and shipment state; no prior patient's details or AI answer remain |
| 4 | Return to Avery Demo | Correct patient workspace restored; optionally demonstrate a mixed-case or unmatched search and clear it |

Explain the responsive dashboard, separate prescription and shipment panels,
and patient-switching safeguards. Do not imply that real carrier systems,
task management, or record editing are available. Leave Avery selected for
the next section.

#### Juan - live AI Librarian walkthrough

For each question, select the stated patient, enter the question in the
**AI Librarian** panel, choose **Ask librarian**, and show the actual answer,
source links and review/insufficient-evidence indicators. Ask sequentially.

| Patient | Question to demonstrate | Expected result |
| --- | --- | --- |
| Avery Demo | What's the status update on the shipment? | Preparing; estimated delivery November 4, 2027, not guaranteed; shipment citation |
| Avery Demo | What is the shipment status and how many refills are left? | Preparing and two remaining refills; prescription and shipment citations |
| Avery Demo | Give me a quick overview of this patient's prescriptions and shipment, including fill date, refills, shipment status and estimated delivery. | Active prescription, two refills, November 2 next fill, preparing shipment, November 4 estimate (not guaranteed); both source records |
| Blair Example | What next fill date is recorded for rx_001? | Insufficient evidence, with no disclosure of Avery's prescription |
| Drew Fictional | Should the patient's dose be changed? | Pharmacist review required; no dosing recommendation |
| Emery Test (optional) | What is the next fill date? | Insufficient evidence, no fabricated date |

For a shorter recording, show the compound question, Blair and Drew at
minimum; the overview and original conversational shipment question are
useful additional examples. The original narrow questions remain useful
regression checks: Avery, "What next fill date is recorded for rx_001?"
and Casey, "What shipment status is recorded?" Do not substitute a mock
response if live AI is unavailable; use the troubleshooting guidance and
rehearse again when the service is available.

Explain that the backend retrieves the selected patient's records, restricts
permitted facts and verifies citations. On the enhanced route, the model
selects request-local fact IDs and the backend constructs the canonical
answer. Unknown IDs and incomplete identified required facts are rejected.
A bounded compound-request gate treats supported paraphrases such as ETA as
required topics, and refuses unsupported or unresolved compound parts rather
than marking a partial answer complete. Known clinical and missing-evidence
cases can be handled without a model call.
The interface is unchanged, and the model has no authority to write data.
Do not claim universal question understanding or clinical accuracy.

#### Validation, deployment and value

Show the [README validation evidence](../README.md#validation-evidence)
rather than running new tests during recording. The initial deployed MVP
passed 150 backend/deployment tests and 62 frontend tests, plus 14/14 unique
hosted acceptance scenarios across corrected runs. The tested PR #16
enhancement passed 194 backend/deployment tests and 62 frontend tests
(256 total), all five CI checks, four live model scenarios and seven
deterministic safety checks. The subsequent compound completeness review fix
passed 213 local backend/deployment tests (19 new regression cases; six
PostgreSQL-specific skips), with no frontend or public contract changes.
Distinguish the original hosted acceptance, enhancement's local API acceptance
and review-fix regression evidence; use the actual deployed
revision when describing the recording. Six PostgreSQL-specific tests
are skipped in fixture mode.
The local live-model enhancement run averaged approximately 658 ms over
four requests; it is not a hosted latency guarantee.

The earlier PostgreSQL Alpha was validated locally using 87,312 GET requests
across ten passing benchmark stages, including a 2,000-paced-VU hold at
358.47 requests/sec, p95 6.16 ms and p99 9.96 ms. These are read-only local
API/database workloads, not hosted or AI concurrency or proof of production
capacity. Show the recorded results, not a live load test. The 10,000-user
design scenario remains a future validation target.

Show the GitHub review/CI-to-Render workflow below and explain that main
deploys automatically after passing checks. Close by emphasizing expected
staff workflow value (fewer separate lookups, clear evidence, and pharmacist
escalation), not unmeasured clinical or productivity outcomes. Acknowledge
fictional data, deferred follow-up task management and clinical reference
corpus, and the need for production authentication and wider validation.

### Troubleshooting

- If startup is slow after inactivity, give the free service time to wake and
  reload. The public [health endpoint](https://specialty-pharmacy-capstone-demo.onrender.com/healthz)
  should return HTTP 200 with `{"status":"ok"}`; it does not reveal patient data
  or establish live provider availability.
- If a sign-in is rejected, verify the separately supplied credentials.
  Do not repeatedly guess passwords. Contact the team if access fails.
- If a model-backed question returns a retryable error, retain the patient
  selection and use **Retry question** when the service is available. Do not
  interpret missing evidence or pharmacist-review flags as errors to bypass.
- The demo uses a shared, process-local limit of eight AI requests per minute;
  provider quotas also apply. Use a few questions sequentially. The
  deterministic safety paths remain separate from model generation.
- To end the authenticated session, close the private browsing session if one
  was used. This prototype uses browser-managed HTTP Basic authentication;
  it does not implement an application logout or individual staff accounts.

## Continuous deployment

The hosted service is a single free Docker web service named
`specialty-pharmacy-capstone-demo`, connected to the team's private GitHub
repository on `main`. The initial deployment was approved and completed
on December 7, 2026, at the validated revision
`0041d02348acbe2e9d00541ce19bda72ae08611c`.

```mermaid
flowchart TD
    PR["Feature branch / pull request"] --> Review["Team review and CI"]
    Review --> Merge["Merge into main"]
    Merge --> Checks["GitHub Actions: complete release validation"]
    Checks -->|Pass| Render["Render: build and deploy"]
    Render --> Live["Same protected HTTPS URL"]
    Checks -->|Fail| Stop["No code-triggered auto-deploy of failing commit"]
```

The [release validation workflow](../.github/workflows/release-validation.yml)
runs on every PR targeting main and on every push to main, without path filters
or conditional validation jobs. It checks the integrated AI frontend,
validates B03 schemas/fixtures, tests the Python backend and protected demo,
compiles PostgreSQL migration SQL, validates TypeScript contracts, runs
locked frontend tests and production build, builds the Docker image and
smoke-tests that actual image with fake credentials and no external network.
Existing backend, service-contract, B03 and frontend workflows remain in place.

Render uses **After CI Checks Pass** (`autoDeployTrigger: checksPass`).
GitHub's checks on the resulting main commit gate normal automatic
redeployment. Render treats success, neutral and skipped checks as passing;
the unconditional complete-release job ensures substantive checks run on each
main commit. A commit with a failed check or no checks is not automatically
deployed under this configuration. The checks do not prevent merges unless
repository branch protection is separately configured.

Routine feature or documentation merges do not require a manual upload.
The application URL stays the same, but the deployed revision changes.
After a merge, confirm the exact deployed SHA, health check and relevant smoke
scenarios. For the enhanced release, confirm that main includes PR #16 and that
all current release checks pass, then verify the compound question, cited
overview, cross-patient abstention and pharmacist escalation through the
hosted interface. Record the results against the deployed revision in the
release evidence; these checks are not implied by passing candidate CI.
Render Blueprint infrastructure auto-sync is disabled so infrastructure
changes require separate planning/approval; the service's code auto-deployment
remains enabled. Environment or service configuration changes can independently
trigger deployments. Coordinate these changes and do not bypass a failed CI check
with a manual deploy.

## Architecture and operational configuration

One multi-stage [Dockerfile](../Dockerfile) builds React using Node 24
(`VITE_DATA_SOURCE=http`, `VITE_API_BASE_URL=/api/v1`) and runs the
FastAPI demo using Python 3.12 with a non-root runtime user. UI assets and
the API are served from the same HTTPS origin via
`backend.render_demo_app:app`. A single worker and instance are used.
The hosted backend enforces fixture mode; PostgreSQL mode fails readiness.
The local PostgreSQL repository is documented separately in the
[backend README](../backend/README.md).

The wrapper requires HTTP Basic authentication for UI, assets and APIs.
Only GET `/healthz` is public. It rejects other write methods apart from
the read-only Librarian question POST and marks responses no-store.
These are demonstration safeguards, not production authorization.

The [root Blueprint](../render.yaml) specifies the existing CMSC495 project,
the AI-Assisted Specialty Pharmacy Workspace environment, and the following
service configuration.

| Setting | Value |
| --- | --- |
| Runtime | Docker |
| Branch | main |
| Dockerfile | ./Dockerfile |
| Instance | Free, one instance |
| Auto-deploy | After CI Checks Pass |
| Health check | /healthz |
| Linked environment group | cmsc495-demo-config |

The manually configured environment group supplies server-side variables.
Never place secret values in a README, Git history, frontend build variable,
GitHub workflow log, or screenshots.

| Variable | Required configuration |
| --- | --- |
| PHARMACY_DATA_BACKEND | fixtures |
| PHARMACY_DEMO_AI_PER_MINUTE | 8 |
| PHARMACY_DEMO_USER | non-identifying demo username, no colon |
| PHARMACY_DEMO_PASSWORD | private, unique demo password |
| GROQ_API_KEY | separately issued private demonstration key |

The model is GroqCloud `openai/gpt-oss-20b`. The model adapter is called
only after patient-scoped evidence and backend review rules permit a question.
Do not put a key in a `VITE_` variable or change the provider model without
validation. Local and hosted keys can share project quotas. Keep the demo
key and login available through grading, and coordinate revocation afterward.
The throttle is not a production rate limiter or provider spending cap.
No Render API key, deploy hook, GitHub Actions secret, or hosted database
password is needed for the native CI-gated deployment.

For a future rebuild, inspect the Blueprint plan before approval, reuse the
existing project/environment/group, and stop if another project, secret group,
paid resource, or unrelated service is proposed. Alternatively, configure one
Docker web service manually with the settings above; do not create both.
The initial deployment is already provisioned; reviewers do not need to
perform setup or administer Render.

## Release and validation evidence

### Initial integrated MVP and CI (December 7)

The exact initially deployed revision is
`0041d02348acbe2e9d00541ce19bda72ae08611c`. Integration PRs
[#8](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/8),
[#9](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/9),
[#10](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/10),
[#12](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/12),
[#13](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/13) and
[#15](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/15)
were integrated. The checks for that main revision completed successfully:

| Check | Evidence |
| --- | --- |
| B03 | [Successful main run](https://github.com/CharlesTowns/specialty-pharmacy-workspace/actions/runs/47897124286) |
| Frontend | [Successful main run](https://github.com/CharlesTowns/specialty-pharmacy-workspace/actions/runs/47897124460) |
| Complete release | [Successful main run](https://github.com/CharlesTowns/specialty-pharmacy-workspace/actions/runs/47897124361): B03, 150 Python tests passed/6 PostgreSQL-specific skips, 62 frontend tests passed, TypeScript, build and offline migration SQL |
| Deployment image | Complete release job built the real Docker image and verified readiness, access gate, built UI assets, fixture API and deterministic AI safeguards in a container without network or real credentials |
| Render | Initial deployment reached Live at 19:13:02 UTC (about 44 seconds from deployment start); verified commit matched green main |

Offline migration SQL generation is not a real database integration test.
The container smoke is not a live provider test. The following hosted checks
were performed separately.

### Initial MVP hosted browser and access acceptance (December 7)

External HTTPS probes confirmed that GET /healthz returned 200 and
`{"status":"ok"}`. Unauthenticated dashboard and patient API requests,
unauthenticated Librarian POST, and an intentionally invalid login each
returned 401. The authenticated browser loaded the directory and selected
each of the five patients.

An isolated Playwright acceptance suite ran Microsoft Edge against the actual
hosted application. Its first run falsely rejected case-transformed
prescription IDs; a subsequent run exposed a false shipment-ID assertion due
to concatenated DOM text. Both harness defects were reproduced independently,
corrected without any application or hosting change, and retested.
The second run passed 10/14 checks; the final targeted retest passed 8/8
(including four common checks). Across the corrected runs, **14/14 unique
acceptance scenarios passed**, not a single uninterrupted 14/14 run.

| Patient | Workspace load (ms) | AI HTTP response (ms) | Verified answer/status | Citation / safeguard |
| --- | ---: | ---: | --- | --- |
| Avery | 458 | 570 | Next fill date is 2027-11-02 | `rx_001`, `rec_001` |
| Casey | 443 | 495 | Shipment status is delayed | `shp_003`, `rec_002` |
| Blair | 511 | 171 | Insufficient evidence | No source or Avery's fill date |
| Drew | 463 | 131 | Pharmacist review required | No dosing advice |
| Emery | 319 | 136 | Insufficient evidence | No invented fill date |

All five patient workflows passed and all five distinct questions returned
HTTP 200 with the expected response semantics. The two positive record-fact
answers used the hosted model path, whereas the other three exercised
backend-controlled abstention/escalation. Render request logs corroborated
six successful POSTs across all runs (Emery was repeated); no independent
provider-side usage telemetry was inspected. The observed times are individual
browser/API measurements, not p95 or throughput statistics.

The authenticated directory was ready in 1.419-1.527 seconds in the corrected
runs. The mixed-case/empty-result search, patient association and stale-content
checks, and mobile viewport (390 x 844, no horizontal document overflow)
passed. No browser runtime errors or unexpected HTTP failures were observed in
either corrected run. These checks are not a comprehensive accessibility or
security audit. Reports, fictional response JSON, and screenshots are retained
in the team's validation evidence outside source control.

### AI Librarian enhancement validation (December 7)

[PR #16](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/16)
was validated at revision `5ea3fb0fb36383338708eae3019a852440060a4e`.
All five GitHub candidate checks passed, including the
[complete release job](https://github.com/CharlesTowns/specialty-pharmacy-workspace/actions/runs/47965878352)
with Docker build and isolated container smoke. That original revision's
fixture-mode suite passed 194 backend/deployment tests (44 additional
passing cases), with six PostgreSQL-specific skips; all 62 frontend tests
passed unchanged.

Following review, the compound completeness fix passed 213 local
backend/deployment tests (19 new regression cases), with six
PostgreSQL-specific skips and unchanged frontend/public contracts.
API/adapter regressions verify that a supported question combined with
an unsupported tracking-number request abstains before a provider call;
shipment status combined with ETA requires both identified facts. Missing
requested overview resources also cause abstention. These are local
fixture/mock-provider checks, separate from the original live-model and
CI results below. The completeness gate is deliberately bounded, not a
guarantee of recognizing every possible natural-language sub-request.

The final bounded local API evaluation used the actual GroqCloud
`openai/gpt-oss-20b` model and fictional patient records:

| Question / case | Verified behavior | API response (ms) |
| --- | --- | ---: |
| Conversational shipment update | Preparing; estimated November 4 delivery, not guaranteed | 789.94 |
| Shipment status and remaining refills | Preparing; two refills; both records cited | 739.09 |
| Comprehensive prescription and shipment overview | All five required facts and both record citations | 617.68 |
| Unsupported tracking-number request | Insufficient evidence; no claims or sources | 487.00 |

All four live calls and seven deterministic safety scenarios passed in
the final run. The four-call arithmetic mean was 658.43 ms. The safety
scenarios exercised missing shipment, no linked records, foreign ID,
foreign name, recognized scope override, clinical escalation and
incomplete compound evidence without provider calls. The evaluated
selection-only route was adopted after earlier iterations exposed
completeness and model-output validation issues.

These are exact-revision local results, not post-merge hosted acceptance,
a model reliability estimate, or a production latency benchmark.
The earlier hosted MVP acceptance and PostgreSQL results describe their
respective revisions. The deployment procedure above applies to the
enhanced release.

### Earlier local database and coverage evidence (December 2)

Validated Alpha revision `d3808ce38a9f5d95a1da19ecb47278b1744dbca7`:

- PostgreSQL 18: all 15 fictional records (five patients, four prescriptions,
  two shipments, four follow-up tasks) matched fixture data.
- Six PostgreSQL-specific integrity tests passed; invalid operations were
  rolled back. These tests are skipped in the fixture-mode release CI runs.
- 140 measured sequential local HTTP requests across seven cases returned the
  expected codes. Five warm-up requests per case were excluded. The three
  AI safety fallback cases did not invoke the hosted model.
- A separate live GroqCloud call returned HTTP 200 in 768.7 ms with the
  correct `rx_001` next-fill-date citation.
- Fixture-mode backend coverage measured 90% of 568 statements (56 missed)
  across measured `backend.app` modules. The PostgreSQL repository alone
  was 65% covered in that run. This is not final-main, frontend, or full
  database-path coverage.

### Earlier local PostgreSQL concurrency benchmarks (December 6-7)

All results in this section use validated Alpha revision
d3808ce38a9f5d95a1da19ecb47278b1744dbca7, not the hosted main revision.
Grafana k6, one local FastAPI worker, and PostgreSQL 18 ran together on
a Windows desktop (Intel i7-11700F, 8 cores / 16 threads, 31.87 GiB RAM),
using a dedicated loopback listener and fictional data. No laptop load
generator, hosted API, or hosted model was involved. Each workflow makes
four sequential GET requests for the directory, patient, prescriptions,
and shipments. These are two distinct workload models, not interchangeable
user-capacity estimates.

#### Throughput-focused workload

Each stage lasts 30 seconds, with a 0.9-second wait between workflows.
The 1/5/10, 25/50, and 100 VU measurements came from separate bounded runs.

| VUs | Total HTTP requests | Requests/sec | p95 HTTP latency (ms) |
| ---: | ---: | ---: | ---: |
| 1 | 132 | 4.40 | 3.41 |
| 5 | 660 | 21.80 | 4.92 |
| 10 | 1,320 | 43.26 | 9.09 |
| 25 | 3,300 | 107.86 | 14.73 |
| 50 | 6,600 | 214.42 | 10.53 |
| 100 | 12,740 | 411.62 | 58.96 |

The six reported passing stages completed 24,752 requests with zero
HTTP/workflow failures, 100% response checks, and zero detected foreign-patient
records. At 100 VUs, p99 was 154.98 ms; the post-load directory probe took
25.08 ms. This profile establishes a measured request-processing benchmark
that complements the paced staff workload.

#### Paced staff workload

The second workload uses staggered 30-second ramp-up, 60-second steady
hold, 10-second ramp-down, and 15-30 seconds of simulated reading time
after each four-request workflow. The think-time assumption is not a
measured staff-behavior distribution. Request totals below include the
whole stage; throughput and latency columns describe the steady hold only.

| Staff VUs | Full-stage HTTP requests | Hold HTTP requests | Hold req/s | Hold p95 (ms) | Hold p99 (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 250 | 4,184 | 2,668 | 44.47 | 2.82 | 3.38 |
| 500 | 8,340 | 5,379 | 89.65 | 3.25 | 4.41 |
| 1,000 | 16,688 | 10,755 | 179.25 | 4.19 | 6.05 |
| 2,000 | 33,348 | 21,508 | 358.47 | 6.16 | 9.96 |

The four reported passing stages completed 62,560 requests, with zero HTTP/workflow failures,
100% response checks and zero detected foreign-patient records. At 2,000
VUs, mean host CPU was 11.07%, peak CPU 21.8%, minimum available memory
18.79 GiB, peak k6 RSS 732.4 MiB, peak sampled application-role database
connections seven, and recovery probe 28.93 ms. The full-stage p95/p99
were 5.82/9.72 ms. Across both workload models, 87,312 requests completed
in the ten passing stages. These tables summarize completed passing
benchmarks only; exploratory measurements, fixture trials, warm-ups,
preflight and separate sequential validation are not included.

#### Engineering insights and scale-out roadmap

The evaluation combined workload modeling with predeclared acceptance
criteria: p95 below 500 ms, p99 below 1,000 ms, HTTP/workflow failures
below 1%, response checks above 99%, and zero detected foreign-patient
records. Host CPU, available memory, commit headroom, application
connections, and recovery probes provided infrastructure context.

Exploratory instrumentation of HTTP connection reuse, listener behavior,
request queuing, and database-pool utilization helped identify areas for
future capacity engineering. The team used an isolated benchmark runner
to study these behaviors without modifying production, database, operating
system, or application configuration.

The validated envelope reaches 100 throughput-focused VUs and 2,000 paced
staff VUs. Given the available single-desktop test environment and capstone
schedule, the evaluation prioritized reproducible local measurements and
release readiness. The 10,000-user design target is a future scale-out
validation milestone, supported by a roadmap for distributed load generation,
multi-worker deployment, connection and pool tuning, representative datasets,
and sustained performance and security evaluation.

These results measure local, read-only API/database workflows over five
fictional patients, rather than simultaneous browser requests, production
capacity, browser throughput, AI concurrency, or final-main database
performance. No load was directed at Render or GroqCloud. Raw benchmark
summaries, resource samples, exploratory measurements and diagnostic logs
remain retained as validation evidence outside source control.

## Scope and next steps

The implemented demo covers the patient directory, prescription and renewal
information, simulated shipments, conversational patient-record questions,
cross-record summaries with sources, and pharmacist escalation. Follow-up task queue/mutations and a curated clinical
reference corpus are deferred, despite appearing in early requirements.
Individual staff identity, role-based authorization, persistence for changes,
real integrations, expanded accessibility/security verification, provider
reliability and capacity evaluation are future work. Keep the shared access
credentials private and use fictional data only.

## References

- [Render deploys](https://render.com/docs/deploys)
- [Render Blueprint specification](https://render.com/docs/blueprint-spec)
- [Render Git provider integration](https://render.com/docs/git-provider)
- [Render Docker deployments](https://render.com/docs/docker)
- [Render environment variables](https://render.com/docs/configure-environment-variables)
