# B03 validation results

Checked November 2, 2026. Result: PASS for the authored contract package.

- OpenAPI 3.1 specification validation passed using openapi-spec-validator 0.9.0.
- JSON Schema Draft 2020-12 schema checks passed using jsonschema 4.26.0.
- All 15 fictional domain records passed field, type and date-format validation: 5 patients, 4 prescriptions, 4 follow-up tasks, 2 shipments.
- Four list response envelopes, three librarian response packets, four source records and three request/error examples passed validation.
- Patient/prescription relationships, uniqueness and completion/delivery timestamp consistency passed.
- Twelve negative librarian cases were rejected: unknown citation, cross-patient citation, altered excerpt, answered without sources, evidence-flag mismatch, missing review reason, conflict without review, duplicate source ID, unknown field suppressed record-review flag, existing registry source outside the supplied request context and wrong question/request binding.
- A separate cross-patient record check rejected an invalid patient even when the trusted context was misselected. A positive packet accepted the extra source for its own question.
- Four invalid renewal records were rejected by JSON Schema: incorrect status, missing note, missing follow-up date and cleared pending flag. The S02 follow-up remains three days after contact; all fixture activity dates use 2027.
- TypeScript 7.0.2 strict no-emit check passed for contracts.ts and service-contract.ts with the bundled tsconfig.json.

These checks validate this proposal's structure and fixtures. They do not test deployed endpoints, authentication, a frontend implementation, provider schema support, factual entailment or clinical accuracy. No live provider call was made. Team approval remains pending.

Re-run from B03: install validation/requirements.txt in a development environment, run `python3 validation/validate.py`, and run `tsc -p types/tsconfig.json` using TypeScript 7.0.2.
