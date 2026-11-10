import type { PatientWorkspaceService } from "./fixtureWorkspaceService";

/** Transport failures have no invented server error code or request ID. */
export class WorkspaceTransportError extends Error {
  constructor(message: string, public readonly httpStatus = 0) {
    super(message);
    this.name = "WorkspaceTransportError";
  }
}

export function createHttpWorkspaceService({
  baseUrl = "/api/v1",
  fetchImpl = globalThis.fetch.bind(globalThis),
  timeoutMs = 10000,
}: {
  baseUrl?: string;
  fetchImpl?: typeof fetch;
  timeoutMs?: number;
} = {}): PatientWorkspaceService {
  async function get<T>(path: string, query: Record<string, string | number | undefined> = {}): Promise<T> {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined) params.set(key, String(value));
    }
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetchImpl(`${baseUrl.replace(/\/$/, "")}/${path}${params.size ? `?${params}` : ""}`, {
        method: "GET", headers: { Accept: "application/json" }, signal: controller.signal,
      });
      let body;
      try { body = await response.json(); }
      catch { throw new WorkspaceTransportError("Backend returned a non-JSON response.", response.status); }
      if (!response.ok) {
        const error = body?.error;
        if (error && typeof error.code === "string" && typeof error.message === "string" &&
            typeof error.request_id === "string" && typeof error.retryable === "boolean") {
          throw { httpStatus: response.status, body };
        }
        throw new WorkspaceTransportError("Backend returned an unexpected error response.", response.status);
      }
      // B03 owns field schemas. Check the transport envelope before handing it to the UI.
      const valid = path.includes("/")
        ? body && typeof body.id === "string"
        : body && Array.isArray(body.items) && body.items.every((item: { id?: unknown } | null) => item && typeof item.id === "string") &&
          (body.next_cursor === null || typeof body.next_cursor === "string");
      if (!valid) throw new WorkspaceTransportError("Backend returned an invalid response envelope.", response.status);
      return body as T;
    } catch (error) {
      if (error instanceof WorkspaceTransportError || (typeof error === "object" && error !== null && "httpStatus" in error)) throw error;
      throw new WorkspaceTransportError(controller.signal.aborted ? "Backend request timed out." : "Backend could not be reached.");
    } finally { clearTimeout(timer); }
  }
  return {
    listPatients: (query = {}) => get("patients", query),
    getPatient: (id) => get(`patients/${encodeURIComponent(id)}`),
    listPrescriptions: (query) => get("prescriptions", query),
    getPrescription: (id) => get(`prescriptions/${encodeURIComponent(id)}`),
    listShipments: (query) => get("shipments", query),
    getShipment: (id) => get(`shipments/${encodeURIComponent(id)}`),
  };
}
