import { describe, expect, it, vi } from "vitest";
import { createHttpWorkspaceService } from "./httpWorkspaceService";

function setup(body: unknown, status = 200) {
  const fetchImpl = vi.fn<typeof fetch>().mockImplementation(async () => new Response(JSON.stringify(body), { status }));
  return { fetchImpl, service: createHttpWorkspaceService({ fetchImpl }) };
}
describe("HTTP workspace adapter", () => {
  it("encodes search and opaque cursors without sending undefined values", async () => {
    const { service, fetchImpl } = setup({ items: [], next_cursor: "opaque" });
    await expect(service.listPatients({ q: "A & B", cursor: "a+/=", limit: 1 })).resolves.toEqual({ items: [], next_cursor: "opaque" });
    expect(fetchImpl.mock.calls[0][0]).toBe("/api/v1/patients?q=A+%26+B&cursor=a%2B%2F%3D&limit=1");
    await service.listPatients({ cursor: undefined });
    expect(fetchImpl.mock.calls[1][0]).toBe("/api/v1/patients");
  });
  it("uses each B03 read route and patient filter", async () => {
    const { service, fetchImpl } = setup({ items: [], next_cursor: null });
    await service.listPrescriptions({ patient_id: "pat_001" });
    await service.listShipments({ patient_id: "pat_002" });
    fetchImpl.mockImplementation(async () => new Response(JSON.stringify({ id: "record_001" })));
    await service.getPatient("pat_001");
    await service.getPrescription("rx_001");
    await service.getShipment("shp_001");
    expect(fetchImpl.mock.calls.map(call => call[0])).toEqual([
      "/api/v1/prescriptions?patient_id=pat_001", "/api/v1/shipments?patient_id=pat_002",
      "/api/v1/patients/pat_001", "/api/v1/prescriptions/rx_001", "/api/v1/shipments/shp_001",
    ]);
  });
  it.each([404, 422, 503])("preserves structured server failures (%s)", async status => {
    const body = { error: { code: "NOT_FOUND", message: "Example", request_id: "req_001", retryable: false } };
    const { service } = setup(body, status);
    await expect(service.getPatient("pat_999")).rejects.toEqual({ httpStatus: status, body });
  });
  it("handles non-JSON server errors without fabricating a server envelope", async () => {
    const service = createHttpWorkspaceService({ fetchImpl: vi.fn().mockResolvedValue(new Response("bad gateway", { status: 502 })) });
    await expect(service.listPatients()).rejects.toMatchObject({ name: "WorkspaceTransportError", httpStatus: 502 });
  });
  it("rejects malformed success envelopes", async () => {
    const { service } = setup({ items: [] });
    await expect(service.listPatients()).rejects.toMatchObject({ name: "WorkspaceTransportError" });
  });
  it("reports connection failures without substituting fixtures", async () => {
    const service = createHttpWorkspaceService({ fetchImpl: vi.fn().mockRejectedValue(new TypeError("offline")) });
    await expect(service.listPatients()).rejects.toMatchObject({ httpStatus: 0, message: "Backend could not be reached." });
  });
  it("aborts timed-out requests", async () => {
    const fetchImpl: typeof fetch = (_url, options) => new Promise((_resolve, reject) => {
      options?.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")));
    });
    const service = createHttpWorkspaceService({ fetchImpl, timeoutMs: 5 });
    await expect(service.listPatients()).rejects.toMatchObject({ message: "Backend request timed out." });
  });
});
