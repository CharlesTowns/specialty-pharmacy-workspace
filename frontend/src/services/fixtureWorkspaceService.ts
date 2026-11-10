import shipmentsJson from "../../../B03/fixtures/shipments.json";
import patientsJson from "../../../B03/fixtures/patients.json";
import prescriptionsJson from "../../../B03/fixtures/prescriptions.json";
import type {
  Patient,
  Prescription,
  Shipment,
} from "../../../B03/types/contracts";
import type {
  ApiFailure,
  PageQuery,
  WorkspaceService,
} from "../../../B03/types/service-contract";

// Only the read methods used by this screen; no stubbed mutation or AI methods.
export type PatientWorkspaceService = Pick<
  WorkspaceService,
  | "listPatients"
  | "getPatient"
  | "listPrescriptions"
  | "getPrescription"
  | "listShipments"
  | "getShipment"
>;

// B03's Python validator owns fixture schema validation; don't copy its schemas here.
const patients = patientsJson as Patient[];
const prescriptions = prescriptionsJson as Prescription[];
const shipments = shipmentsJson as Shipment[];

function failure(code: "NOT_FOUND" | "INVALID_REQUEST"): ApiFailure {
  return {
    httpStatus: code === "NOT_FOUND" ? 404 : 422,
    body: {
      error: {
        code,
        message:
          code === "NOT_FOUND" ? "Record not found." : "Invalid list request.",
        request_id: "req_001",
        retryable: false,
      },
    },
  };
}

function page<T extends { id: string }>(
  rows: T[],
  query: PageQuery,
  filter: string,
) {
  const limit = query.limit ?? 25;
  if (!Number.isInteger(limit) || limit < 1 || limit > 100)
    throw failure("INVALID_REQUEST");
  let after = "";
  if (query.cursor !== undefined) {
    try {
      const cursor = JSON.parse(decodeURIComponent(query.cursor));
      if (
        cursor.filter !== filter ||
        typeof cursor.after !== "string" ||
        !rows.some((r) => r.id === cursor.after)
      ) {
        throw new Error("Invalid cursor");
      }
      after = cursor.after;
    } catch {
      throw failure("INVALID_REQUEST");
    }
  }
  const remaining = rows
    .filter((row) => row.id > after)
    .sort((a, b) => a.id.localeCompare(b.id));
  const items = remaining.slice(0, limit);
  return structuredClone({
    items,
    next_cursor:
      remaining.length > limit
        ? encodeURIComponent(
            JSON.stringify({ filter, after: items.at(-1)!.id }),
          )
        : null,
  });
}

export function createFixtureWorkspaceService(
  latencyMs = 180,
): PatientWorkspaceService {
  const wait = () =>
    new Promise<void>((resolve) => setTimeout(resolve, latencyMs));
  return {
    async listPatients(query = {}) {
      await wait();
      const q = (query.q ?? "").trim().toLowerCase();
      if (q.length > 100) throw failure("INVALID_REQUEST");
      return page(
        patients.filter((p) => p.display_name.toLowerCase().includes(q)),
        query,
        `patients:${q}`,
      );
    },
    async getPatient(id) {
      await wait();
      const record = patients.find((p) => p.id === id);
      if (!record) throw failure("NOT_FOUND");
      return structuredClone(record);
    },
    async listPrescriptions(query) {
      await wait();
      if (!/^[a-z]+_[0-9]{3}$/.test(query.patient_id))
        throw failure("INVALID_REQUEST");
      return page(
        prescriptions.filter((p) => p.patient_id === query.patient_id),
        query,
        `prescriptions:${query.patient_id}`,
      );
    },
    async listShipments(query) {
      await wait();
      if (!/^[a-z]+_[0-9]{3}$/.test(query.patient_id))
        throw failure("INVALID_REQUEST");
      const rows = shipments.filter((s) => s.patient_id === query.patient_id);
      if (
        rows.some(
          (s) =>
            !prescriptions.some(
              (rx) =>
                rx.id === s.prescription_id && rx.patient_id === s.patient_id,
            ),
        )
      ) {
        throw failure("INVALID_REQUEST");
      }
      return page(rows, query, `shipments:${query.patient_id}`);
    },
    async getShipment(id) {
      await wait();
      const record = shipments.find((s) => s.id === id);
      if (!record) throw failure("NOT_FOUND");
      return structuredClone(record);
    },
    async getPrescription(id) {
      await wait();
      const record = prescriptions.find((p) => p.id === id);
      if (!record) throw failure("NOT_FOUND");
      return structuredClone(record);
    },
  };
}

export const fixtureWorkspaceService = createFixtureWorkspaceService();
