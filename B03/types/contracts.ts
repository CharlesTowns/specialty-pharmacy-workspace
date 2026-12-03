// Proposed B03 v0.1.1. Structural types; runtime validation enforces conditional rules.
export type Patient = { id: string; display_name: string; birth_year: number; preferred_contact: "portal" | "phone"; care_program: string; status: "active" | "inactive"; is_fictional: true; updated_at: string; version: number };

export type Prescription = { id: string; patient_id: string; medication_label: string; status: "pending_review" | "active" | "on_hold" | "discontinued" | "pending_renewal"; refills_remaining: number; next_fill_date: string | null; review_required: boolean; is_fictional: true; updated_at: string; version: number; pending_refill_approval: boolean; renewal_note: string | null; renewal_follow_up_at: string | null };

export type FollowUpTask = { id: string; patient_id: string; prescription_id: string | null; title: string; reason: "refill" | "missing_information" | "shipment_exception" | "pharmacist_review"; status: "open" | "in_progress" | "completed"; priority: "routine" | "high"; due_at: string; assigned_role: "technician" | "pharmacist"; completed_at: string | null; is_fictional: true; updated_at: string; version: number };

export type Shipment = { id: string; patient_id: string; prescription_id: string; status: "preparing" | "in_transit" | "delayed" | "delivered" | "cancelled"; carrier_label: string; tracking_reference: string; estimated_delivery_date: string | null; delivered_at: string | null; exception_note: string | null; is_fictional: true; updated_at: string; version: number };

export type Source = { id: string; kind: "simulated_record" | "synthetic_reference"; title: string; locator: string; record_id: string | null; excerpt: string; retrieved_at: string; is_fictional: true };

export type LibrarianRequest = { patient_id: string; question: string };

export type Claim = { text: string; source_ids: Array<string> };

export type LibrarianResponse = { schema_version: "0.1.1"; request_id: string; patient_id: string; generated_at: string; status: "answered" | "insufficient_evidence" | "conflicting_evidence"; answer: string; claims: Array<Claim>; sources: Array<Source>; missing_information: Array<string>; insufficient_evidence: boolean; pharmacist_review_required: boolean; review_reasons: Array<string>; limitations: Array<string>; is_fictional: true };

export type TaskUpdate = { status: "open" | "in_progress" | "completed"; expected_version: number };

export type Error = { error: { code: "NOT_FOUND" | "INVALID_REQUEST" | "VERSION_CONFLICT" | "INVALID_TRANSITION" | "SERVICE_UNAVAILABLE" | "PROVIDER_UNAVAILABLE" | "INVALID_AI_OUTPUT" | "UNAUTHORIZED" | "FORBIDDEN"; message: string; request_id: string; retryable: boolean } };

export type PatientList = { items: Array<Patient>; next_cursor: string | null };

export type PrescriptionList = { items: Array<Prescription>; next_cursor: string | null };

export type FollowUpTaskList = { items: Array<FollowUpTask>; next_cursor: string | null };

export type ShipmentList = { items: Array<Shipment>; next_cursor: string | null };
