import { describe, expect, it, vi } from "vitest";
import responses from "../../../B03/fixtures/librarian-responses.json";
import { createLibrarianService } from "./librarianService";

const request = { patient_id: "pat_001", question: "  What next fill date is recorded?  " };
const answer = responses[0];
function setup(body: unknown = answer, status = 200) {
  const fetchImpl = vi.fn<typeof fetch>().mockImplementation(async () => new Response(JSON.stringify(body), { status }));
  return { fetchImpl, service: createLibrarianService({ fetchImpl, baseUrl: "/custom/" }) };
}
describe("librarian HTTP integration", () => {
  it("posts only the selected patient and trimmed question to the configured API", async () => {
    const { fetchImpl, service } = setup();
    await expect(service.query(request)).resolves.toEqual(answer);
    expect(fetchImpl).toHaveBeenCalledWith("/custom/librarian/query", expect.objectContaining({
      method: "POST", headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify({ ...request, question: request.question.trim() }),
    }));
  });
  it.each(["", " ", "x".repeat(2001)])("rejects invalid input before sending", async question => {
    const { service, fetchImpl } = setup();
    await expect(service.query({ ...request, question })).rejects.toThrow(/Enter a question/);
    expect(fetchImpl).not.toHaveBeenCalled();
  });
  it.each([
    { ...answer, patient_id: "pat_002" },
    { ...answer, sources: null },
    { ...answer, claims: [] },
    { ...answer, generated_at: "invalid" },
    { ...answer, claims: [{ text: "Unsupported", source_ids: ["src_999"] }] },
    { ...answer, sources: [...answer.sources, ...answer.sources] },
  ])("rejects malformed, cross-patient, or invalidly cited answers", async body => {
    await expect(setup(body).service.query(request)).rejects.toThrow();
  });
  it.each(responses)("accepts B03 response status $status", async body => {
    await expect(setup(body).service.query({ ...request, patient_id: body.patient_id })).resolves.toEqual(body);
  });
  it.each(["PROVIDER_UNAVAILABLE", "SERVICE_UNAVAILABLE", "INVALID_AI_OUTPUT"])("handles %s without displaying raw server text", async code => {
    const { service } = setup({ error: { code, message: "private diagnostic", request_id: "req_023", retryable: false } }, 503);
    await expect(service.query(request)).rejects.toMatchObject({ requestId: "req_023", retryable: false });
    await expect(service.query(request)).rejects.not.toThrow("private diagnostic");
  });
  it("handles HTML and offline failures", async () => {
    const fetchImpl = vi.fn<typeof fetch>().mockResolvedValueOnce(new Response("bad gateway", { status: 502 }))
      .mockRejectedValueOnce(new TypeError("offline"));
    const service = createLibrarianService({ fetchImpl });
    await expect(service.query(request)).rejects.toThrow(/unreadable/);
    await expect(service.query(request)).rejects.toThrow(/could not be reached/);
  });
  it("times out and propagates patient-switch cancellation", async () => {
    const fetchImpl: typeof fetch = (_url, options) => new Promise((_resolve, reject) => {
      options?.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")));
    });
    await expect(createLibrarianService({ fetchImpl, timeoutMs: 5 }).query(request)).rejects.toThrow(/timed out/);
    const controller = new AbortController();
    const pending = createLibrarianService({ fetchImpl }).query(request, controller.signal);
    controller.abort();
    await expect(pending).rejects.toMatchObject({ name: "AbortError" });
  });
});
