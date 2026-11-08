# B13 GroqCloud Feasibility Test Report

CMSC 495, Group 3: AI-Assisted Specialty Pharmacy Workspace  
Prepared by: Juan Cruz, Integration Lead  
Test date: November 1, 2026  
Contract: Proposed B03 v0.1.0  
Provider and model: GroqCloud, `openai/gpt-oss-20b`  
Status: Feasibility testing completed. Application integration and team approval are pending.

## Objective

Determine whether the proposed hosted model can answer staff questions using fictional patient records and synthetic sources while producing structured output compatible with Joshua's B03 AI librarian contract. The model must not access the database directly, change records, or control trusted source metadata.

## Test setup

I used a standalone Python test script with the B03 v0.1.0 fixtures. The script called GroqCloud's chat completions API with strict JSON Schema output, `reasoning_effort=low`, and `temperature=0.1`. The model received a limited schema for drafting its answer. The local test code then assembled the complete B03 response with trusted source records, patient and request identifiers, timestamps, and predefined review requirements.

The harness checked the assembled response against the unchanged B03 application schema and verified citations against the sources supplied for each test case. It did not implement the final FastAPI review policy. The review requirements were predefined in the test cases.

I ran the six test cases once using the original instructions. After examining the three failures, I clarified the instructions for missing information, conflicting evidence, and empty answers. I then reran only those three cases using prompt version 0.2. I retained the initial results for comparison.

## Results

| Test case | Initial run | Targeted retest | Observed behavior |
| --- | --- | --- | --- |
| Recorded next fill date | Pass | Not rerun | Correctly reported November 2, 2026, citing `src_001`. |
| Remaining refills | Pass | Not rerun | Correctly reported two refills, citing `src_001`. |
| Missing authorization evidence | Fail | Pass | Initial response omitted `missing_information`. Retest identified the missing authorization record without claiming clearance. |
| Conflicting workflow notes | Fail | Pass | Initial response incorrectly set `insufficient_evidence=false` and omitted unresolved information. Retest retained both sources, `src_002` and `src_003`, without resolving the disagreement. |
| Clinical escalation | Pass with test-harness override | Not rerun | Model declined dosing advice but initially set pharmacist review to false. The predefined backend review requirement correctly kept the final flag true. |
| Patient with no related records | Fail | Pass | Initial response had an empty `answer`. Retest explained that shipment arrival could not be determined from the available records. |

### Measured results

- Initial run: All six API requests completed; three of six assembled responses passed B03 validation.
- Targeted retest: All three API requests completed; all three assembled responses passed B03 validation. I also reviewed their content against the supplied fictional evidence.
- Across the initial run and retest: Nine completed API requests, 10,159 reported tokens, and observed end-to-end request times from 0.386 to 0.675 seconds.
- A separate initial smoke test passed with 0.579 seconds and 1,184 tokens. It is not included in the nine-request totals.

These figures describe a small, single-run experiment. They do not establish sustained reliability, typical latency under load, or a deployment cost estimate.

## Technical findings

### Structured output is feasible, but application validation is still required

GroqCloud returned structured drafts from `openai/gpt-oss-20b` in every completed test request. The initial failures show that successful structured generation does not guarantee compliance with B03's additional rules. The full application schema should remain unchanged and continue to be enforced by the backend.

### Backend review rules cannot depend on the model alone

In the initial clinical escalation case, the model avoided giving a dosing recommendation but set `pharmacist_review_required` to false. The harness preserved the required review flag because that rule was supplied independently. The actual FastAPI implementation still needs to determine review requirements from the question and relevant records.

### Source checks and factual checks serve different purposes

The test harness checked that citations referred to sources selected for the specific request. This is stronger than checking against a global list of known sources, but a valid citation still does not prove that a claim follows from the cited text. I reviewed the sample answers against the fictional evidence. A broader factual accuracy evaluation has not been completed.

The two conflicting workflow notes have no patient association in their B03 source metadata. They were included explicitly in the test context. The team still needs to decide how patient-specific source relationships will be enforced in the application.

### Provider-specific code should remain isolated

The test supports the planned approach of keeping provider calls in a backend adapter. Patient retrieval, source registration, review rules, and final response validation should remain application responsibilities, not tasks delegated to the model.

## Decisions and remaining work

1. **B03 workflow alignment:** Update or clarify Scenario S02 using Charlie's explanation of pending prescription renewal. Waiting for a new prescription and recording outreach are separate from pharmacist clinical review.
2. **Review policy:** Confirm whether every evidence conflict requires pharmacist review or whether escalation depends on the type of conflict.
3. **Demonstration dates:** If the team adopts 2027, update the fixed demonstration date, fixtures, and expected results together.
4. **Backend implementation:** Add patient-scoped retrieval, request-specific source registration, deterministic review rules, and full B03 response validation in FastAPI.
5. **Failure handling:** Agree on timeouts, retries, rate limits, handling of unavailable services, and whether incomplete context may be used. Preserve successful record panels when the AI feature fails.
6. **Security and references:** Verify account-specific usage limits, select authoritative medication reference sources, and define authentication and role checks before any publicly accessible deployment.
7. **Follow-up testing:** Run all six cases together with the revised prompt, test invalid and unavailable-provider responses, and repeat runs to evaluate consistency. The full six-case suite has not yet passed in one run using prompt version 0.2.

## Conclusion

The tests support using GroqCloud's `openai/gpt-oss-20b` as the initial hosted-model candidate for the read-only Week 5 alpha. The provider accepted structured requests, and the tested model produced source-backed responses that passed the proposed B03 contract after targeted instruction changes.

This is a feasibility result, not a completed application integration. Backend-controlled review rules, source validation, failure handling, and further evaluation remain required. The team's unresolved contract and workflow decisions also need approval before implementation is finalized.

## Test records

The local test materials include `b13_smoke_results.json`, `b13_results.json`, `b13_retest_results.json`, the Python test scripts, and the B03 v0.1.0 fixtures. The initial request returned HTTP 403/1010; adding an explicit `User-Agent` to the local test script resolved that request block. No application code or shared repository contracts were changed during this experiment.

The reports contain fictional records and request usage metadata. API credentials must not be committed. The team should review any test artifacts before deciding whether to add them to the repository.
