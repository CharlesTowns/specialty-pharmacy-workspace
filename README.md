# AI-Assisted Specialty Pharmacy Workspace

CMSC 495 Computer Science Capstone — Group 3

## Project Overview

Specialty pharmacy staff often switch between prescription systems,
therapy management software, medication references, and shipment
tracking tools during a patient interaction.

This project demonstrates a unified workspace that brings relevant
information into one dashboard. An AI “master librarian” answers staff
questions using backend-retrieved records and curated medication
references, with supporting sources displayed.

## Project Status

- Project proposal approved.
- Requirements and backlog refinement underway.
- Shared repository established.
- B03 scenarios, fixtures, and proposed interface contracts are included.
- A local React/TypeScript patient, prescription, and shipment dashboard is available in
  `frontend/`, using the backend API in fixture mode, with an optional standalone fixture adapter.
- Backend fixture-mode dashboard and staff-facing AI Librarian integration are available locally. Database-backed UI verification and a live hosted-model end-to-end test remain pending.

Documentation and interfaces remain subject to team review.

## Team

| Member | Assigned Role | Primary Responsibilities |
|---|---|---|
| Charlie Towns | Lead Architect | Workflow requirements, system diagrams, architecture coordination, and project documentation |
| Joshua Wilson | Interface Designer | Dashboard design, frontend development, API specifications, and component interfaces |
| Juan Cruz | Integration Lead | Backend services, database integration, and AI integration strategy |

All members participate in review, testing, and integration.

## Proposed Technology Stack

| Component | Technology |
|---|---|
| Frontend | React and TypeScript |
| Backend | Python and FastAPI |
| Database | PostgreSQL |
| Communication | REST APIs using JSON, documented with OpenAPI |
| External systems | Simulated prescription, follow-up, and shipment services |
| AI | Hosted language model accessed through the backend |
| Collaboration | GitHub branches, pull requests, and teammate review |

The model provider and exact model remain subject to feasibility testing.

## Initial Scope

The prototype will support:

- Selecting a fictional patient.
- Viewing linked prescriptions, follow-up tasks, and shipment information.
- Asking questions about retrieved information and curated references.
- Displaying supporting sources alongside AI answers.
- Identifying missing information and insufficient evidence.
- Prompting pharmacist review for questions requiring clinical judgment.

Patient records are read-only in the initial scope. Manual follow-up
status updates remain pending team agreement.

Live pharmacy integrations, insurance claim adjudication, vendor
ordering, pill identification, model training, and autonomous AI actions
are outside the initial scope.

## Architecture Direction

1. A staff member selects a patient in the React interface.
2. FastAPI retrieves information from the database and simulated services.
3. The dashboard displays available information and identifies missing data.
4. For an AI question, backend code supplies relevant records and references
   to the hosted model.
5. The backend validates the response structure and source identifiers.
6. The interface displays the answer, supporting sources, and any limitations.

Backend code controls retrieval. The AI does not independently select
service endpoints or modify patient records.

## Development Milestones

| Week | Target |
|------|--------|
| 1 | Approved proposal, initial scope, and team roles |
| 2 | Refined backlog, workflow requirements, draft contracts, repository setup, and early AI feasibility investigation |
| 3 | System Design Specification, diagrams, database design, wireframes, and initial API contracts |
| 4 | Patient-selection dashboard connected to at least one simulated service, plus basic automated checks |
| 5 | Functional alpha with core service integrations and a source-backed AI workflow |
| 6 | Expanded accuracy evaluation, security review, and reliability improvements |
| 7 | Technical documentation, user instructions, and evaluation evidence |
| 8 | Final integration, demonstration, and project portfolio |

These are planning targets and will be reviewed against actual progress.

## Data and AI Boundaries

- Use fictional patient identities and synthetic linked records exclusively.
- Real medication names may appear in fictional demonstration scenarios.
- Use curated references with identifiable source metadata.
- Keep API keys and credentials server-side and out of version control.
- Treat AI output as informational assistance.
- Evaluate factual support as well as citation validity; a valid source
  identifier alone does not establish that an answer is correct.
- Use mock AI responses during interface development when needed.
- Demonstrate a functioning hosted-model integration for the alpha.

## Collaboration

- Use short, descriptive feature branches.
- Submit changes through pull requests.
- Request teammate review before merging feature work into `main`.
- Document interface changes and coordinate them with affected teammates.
- Include relevant validation results with implementation changes.
- Keep generated files, local environments, and credentials out of Git.

## Next Steps

1. Review and agree on the included B03 contracts.
2. Resolve open scope and API-contract questions.
3. Review medication examples and fictional workflow scenarios.
4. Select the first simulated service to connect end to end.
5. Document AI feasibility findings and refine implementation tasks.

## Running the Application

The local frontend uses fictional patient, prescription, and shipment fixtures. With
Node.js 22.13+ within version 22, or Node.js 24+ and npm:

```sh
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite. Run `npm test` for frontend behavior checks
and `npm run build` for strict type checking and a production build. See
[frontend/README.md](frontend/README.md) for scope, architecture, and acceptance
cases. Start the backend in fixture mode as documented below, or explicitly select the standalone fixture adapter. Hosted-model questions require the backend provider configuration described in the frontend README; no live pharmacy connection is included.

### Dashboard HTTP integration (local work)

The frontend now defaults to the backend read API via a Vite development proxy. Start FastAPI explicitly in fixture mode; see [frontend setup](frontend/README.md#backend-fixture-integration). No database migration is needed. The standalone browser fixture adapter remains an explicit option.
