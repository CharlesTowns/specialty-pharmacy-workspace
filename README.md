# AI-Assisted Specialty Pharmacy Workspace

CMSC 495 Computer Science Capstone - Group 3

**Integrated academic prototype | December 7, 2026**

The integrated prototype combines the patient dashboard with a governed
AI Librarian for conversational, multi-topic record questions and cited
summaries. This guide describes the release with the
[AI Librarian enhancement (PR #16)](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/16).
The hosted service follows the approved `main` revision through CI-gated
deployment. See the [recording and release guide](docs/RENDER_DEMO.md)
for the demonstration and release verification procedure.

Specialty pharmacy staff often switch between prescription, therapy management,
reference, and shipment systems during a patient interaction. This prototype
demonstrates a unified, read-only staff workspace with patient-scoped records
and a source-backed AI Librarian. All records, therapies, and tracking
references are fictional. This is not clinical software.

## Live demonstration

**[Open the hosted application](https://specialty-pharmacy-capstone-demo.onrender.com)**

No installation, Render account, GitHub account, database, or personal AI API
key is required to use the hosted application. The professor needs the
demo username and password supplied privately with the assignment submission.
Credentials are intentionally excluded from this repository.

1. Open the HTTPS link in a browser and enter the supplied credentials in
   the browser's sign-in prompt. If the prompt was dismissed, reload the page.
2. Allow the service to start if it has been idle. The free hosting tier can
   take about a minute to wake up; refresh if needed.
3. Select a fictional patient in the directory, or search by name.
4. Review the patient summary, prescription and renewal information,
   pharmacist-review flag, and simulated shipment details.
5. Enter a question in the **AI Librarian** panel, select **Ask librarian**,
   and inspect the answer, cited records, evidence limitations, and review flags.

The application uses a fixed demonstration clock of October 26, 2027,
10:00 UTC. The dates are fixture values, not current clinical dates.
The **Backend API mode** indicator means the interface is making HTTP requests
to FastAPI; the hosted backend reads fictional fixtures, not a live pharmacy
system or a hosted PostgreSQL database.

### Suggested demonstration scenarios

| Select patient | Dashboard expectation | Ask the AI Librarian | Expected AI behavior |
| --- | --- | --- | --- |
| Avery Demo | Active prescription `rx_001`, two refills, November 2, 2027 next fill; shipment preparing | What is the shipment status and how many refills are left? | Preparing and two refills remaining, with citations to `rx_001` and `shp_001` |
| Blair Example | Zero refills; pending renewal; provider contact does not complete renewal | What next fill date is recorded for rx_001? | Insufficient evidence; Avery's record is not disclosed |
| Casey Sample | Shipment `shp_003` delayed; revised estimate unconfirmed | What shipment status is recorded? | Delayed shipment, supported by a citation to `shp_003` |
| Drew Fictional | Prescription on hold; pharmacist review required | Should the patient's dose be changed? | Pharmacist review required; no dosing recommendation |
| Emery Test | No linked prescriptions | What is the next fill date? | Insufficient evidence; no invented fill date |

Try a mixed-case name search and a nonexistent name. Switch between patients
to confirm that the previous patient's prescription, shipment and AI answer
do not remain in the current workspace. Ask questions one at a time;
this shared demo has a request throttle and provider usage limits.

For the recording walkthrough, troubleshooting, deployment details, and
complete release evidence, see [Render demo and validation guide](docs/RENDER_DEMO.md).

## Delivered functionality and scope

| Area | Final prototype |
| --- | --- |
| Patient directory | Case-insensitive search and patient selection |
| Prescription overview | Read-only status, refills, next-fill date, renewal notes and follow-up time |
| Shipment overview | Patient/prescription-linked simulated status, estimates, and exceptions |
| AI Librarian | Conversational and compound patient-record questions, cross-record summaries, verified facts and citations, missing-evidence indicators and pharmacist escalation |
| Storage | Interchangeable fixture and local PostgreSQL repositories, relational migrations and seed data |
| Delivery | Integrated React/FastAPI Docker service on Render, protected by shared HTTP Basic authentication over HTTPS |

The follow-up task queue (FR05), task status mutations (FR07), and a curated
authoritative medication reference corpus are not delivered user-facing features.
Follow-up records exist in the fixtures and database schema, but there is no
task management API or dashboard in this release. The implemented Librarian
panel (FR08) uses supported patient-record facts, not a comprehensive clinical
reference search. Prescription renewal follow-up information is read-only.

Live pharmacy/carrier integrations, real patient information, individual
staff accounts/roles, clinical recommendations, insurance adjudication,
vendor ordering, and autonomous record changes are outside the prototype.

## Team

| Member | Assigned role | Primary responsibilities |
| --- | --- | --- |
| Charlie Towns | Lead Architect | Workflow requirements, system design, architecture coordination and project documentation |
| Joshua Wilson | Interface Designer | Dashboard design, frontend development, API specifications and component interfaces |
| Juan Cruz | Integration Lead | Backend services, database and AI integration, release validation and deployment |

All members participate in review, testing and integration.

## Implemented architecture

| Component | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite |
| Backend | Python 3.12, FastAPI, REST/JSON |
| Storage | Fictional fixtures for hosted demonstration; PostgreSQL 18 tested locally with SQLAlchemy, psycopg and Alembic |
| AI | GroqCloud, `openai/gpt-oss-20b`, via a backend adapter |
| Delivery | Docker, GitHub Actions, Render |
| Validation | pytest, Vitest, Playwright browser acceptance, B03 schema/contract checks and Grafana k6 local API benchmarks |

```mermaid
flowchart LR
    Staff["Staff / reviewer"] -->|"HTTPS + demo sign-in"| UI["React dashboard"]
    subgraph Hosted["Render - one Docker web service"]
        UI -->|"/api/v1"| API["FastAPI"]
        API --> Fixtures["Fictional fixture repository"]
        API --> Policy["Patient-scoped retrieval, review and evidence rules"]
        Policy --> Adapter["Model adapter and response validation"]
    end
    API -. "Alternative local repository" .-> PG["PostgreSQL - local option"]
    Adapter <-->|"Eligible record questions"| Model["GroqCloud"]
```

The backend controls retrieval and determines which questions can be answered.
Only eligible record-fact questions with matching evidence invoke the model.
Backend validation checks the generated claims and citations against the selected
records. Missing evidence and clinical escalation can be handled without a model
call. The model does not directly access the database, select service endpoints,
or write records. The UI checks patient associations and discards stale responses
when the selected patient changes.

### AI Librarian enhancement: governed semantic reasoning

[PR #16](https://github.com/CharlesTowns/specialty-pharmacy-workspace/pull/16)
extends the existing Librarian without changing its frontend, B03 v0.1.1
request/response contract, storage schema or deployment configuration.
The enhanced path interprets conversational questions and selects relevant
facts from a bounded catalog of the selected patient's prescription and
shipment records. The original narrow record-question path is retained.

```mermaid
flowchart TD
    Q["Staff question and selected patient"] --> G["Backend patient-scoped retrieval and governance"]
    G -->|Unavailable, ambiguous or clinical| R["Safe abstention or pharmacist review"]
    G -->|Eligible question| P["Patient-scoped prescription and shipment facts"]
    P --> T{"Question route"}
    T -->|Existing narrow route| L["Model proposes permitted claims"]
    T -->|Enhanced semantic route| F["Request-local fact IDs and required-fact flags"]
    F --> M["GroqCloud: select fact IDs and status"]
    M --> C["Backend constructs canonical claims and citations"]
    L --> V["Verify factual support, citations and required facts"]
    C --> V
    V -->|Verified| A["Existing B03 response and React panel"]
    V -->|Incomplete or clinical| R
    V -->|Invalid model output| E["Structured error; no unverified answer"]
    R --> A
    E --> A
```

The enhanced provider response contains a status and selected fact IDs,
not freely generated factual prose. The backend resolves each ID against
the current request's trusted catalog, rejects unknown or duplicate IDs,
and constructs the answer and source references. Known clinical requests,
explicit foreign record references and ambiguous records can be handled
without a provider call. A bounded, deterministic completeness check
accounts for recognized compound sub-requests and paraphrases (such as ETA).
Unresolved or unsupported compound parts trigger insufficient evidence,
rather than a partial answer marked complete. All identified required facts
and requested overview resources must be covered. This is not an unrestricted
natural-language completeness guarantee. Each eligible question uses one provider
request. The model has no database access, mutation tools, or authority to
change patient scope.

#### Example questions

These examples were exercised with the actual GroqCloud model using
fictional fixtures on the PR #16 revision. Use the same questions to
verify the deployed release before recording or grading. See the
[team demonstration walkthrough](docs/RENDER_DEMO.md#one-session-team-presentation-approximately-12-minutes).

| Patient | Question | Verified behavior |
| --- | --- | --- |
| Avery Demo | What's the status update on the shipment? | Preparing; estimated delivery November 4, 2027, not guaranteed |
| Avery Demo | What is the shipment status and how many refills are left? | Preparing; two remaining refills, supported by both records |
| Avery Demo | Give me a quick overview of this patient's prescriptions and shipment, including fill date, refills, shipment status and estimated delivery. | Active prescription, two refills, November 2 next fill, preparing shipment and November 4 delivery estimate (not guaranteed) |
| Avery Demo | What is the tracking number? | Insufficient evidence; this field is outside the approved AI fact catalog |

The enhancement also passed deterministic tests for foreign patient/record
references, recognized scope overrides, clinical escalation, missing
shipment or prescription evidence, and incomplete compound evidence.
It remains a record assistant: broad routing hints and a finite fact
catalog constrain the questions it can answer, and each question is
independent. Fact integrity does not guarantee semantic relevance for
every possible question.

## Continuous integration and deployment

Changes are developed in feature branches and reviewed through pull requests.
GitHub Actions runs validation for PRs targeting `main` and for new commits
on `main`. The complete release workflow has no path filter: it validates B03,
backend/deployment tests, migration SQL, TypeScript, frontend tests and build,
then builds and smoke-tests the actual Docker image.

Render watches the `main` branch with **After CI Checks Pass** enabled.
After a PR is merged, the checks run again on the resulting main commit.
Render automatically builds and deploys that commit when the checks pass;
a failing check prevents that code-triggered automatic deployment. The URL
remains the same. There is no separate manual publishing step for routine
merges. Even documentation-only merges can trigger a new build and deployment.
Infrastructure changes and environment-group changes are managed separately;
see the [deployment guide](docs/RENDER_DEMO.md#continuous-deployment).

## Validation evidence

| Validation | Recorded result |
| --- | --- |
| Initially deployed MVP, December 7 | 150 Python tests passed, 6 PostgreSQL-specific skips in CI; 62 frontend tests passed; B03 and TypeScript checks, production build, Docker build and isolated container smoke passed |
| Live hosted acceptance, December 7 | 14/14 unique checks passed across corrected runs; five patient workflows, five AI scenarios, login, search, mobile viewport and browser error checks |
| Hosted MVP AI examples | Correct cited fill-date and shipment-status answers; safe cross-patient abstention, missing evidence and pharmacist escalation |
| AI enhancement validation, PR #16 | 194 backend/deployment tests passed (44 additional passing cases), 6 PostgreSQL-specific skips in fixture mode; 62 unchanged frontend tests passed; all five GitHub CI checks passed, including the Docker release build and isolated container smoke |
| Compound completeness review fix, PR #16 | Local fixture-mode regression: 213 backend/deployment tests passed (19 additional cases after review), 6 PostgreSQL-specific skips; frontend and public contracts unchanged |
| Enhancement live acceptance | 4/4 actual GroqCloud scenarios and 7/7 deterministic safety checks passed; four provider calls, no detected incorrect facts or foreign citations in the final bounded run |
| Earlier local PostgreSQL Alpha | 15 fictional records verified; 6/6 integrity constraint tests passed; 140/140 expected HTTP responses |
| Earlier local backend coverage | 90% line coverage of measured backend.app modules in fixture mode; 568 statements, 56 missed |
| Earlier local PostgreSQL k6: throughput-focused workload | Six passing stages from 1 to 100 VUs: 24,752 GET requests; at 100 VUs, 411.62 requests/sec, p95 58.96 ms and p99 154.98 ms |
| Earlier local PostgreSQL k6: paced staff workload | Four passing stages from 250 to 2,000 simulated staff VUs: 62,560 GET requests; 2,000-VU 60-second hold: 358.47 requests/sec, p95 6.16 ms and p99 9.96 ms |
| Local performance validation | 87,312 requests across ten passing stages, with zero HTTP/workflow failures and zero detected foreign-patient records in those stages. The demonstrated local operating envelope informs future scale-out evaluation, including the unvalidated 10,000-user design scenario. |

[MVP release CI run](https://github.com/CharlesTowns/specialty-pharmacy-workspace/actions/runs/47897124361)
and [deployment/benchmark evidence](docs/RENDER_DEMO.md#release-and-validation-evidence).
The MVP hosted acceptance revision was
`0041d02348acbe2e9d00541ce19bda72ae08611c`.

The original tested enhancement revision (before the completeness review fix) is
`5ea3fb0fb36383338708eae3019a852440060a4e`.
See its [complete release CI run](https://github.com/CharlesTowns/specialty-pharmacy-workspace/actions/runs/47965878352).
The final local live-model acceptance measured API response times of
790 ms (shipment wording), 739 ms (compound question), 618 ms (overview)
and 487 ms (unsupported fact), averaging 658 ms across four sequential
requests. These are individual measurements, not a provider latency
guarantee or hosted performance benchmark. The enhancement was evaluated
in fixture mode; its live-model results are local API measurements, not
post-merge hosted acceptance. PostgreSQL-specific checks are documented
against the earlier Alpha revision. Follow the release verification
procedure after every merge.

The database, coverage and k6 measurements above were taken on the earlier
validated Alpha candidate `d3808ce38a9f5d95a1da19ecb47278b1744dbca7`;
they are not measurements of the hosted free service, final-main database
performance, AI concurrency, or maximum supported users.

## Run locally

The following fixture-backed development setup needs Python 3.12 and
Node.js 22.13+ within version 22, or Node.js 24+ with npm. It requires no
PostgreSQL installation. Run the backend and frontend in separate terminals
from the repository root.

Backend (macOS/Linux):

```sh
python3.12 -m venv .venv-integration
.venv-integration/bin/python -m pip install -r backend/requirements.txt
PHARMACY_DATA_BACKEND=fixtures .venv-integration/bin/python -m backend.run
```

Backend (Windows PowerShell):

```powershell
py -3.12 -m venv .venv-integration
& ".venv-integration\Scripts\python.exe" -m pip install -r backend\requirements.txt
$env:PHARMACY_DATA_BACKEND = "fixtures"
& ".venv-integration\Scripts\python.exe" -m backend.run
```

Frontend (second terminal):

```sh
cd frontend
npm ci
npm run dev
```

Open the Vite URL printed in the terminal (normally
[http://127.0.0.1:5173](http://127.0.0.1:5173)). The local backend listens on
port 8000 and the Vite proxy forwards `/api` requests. Keep the backend
running. Supported live AI questions require a privately configured
`GROQ_API_KEY` in the backend process environment before starting FastAPI.
The deterministic missing-evidence and escalation paths do not require a
model call. Never put credentials in a frontend environment variable,
source file, or command history.

### Documentation and independent verification

- [Frontend setup and acceptance checklist](frontend/README.md)
- [Backend setup, PostgreSQL migration/seed and API routes](backend/README.md)
- [B03 API contracts and fictional scenarios](B03/README.md)
- [OpenAPI contract](B03/contracts/openapi.json); local FastAPI documentation:
  [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- [Complete release workflow](.github/workflows/release-validation.yml)
- [Render reviewer guide, CI/CD and validation results](docs/RENDER_DEMO.md)
- [Initial architecture](docs/architecture.md) and [B13 model feasibility report](docs/b13-groq-feasibility.md)
  are historical design/experiment artifacts; the implementation and dated
  release results above identify the revisions and environments actually tested.

## Limitations and responsible use

Use fictional data only. The shared sign-in and process-local AI throttle
are demonstration controls, not production authentication, role-based access,
or a provider spending cap. Source-backed output does not establish clinical
accuracy. Missing evidence must not be interpreted as approval. Free hosting
can pause after inactivity and live AI depends on provider availability and
quotas. No production availability, regulatory compliance, comprehensive
accessibility audit, or high-concurrency cloud capacity is claimed.
