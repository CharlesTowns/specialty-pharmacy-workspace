# Specialty Pharmacy Workspace Backend

Read-only FastAPI backend for CMSC 495 Group 3. It uses the B03 v0.1.1
contracts and fictional records. The integrated deployment uses the same API
with fixture storage. See the [hosted reviewer guide](../docs/RENDER_DEMO.md)
for the live demonstration and release evidence.

## Requirements

- Python 3.12
- PostgreSQL 18 (only for the optional local database-backed mode)
- Git

All commands below run from the repository root.

## Install dependencies (Windows PowerShell)

```powershell
py -3.12 -m venv ..\.venv-specialty-backend
& "..\.venv-specialty-backend\Scripts\python.exe" -m pip install -r backend\requirements.txt
```

## Start the fixture-backed API

No PostgreSQL database is needed in this mode.

```powershell
$env:PHARMACY_DATA_BACKEND = "fixtures"
& "..\.venv-specialty-backend\Scripts\python.exe" -m backend.run
```

API: http://127.0.0.1:8000/api/v1

Swagger: http://127.0.0.1:8000/docs

See [frontend setup](../frontend/README.md#backend-fixture-integration) for
starting the React dashboard in a separate terminal.

## Optional PostgreSQL-backed mode

### Create a local PostgreSQL database

Connect to PostgreSQL as an administrator and execute:

```sql
CREATE ROLE pharmacy_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
```

Set the application password interactively in psql:

```
\password pharmacy_app
```

Create the fictional development database:

```sql
CREATE DATABASE specialty_pharmacy_dev OWNER pharmacy_app;
```

Do not commit passwords or credentials. Defaults are local host
`127.0.0.1`, port `5432`, database `specialty_pharmacy_dev`, and user
`pharmacy_app`. Override with `PHARMACY_DB_HOST`, `PHARMACY_DB_PORT`,
`PHARMACY_DB_NAME`, and `PHARMACY_DB_USER` if needed.

### Apply database migrations

```powershell
& "..\.venv-specialty-backend\Scripts\python.exe" -m alembic upgrade head
```

Enter the database password privately when prompted. The initial migration
is `a8ac5bc9d72a`; the subsequent consistency migration is `d68219d1d251`.

### Validate and seed fictional records

```powershell
& "..\.venv-specialty-backend\Scripts\python.exe" -m backend.seed
& "..\.venv-specialty-backend\Scripts\python.exe" -m backend.seed --apply
& "..\.venv-specialty-backend\Scripts\python.exe" -m backend.verify_postgres
```

Expected records: 5 patients, 4 prescriptions, 2 shipments, and 4 follow-up
tasks. Seed only a dedicated local fictional development database. Follow-up
task fixtures/tables do not imply that the task API or UI is implemented.

### Start the PostgreSQL-backed API

```powershell
$env:PHARMACY_DATA_BACKEND = "postgres"
& "..\.venv-specialty-backend\Scripts\python.exe" -m backend.run
```

Enter the database password when prompted. The launcher defaults to postgres
if the storage setting is omitted; select fixture mode explicitly for local
fixture integration.

## AI Librarian

The backend serves `POST /api/v1/librarian/query` in both storage modes.
Configure a private `GROQ_API_KEY` in the backend process environment before
launching the API for supported record-fact questions. The model adapter
uses GroqCloud `openai/gpt-oss-20b`; the launcher does not read dotenv files.
Do not place a provider key in a frontend variable or in source control.
Missing-evidence, cross-patient rejection, and clinical escalation can be
handled without a model call. The API is read-only and uses fictional
patient-scoped evidence. It is not clinical decision software.

### Governed question processing

The original narrow-question route remains available. For broader natural
wording, compound requests and record summaries, the semantic route builds
a bounded catalog of approved facts from the selected patient's records.
The model returns a structured status and request-local fact IDs; it does
not write the answer or supply the public citations on that route.
The backend resolves IDs to canonical claim text and trusted sources,
checks identified required facts and requested overview resources, and returns
the existing B03 v0.1.1 response. The deterministic compound-request gate
recognizes supported paraphrases such as ETA and returns insufficient evidence
for unsupported or unresolved compound parts. It is a bounded safeguard,
not a general-purpose natural-language parser. Unknown or duplicate IDs and malformed output are
rejected. Known clinical requests, explicit foreign patient/record
references and ambiguous record selections can be rejected or escalated
without contacting the provider. A model-directed clinical review is also
mapped to the existing pharmacist-review response.

The enhancement uses the same Groq model and credentials as the original
integration, with one call per eligible question. No database access,
mutation tools, additional provider configuration or conversational memory
is granted to the model. Routing hints and the approved fact catalog
constrain the questions it can answer. Semantic relevance is evaluated
separately from factual support; the controls are not a comprehensive
security or clinical-safety guarantee.

## Run tests

```powershell
$env:PHARMACY_DATA_BACKEND = "fixtures"
& "..\.venv-specialty-backend\Scripts\python.exe" -m pytest -q backend\tests deploy\tests
```

Fixture-mode tests skip PostgreSQL-specific constraint checks. The
[complete release workflow](../.github/workflows/release-validation.yml)
also validates B03, TypeScript, frontend, migration SQL, and the Docker
container. See [recorded validation evidence](../docs/RENDER_DEMO.md#release-and-validation-evidence)
for the measured scope and revision distinctions. The tested enhancement
revision passed 194 backend/deployment tests in fixture mode, with six
PostgreSQL-specific skips. The subsequent compound completeness review fix
passed 213 local backend/deployment tests, including 19 new regression cases,
with the same six skips. The original revision's live-model acceptance and
release CI are recorded separately in the deployment guide.

## Supported endpoints

| Method | Path |
| --- | --- |
| GET | /api/v1/patients |
| GET | /api/v1/patients/{patient_id} |
| GET | /api/v1/prescriptions?patient_id=pat_001 |
| GET | /api/v1/prescriptions/{prescription_id} |
| GET | /api/v1/shipments?patient_id=pat_001 |
| GET | /api/v1/shipments/{shipment_id} |
| POST | /api/v1/librarian/query |

Example fictional Librarian request body:

```json
{
  "patient_id": "pat_001",
  "question": "What is the shipment status and how many refills are left?"
}
```

See the [B03 OpenAPI contract](../B03/contracts/openapi.json) and local
Swagger UI for the request/response contract. The B03 proposal also
describes follow-up endpoints that are not implemented here.

## Known limitations

- Only fictional data is permitted; the hosted demo uses fixture storage.
- Follow-up task API/queue/mutations and a curated authoritative medication
  reference corpus are not implemented.
- The local developer API is distinct from the protected hosted wrapper.
  The hosted shared sign-in is not production authentication or role-based
  authorization.
- No real pharmacy or carrier systems, record mutation, or autonomous
  clinical decisions are supported. The AI must defer clinical judgment to
  a pharmacist.
