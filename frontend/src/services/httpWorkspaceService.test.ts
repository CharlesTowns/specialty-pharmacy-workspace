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
    fetchImpl.mockImplementation(async url => new Response(JSON.stringify({ id: String(url).split("/").at(-1) })));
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
  it.each(["prescriptions", "shipments"] as const)("rejects wrong or missing patient ownership anywhere in a %s page", async resource => {
    for (const foreign of [{ id: "foreign_001", patient_id: "pat_003" }, { id: "foreign_001" }]) {
      const { service } = setup({ items: [{ id: "valid_001", patient_id: "pat_001" }, foreign], next_cursor: null });
      const load = resource === "prescriptions" ? service.listPrescriptions : service.listShipments;
      await expect(load({ patient_id: "pat_001", cursor: "opaque-later-page" })).rejects.toMatchObject({
        name: "WorkspaceTransportError", message: "Backend returned records for a different patient.",
      });
    }
  });
  it.each(["prescriptions", "shipments"] as const)("accepts matching patient ownership in %s pages", async resource => {
    const page = { items: [{ id: "record_001", patient_id: "pat_001" }], next_cursor: "opaque" };
    const { service } = setup(page);
    const load = resource === "prescriptions" ? service.listPrescriptions : service.listShipments;
    await expect(load({ patient_id: "pat_001" })).resolves.toEqual(page);
  });
  it.each(["getPatient", "getPrescription", "getShipment"] as const)("rejects a different record ID returned by %s", async method => {
    const { service } = setup({ id: "other_001" });
    await expect(service[method]("requested_001")).rejects.toMatchObject({
      name: "WorkspaceTransportError", message: "Backend returned a different record than requested.",
    });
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
