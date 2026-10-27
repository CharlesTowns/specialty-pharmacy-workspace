# Contributing

## Team Workflow

1. Create a short, descriptive branch from the latest `main`.
2. Make a focused change.
3. Run checks relevant to the change.
4. Open a pull request describing the result and validation.
5. Request review from at least one teammate.
6. Resolve review comments before merging.

These are team conventions. Repository settings may not enforce them yet.

## Branch Names

Examples:

- docs/architecture
- feature/patient-selection
- feature/prescription-service
- fix/patient-response-handling

Avoid combining unrelated changes in one pull request.

## Pull Requests

Include:

- What changed and why.
- Related backlog item, when applicable.
- How the change was checked.
- Any interface changes or unresolved limitations.

Documentation changes need a clarity and rendering review.
Implementation changes need appropriate validation.

## Interface Changes

Review Joshua’s B03 proposals before introducing competing schemas.

Coordinate changes to endpoint paths, field names, identifiers,
error formats, and AI response fields with Joshua and Juan.

Update affected examples, types, and documentation together.

## Data and Credentials

- Commit fictional patient records only.
- Do not commit employer records, screenshots, or internal exports.
- Keep passwords, API keys, and local credentials out of Git.
- Use placeholder values in configuration examples.
- Document required environment variable names without exposing values.

## Definition of Done

A change is ready to merge when:

- It satisfies its agreed acceptance criteria.
- Relevant checks pass.
- A teammate has reviewed it.
- Affected documentation and interfaces are updated.
- Known limitations are recorded.
- It introduces no credentials or real patient information.

For AI changes, also check source support, missing-information behavior,
and applicable clinical-question boundaries.

## Initial B03 Upload

Joshua should upload the existing B03 package on a branch and open a
pull request for Charlie and Juan to review.

Preserve the package’s internal structure so its examples, types,
and validation files remain usable. Agree on its repository location
before reorganizing it.

## Setup and Automated Checks

Application setup commands and automated checks will be documented
when the implementation is available. Do not assume checks exist
until their configuration is committed.
