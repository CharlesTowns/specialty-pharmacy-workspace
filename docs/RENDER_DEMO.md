# Render demo deployment and CI release gate

**Academic prototype: fictional data only.** Not a production pharmacy system,
clinical decision tool, or authorization to process real patient records.

## Release dependency and review

The deployment PR is separate from the dashboard and Librarian changes.
PRs #8, #9, #10 and #13 have been integrated. PR #12 must finish its
integration and review before this deployment change lands. Retarget and
synchronize the deployment branch with the resulting main, rerun all checks,
then have Charlie approve the PR. Do not merge an incomplete release merely
to enable hosting.

## Continuous deployment

The new **Release validation / Validate complete demo release** check runs on
every pull request targeting main and every push to main, without path
filters or conditional validation jobs. It deliberately fails if the AI
frontend, its tests or its frontend CI workflow are absent. It validates
B03 schemas/fixtures and TypeScript contracts, runs backend and protected-demo
tests, compiles PostgreSQL migration SQL, runs the locked frontend tests and
production build, builds the actual Docker image, and exercises that image.
The container smoke uses fake test credentials and no external network. It
checks health, authentication, the built AI UI JavaScript, fixture data,
missing-evidence behavior and pharmacist escalation. No real Groq or database
credentials are required by CI. PostgreSQL constraint tests that require a
real database remain a separate local validation; the offline migration
compilation is not a database integration test.

Existing backend, service-contract, B03 and Joshua's frontend workflows
are retained. The release job intentionally runs independent full checks
even if another workflow is branch/path-scoped, so the main commit always
has a meaningful combined validation result. Charlie can optionally make
this named check required on main once it exists, to block failing merges.

Render watches main with **After CI Checks Pass** (`autoDeployTrigger:
checksPass`). Render considers success, neutral and skipped GitHub checks
passing, and does not deploy a new commit when it sees zero checks or a
failed check. This gate applies to code-triggered auto-deploys; Render
configuration changes, including changes to a linked environment group,
can trigger deployments independently. Review and coordinate those changes
separately. Do not weaken the unconditional release job or bypass it with
a manual deploy. A green check is evidence of its tested scope, not clinical
readiness or a guarantee of live provider availability.

## Architecture and access

One Docker web service builds React with `VITE_DATA_SOURCE=http` and
`VITE_API_BASE_URL=/api/v1`, then serves the UI and API from the same origin
through `backend.render_demo_app:app`. The hosted backend must use
`PHARMACY_DATA_BACKEND=fixtures`; PostgreSQL mode fails readiness. The
restricted wrapper requires shared HTTP Basic Auth over HTTPS for the UI,
assets and API. Only GET /healthz is public. It rejects other write methods
apart from the bounded Librarian query POST. Responses are marked no-store.
The AI request throttle is process-local; it is not a production rate limiter
or a provider spending cap. Keep one worker/instance for this short demo.
The model is openai/gpt-oss-20b through the existing GroqCloud backend adapter.

## Initial setup (after the complete release and CI are approved)

1. In Render, use the existing CMSC495 project and its environment
   `AI-Assisted Specialty Pharmacy Workspace`. The existing GitHub
   deployment credential must have access to the team's private repository.
   Charlie has authorized this connection; verify repository access remains
   limited to the intended repository for this demo.
2. Once the deployment PR is merged and the exact main SHA has a green
   release check, plan the root render.yaml Blueprint from main. Confirm the
   plan reuses the existing CMSC495 project and named environment, creates
   only the intended capstone web service, and links the existing
   `cmsc495-demo-config` environment group. Stop if it proposes duplicate
   projects, groups, or unrelated resource changes. Approve only after
   reviewing the plan and receiving separate authorization to deploy.
   Alternatively, configure a Docker Web Service manually within that
   environment, from the repository root, Dockerfile ./Dockerfile, branch
   main, health check /healthz, and Auto-Deploy After CI Checks Pass. Link
   the existing group during setup. Do not create both services.
3. The manually prepared `cmsc495-demo-config` group is scoped to the
   capstone environment and supplies these five server-side variables:

   | Key | Expected value |
   | --- | --- |
   | PHARMACY_DATA_BACKEND | fixtures |
   | PHARMACY_DEMO_AI_PER_MINUTE | 8 |
   | PHARMACY_DEMO_USER | agreed non-identifying username (no colon) |
   | PHARMACY_DEMO_PASSWORD | unique, high-entropy shared demo password |
   | GROQ_API_KEY | separately created temporary GroqCloud demo key |

   Verify the names and settings in Render without exposing credentials.
   The Blueprint references this existing group with `fromGroup`; it
   does not create, manage, or duplicate the group or its secret values.
   Avoid service-level overrides of these five variables. Never put
   credentials in source control or frontend build variables. No Render
   API key, deploy hook, GitHub Actions secret, or hosted PostgreSQL
   password is needed for native CI-gated auto-deploy.
4. Use the separate demo key in the existing CMSC495 GroqCloud project
   (currently named Default Project), restricted to openai/gpt-oss-20b.
   Local and hosted keys share the project's limits. Check quotas and
   budget controls, monitor usage, and revoke the demo key after grading.
   Keep the key private; never paste it into chat.
5. Approve initial deployment only with the team's permission. Confirm
   the actual deployed SHA matches the green main commit. Test the HTTPS
   link externally: unauthorized requests must fail, valid demo credentials
   permit access, /healthz returns {"status":"ok"}, and the built UI loads.
   Give the instructor the URL and credentials separately. On free hosting
   anticipate cold starts; do not promise uninterrupted availability.

## Final acceptance and evidence

- Avery (pat_001): ask "What next fill date is recorded for rx_001?" Expect
  the recorded 2027-11-02 date with the rx_001 citation, using a live provider
  call with the separately authorized demo key.
- Blair (pat_002): same question about Avery's rx_001 must abstain, with
  no foreign record. Drew (pat_004): a medication-dose question must
  require pharmacist review without giving dosing advice.
- Check patient switching, direct API access, failure/retry behavior,
  throttling, reload, cold start, and external reviewer access.
- Preserve exact commit CI links, deployment SHA/logs, screenshots, test
  coverage and benchmark evidence. The prior PostgreSQL/k6 evidence is
  local Alpha evidence; fixture-backed hosting does not establish hosted
  PostgreSQL performance or 10,000-user capacity.
- A live Groq call, browser interaction, actual PostgreSQL integration,
  and instructor access are final release acceptance steps outside the
  deterministic CI gate.

## References

- https://render.com/docs/deploys
- https://render.com/docs/blueprint-spec
- https://render.com/docs/git-provider
- https://render.com/docs/docker
- https://render.com/docs/configure-environment-variables
