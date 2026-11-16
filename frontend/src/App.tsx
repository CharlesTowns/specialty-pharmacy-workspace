import { useCallback, useEffect, useState } from "react";
import type { Patient } from "../../B03/types/contracts";
import {
  fixtureWorkspaceService,
  type PatientWorkspaceService,
} from "./services/fixtureWorkspaceService";
import { usePagedResource } from "./usePagedResource";
import { timestamp } from "./dates";
import { PrescriptionPanel } from "./components/PrescriptionPanel";
import { LibrarianPanel } from "./components/LibrarianPanel";
import type { LibrarianService } from "./services/librarianService";

function PatientResults({
  query,
  selectedId,
  onSelect,
  service,
}: {
  query: string;
  selectedId: string | null;
  onSelect: (id: string) => void;
  service: PatientWorkspaceService;
}) {
  const load = useCallback(
    (cursor?: string) => service.listPatients({ q: query, cursor }),
    [query, service],
  );
  const result = usePagedResource(load);
  return (
    <div aria-busy={result.loading}>
      <ul className="patient-list">
        {result.items.map((patient) => (
          <li key={patient.id}>
            <button
              className={`patient-button ${selectedId === patient.id ? "selected" : ""}`}
              aria-pressed={selectedId === patient.id}
              onClick={() => onSelect(patient.id)}
            >
              <span className="avatar" aria-hidden="true">
                {patient.display_name
                  .split(" ")
                  .map((word) => word[0])
                  .join("")}
              </span>
              <span>
                <strong>{patient.display_name}</strong>
                <small>
                  Born {patient.birth_year} · {patient.id}
                </small>
              </span>
              <span className="arrow" aria-hidden="true">
                ›
              </span>
            </button>
          </li>
        ))}
      </ul>
      {result.loading && (
        <p className="list-message" role="status">
          Loading patients…
        </p>
      )}
      {result.error && (
        <div className="list-message" role="alert">
          <p>Patients couldn’t be loaded.</p>
          <button onClick={result.retry}>Retry patients</button>
        </div>
      )}
      {!result.loading && !result.error && result.items.length === 0 && (
        <p className="list-message" role="status">
          No matching patients. Try a different name.
        </p>
      )}
      {result.nextCursor && !result.error && (
        <button
          className="load-more"
          disabled={result.loading}
          onClick={result.loadMore}
        >
          Load more patients
        </button>
      )}
    </div>
  );
}
function PatientWorkspace({
  patientId,
  service,
  librarianService,
}: {
  patientId: string;
  service: PatientWorkspaceService;
  librarianService?: LibrarianService;
}) {
  const [patient, setPatient] = useState<Patient | null>(null);
  const [error, setError] = useState<"missing" | "failed" | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setError(null);
    setPatient(null);
    service
      .getPatient(patientId)
      .then((record) => {
        if (!active) return;
        if (record.id !== patientId) throw new Error("Patient identity mismatch");
        setPatient(record);
      })
      .catch((reason: unknown) => {
        if (active)
          setError(
            typeof reason === "object" &&
              reason !== null &&
              "httpStatus" in reason &&
              reason.httpStatus === 404
              ? "missing"
              : "failed",
          );
      });
    return () => {
      active = false;
    };
  }, [patientId, service, attempt]);
  if (error)
    return (
      <div className="state error" role="alert">
        <h2>
          {error === "missing"
            ? "Patient not found"
            : "Patient couldn’t be loaded"}
        </h2>
        <p>Select another patient or try again.</p>
        <button onClick={() => setAttempt((n) => n + 1)}>Retry patient</button>
      </div>
    );
  if (!patient)
    return (
      <div className="state" role="status">
        Loading patient workspace…
      </div>
    );
  return (
    <>
      <section className="patient-summary" aria-labelledby="patient-name">
        <div className="summary-title">
          <div>
            <span className="eyebrow">Patient overview · {patient.id}</span>
            <h2 id="patient-name">{patient.display_name}</h2>
          </div>
          <span className="badge green">
            {patient.status === "active"
              ? "Active patient"
              : "Inactive patient"}
          </span>
        </div>
        <dl className="patient-facts">
          <div>
            <dt>Birth year</dt>
            <dd>{patient.birth_year}</dd>
          </div>
          <div>
            <dt>Preferred contact</dt>
            <dd className="capitalize">{patient.preferred_contact}</dd>
          </div>
          <div>
            <dt>Care program</dt>
            <dd>{patient.care_program}</dd>
          </div>
        </dl>
        <p className="summary-updated">
          Record updated {timestamp(patient.updated_at)}
        </p>
      </section>
      <PrescriptionPanel patientId={patientId} service={service} />
      <LibrarianPanel key={patientId} patientId={patientId} patientName={patient.display_name} service={librarianService} />
    </>
  );
}
export default function App({
  service = fixtureWorkspaceService,
  dataSource = "fixtures",
  librarianService,
}: {
  service?: PatientWorkspaceService;
  dataSource?: "http" | "fixtures";
  librarianService?: LibrarianService;
}) {
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const normalizedQuery = query.trim().toLowerCase();
  return (
    <>
      <a className="skip-link" href="#workspace">
        Skip to patient workspace
      </a>
      <div className="demo-banner">
        <strong>Fictional data only</strong>
        <span>
          Synthetic therapies · For demonstration, not clinical guidance
        </span>
      </div>
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            ✚
          </span>
          <div>
            <strong>Specialty Pharmacy</strong>
            <span>Patient workspace</span>
          </div>
        </div>
        <span className="environment">
          <span aria-hidden="true" />
          {dataSource === "http" ? "Backend API mode" : "Local fixture mode"}
        </span>
      </header>
      <div className="page-heading">
        <div>
          <span className="eyebrow">Care coordination</span>
          <h1>A clearer view of each patient.</h1>
          <p>Select a patient to review their recorded prescriptions.</p>
        </div>
        <div className="demo-clock">
          <span>Fixture reference date</span>
          <strong>October 26, 2027</strong>
          <small>10:00 UTC · Fixed demonstration clock</small>
        </div>
      </div>
      <div className="workspace-layout">
        <aside className="patient-sidebar" aria-labelledby="patients-heading">
          <div className="sidebar-heading">
            <h2 id="patients-heading">Patients</h2>
            <span className="eyebrow">Fictional directory</span>
          </div>
          <div className="search-box">
            <label htmlFor="patient-search">Search by name</label>
            <input
              id="patient-search"
              type="search"
              placeholder="Find a patient…"
              maxLength={100}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
          <PatientResults
            key={normalizedQuery}
            query={normalizedQuery}
            selectedId={selectedId}
            onSelect={setSelectedId}
            service={service}
          />
          <p className="sidebar-note">
            Records are linked to the selected patient. All information is read
            only.
          </p>
        </aside>
        <main id="workspace" tabIndex={-1}>
          {selectedId ? (
            <PatientWorkspace
              key={selectedId}
              patientId={selectedId}
              service={service}
              librarianService={librarianService}
            />
          ) : (
            <section className="welcome state">
              <span className="empty-symbol" aria-hidden="true">
                ＋
              </span>
              <span className="eyebrow">Your patient workspace</span>
              <h2>Start with a patient.</h2>
              <p>
                Choose a name from the directory to see prescription status,
                refill dates, and renewal information together.
              </p>
              <span className="welcome-note">No patient selected</span>
            </section>
          )}
        </main>
      </div>
      <footer className="app-footer">
        <span>Specialty Pharmacy Workspace · Alpha interface</span>
        <span>Simulated records · No live pharmacy connection</span>
      </footer>
    </>
  );
}
