import type { Patient, PatientList, Prescription, PrescriptionList, FollowUpTask, FollowUpTaskList, Shipment, ShipmentList, TaskUpdate, LibrarianRequest, LibrarianResponse } from './contracts';
export type PageQuery = { limit?: number; cursor?: string };
export type PatientQuery = PageQuery & { q?: string };
export type RelatedQuery = PageQuery & { patient_id: string };
/** Both mock and HTTP implementations should satisfy this interface. Reject failures with ApiFailure. */
export interface WorkspaceService {
  listPatients(query?: PatientQuery): Promise<PatientList>;
  getPatient(id: string): Promise<Patient>;
  listPrescriptions(query: RelatedQuery): Promise<PrescriptionList>;
  getPrescription(id: string): Promise<Prescription>;
  listFollowUpTasks(query: RelatedQuery): Promise<FollowUpTaskList>;
  getFollowUpTask(id: string): Promise<FollowUpTask>;
  listShipments(query: RelatedQuery): Promise<ShipmentList>;
  getShipment(id: string): Promise<Shipment>;
  updateFollowUpTask(id: string, update: TaskUpdate): Promise<FollowUpTask>;
  queryLibrarian(request: LibrarianRequest): Promise<LibrarianResponse>;
}
export type ApiFailure = { httpStatus: number; body: import('./contracts').Error };
