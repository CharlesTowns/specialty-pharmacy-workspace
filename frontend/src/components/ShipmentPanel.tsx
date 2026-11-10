import { useCallback } from "react";
import type { Shipment } from "../../../B03/types/contracts";
import type { PatientWorkspaceService } from "../services/fixtureWorkspaceService";
import { usePagedResource } from "../usePagedResource";
import { dateOnly, timestamp } from "../dates";

const statuses: Record<Shipment["status"], string> = {
  preparing: "Preparing",
  in_transit: "In transit",
  delayed: "Delayed",
  delivered: "Delivered",
  cancelled: "Cancelled",
};
export function ShipmentPanel({
  patientId,
  prescriptionId,
  service,
}: {
  patientId: string;
  prescriptionId: string;
  service: PatientWorkspaceService;
}) {
  const load = useCallback(async () => {
    // B03 filters shipments by patient only. Read every page before resolving the
    // prescription-specific empty state; never assume the first page is exhaustive.
    const items: Shipment[] = [];
    const seen = new Set<string>();
    let cursor: string | undefined;
    do {
      const page = await service.listShipments({
        patient_id: patientId,
        cursor,
      });
      items.push(
        ...page.items.filter(
          (s) =>
            s.patient_id === patientId && s.prescription_id === prescriptionId,
        ),
      );
      if (!page.next_cursor) break;
      if (seen.has(page.next_cursor))
        throw new Error("Repeated shipment cursor");
      seen.add(page.next_cursor);
      cursor = page.next_cursor;
    } while (cursor);
    return { items, next_cursor: null };
  }, [patientId, prescriptionId, service]);
  const result = usePagedResource(load);
  return (
    <section
      className="shipment-panel"
      aria-label={`Shipments for ${prescriptionId}`}
      aria-busy={result.loading}
    >
      <div className="shipment-heading">
        <h3>
          <span aria-hidden="true">◇</span> Shipment
        </h3>
        <span className="badge simulated">Simulated</span>
      </div>
      {result.loading && <p role="status">Loading shipments…</p>}
      {result.error && (
        <div role="alert">
          <p>
            Shipments couldn’t be loaded. Prescription information remains
            available.
          </p>
          <button onClick={result.retry}>Retry shipments</button>
        </div>
      )}
      {!result.loading && !result.error && result.items.length === 0 && (
        <div className="shipment-empty" role="status">
          <strong>No shipment recorded</strong>
          <p>No shipment is linked to this patient and prescription.</p>
        </div>
      )}
      {result.items.map((shipment) => (
        <article
          className="shipment-record"
          key={shipment.id}
          aria-label={`Shipment ${shipment.id}`}
        >
          <p className="shipment-association">
            <strong>Patient:</strong> {shipment.patient_id} <span>/</span>{" "}
            <strong>Rx:</strong> {shipment.prescription_id} <span>/</span>{" "}
            <strong>Shipment:</strong> {shipment.id}
          </p>
          <dl className="shipment-details">
            <div>
              <dt>Carrier</dt>
              <dd>{shipment.carrier_label}</dd>
            </div>
            <div>
              <dt>Tracking reference</dt>
              <dd>{shipment.tracking_reference}</dd>
            </div>
          </dl>
          <p className="tracking-note">
            Demo reference only · No live carrier tracking
          </p>
          <div className={`shipment-status ${shipment.status}`}>
            <strong>
              {shipment.status === "delivered" && (
                <span aria-hidden="true">✓ </span>
              )}
              {statuses[shipment.status]}
            </strong>
            <div>
              {shipment.status === "delivered" ? (
                <>
                  <span>Delivered</span>
                  <time>{timestamp(shipment.delivered_at)}</time>
                </>
              ) : (
                <>
                  <span>Estimated delivery · Not guaranteed</span>
                  <time>{dateOnly(shipment.estimated_delivery_date)}</time>
                </>
              )}
            </div>
          </div>
          {shipment.exception_note && (
            <div className="shipment-exception">
              <strong>Exception note</strong>
              <p>{shipment.exception_note}</p>
            </div>
          )}
          <footer className="record-footer">
            Updated {timestamp(shipment.updated_at)}
          </footer>
        </article>
      ))}
    </section>
  );
}
