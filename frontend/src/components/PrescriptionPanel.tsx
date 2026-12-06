import { dateOnly, timestamp } from "../dates";
import { ShipmentPanel } from "./ShipmentPanel";
import { useCallback } from "react";
import type { Prescription } from "../../../B03/types/contracts";
import type { PatientWorkspaceService } from "../services/fixtureWorkspaceService";
import { usePagedResource } from "../usePagedResource";

const statuses: Record<Prescription["status"], string> = {
  active: "Active",
  pending_review: "Pending review",
  on_hold: "On hold",
  discontinued: "Discontinued",
  pending_renewal: "Pending renewal",
};
function PrescriptionCard({
  prescription: rx,
}: {
  prescription: Prescription;
}) {
  return (
    <article className="prescription-card" aria-labelledby={`title-${rx.id}`}>
      <div className="card-top">
        <span className="eyebrow">Prescription · {rx.id}</span>
        <span className={`badge ${rx.status === "active" ? "green" : "amber"}`}>
          {statuses[rx.status]}
        </span>
      </div>
      <h3 id={`title-${rx.id}`}>{rx.medication_label}</h3>
      <dl className="rx-facts">
        <div>
          <dt>Refills remaining</dt>
          <dd className="refill-count">{rx.refills_remaining}</dd>
        </div>
        <div>
          <dt>Next fill date</dt>
          <dd>{dateOnly(rx.next_fill_date)}</dd>
        </div>
        <div>
          <dt>Pharmacist review</dt>
          <dd>{rx.review_required ? "Required" : "Not flagged"}</dd>
        </div>
      </dl>
      {rx.review_required && (
        <div className="notice review">
          <strong>Pharmacist review required</strong>
          <p>This record requires human review. No clearance is implied.</p>
        </div>
      )}
      <section
        className={`renewal ${rx.pending_refill_approval ? "pending" : ""}`}
        aria-label="Renewal information"
      >
        <div className="renewal-heading">
          <h4>Prescription renewal</h4>
          <span>
            {rx.pending_refill_approval ? "Awaiting completion" : "Not pending"}
          </span>
        </div>
        {rx.pending_refill_approval && (
          <p className="renewal-explanation">
            Provider contact alone does not clear this flag. A new prescription
            and patient contact to coordinate delivery are both needed.
          </p>
        )}
        <dl className="renewal-details">
          <div>
            <dt>Renewal note</dt>
            <dd>{rx.renewal_note ?? "Not recorded"}</dd>
          </div>
          <div>
            <dt>Follow-up time</dt>
            <dd>{timestamp(rx.renewal_follow_up_at)}</dd>
          </div>
        </dl>
      </section>
      <footer className="record-footer">
        Simulated prescription · Updated {timestamp(rx.updated_at)}
      </footer>
    </article>
  );
}
export function PrescriptionPanel({
  patientId,
  service,
}: {
  patientId: string;
  service: PatientWorkspaceService;
}) {
  const load = useCallback(
    async (cursor?: string) => {
      const page = await service.listPrescriptions({ patient_id: patientId, cursor });
      // Alternate adapters must respect the same patient boundary as HTTP.
      if (page.items.some(rx => rx.patient_id !== patientId)) {
        throw new Error("Prescription patient mismatch");
      }
      return page;
    },
    [patientId, service],
  );
  const result = usePagedResource(load);
  return (
    <section aria-labelledby="prescriptions-heading" aria-busy={result.loading}>
      <div className="section-heading">
        <div>
          <span className="eyebrow">Selected patient records</span>
          <h2 id="prescriptions-heading">Prescriptions</h2>
        </div>
        <span className="read-only">Read only</span>
      </div>
      {result.items.map((rx) => (
        <div className="prescription-shipment-row" key={rx.id}>
          <PrescriptionCard prescription={rx} />
          <ShipmentPanel
            patientId={patientId}
            prescriptionId={rx.id}
            service={service}
          />
        </div>
      ))}
      {result.loading && (
        <div className="state" role="status">
          Loading prescriptions…
        </div>
      )}
      {result.error && (
        <div className="state error" role="alert">
          <h3>Prescriptions couldn’t be loaded</h3>
          <p>The patient summary remains available.</p>
          <button onClick={result.retry}>Retry prescriptions</button>
        </div>
      )}
      {!result.loading && !result.error && result.items.length === 0 && (
        <div className="state empty" role="status">
          <span className="empty-symbol" aria-hidden="true">
            ＋
          </span>
          <h3>No prescriptions recorded</h3>
          <p>
            This fictional patient has no linked prescriptions in the supplied
            records.
          </p>
        </div>
      )}
      {result.nextCursor && !result.error && (
        <button
          className="load-more"
          disabled={result.loading}
          onClick={result.loadMore}
        >
          Load more prescriptions
        </button>
      )}
    </section>
  );
}
