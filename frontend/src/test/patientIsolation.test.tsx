import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { createHttpWorkspaceService } from "../services/httpWorkspaceService";
import { createFixtureWorkspaceService } from "../services/fixtureWorkspaceService";
import patients from "../../../B03/fixtures/patients.json";
import prescriptions from "../../../B03/fixtures/prescriptions.json";
import shipments from "../../../B03/fixtures/shipments.json";

const avery = patients.find(patient => patient.id === "pat_001")!;
const casey = patients.find(patient => patient.id === "pat_003")!;
const averyRx = prescriptions.find(rx => rx.patient_id === avery.id)!;
const caseyRx = prescriptions.find(rx => rx.patient_id === casey.id)!;
const caseyShipment = shipments.find(shipment => shipment.patient_id === casey.id)!;
const json = (body: unknown) => new Response(JSON.stringify(body));

function httpSetup({ badPatient = false, paginated = false, badShipment = false } = {}) {
  let corrupt = true;
  const secondRx = { ...averyRx, id: "rx_006", medication_label: "Second Avery prescription" };
  const fetchImpl = vi.fn<typeof fetch>().mockImplementation(async input => {
    const url = new URL(String(input), "http://test.local");
    switch (url.pathname) {
      case "/api/v1/patients": return json({ items: [avery, casey], next_cursor: null });
      case "/api/v1/patients/pat_001": return json(badPatient && corrupt ? casey : avery);
      case "/api/v1/prescriptions":
        if (badPatient || badShipment) return json({ items: [averyRx], next_cursor: null });
        if (paginated && !url.searchParams.has("cursor")) return json({ items: [averyRx], next_cursor: "opaque-page-2" });
        return json({ items: corrupt ? [secondRx, caseyRx] : [paginated ? secondRx : averyRx], next_cursor: null });
      case "/api/v1/shipments": return json({ items: badShipment && corrupt ? [caseyShipment] : [], next_cursor: null });
      default: throw new Error(`Unexpected request: ${url}`);
    }
  });
  render(<App service={createHttpWorkspaceService({ fetchImpl })} dataSource="http" />);
  return { fetchImpl, recover: () => { corrupt = false; } };
}
async function selectAvery(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole("button", { name: /Avery Demo/ }));
}

describe("patient isolation with HTTP responses", () => {
  it("rejects Casey's prescription under Avery's heading, rejects the whole mixed page, and recovers on retry", async () => {
    const user = userEvent.setup();
    const { fetchImpl, recover } = httpSetup();
    await selectAvery(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("Prescriptions couldn’t be loaded");
    expect(screen.getByRole("heading", { name: "Avery Demo" })).toBeInTheDocument();
    expect(screen.queryByRole("article")).not.toBeInTheDocument();
    expect(screen.queryByText(caseyRx.medication_label)).not.toBeInTheDocument();
    expect(fetchImpl.mock.calls.some(([url]) => String(url).includes("/shipments"))).toBe(false);
    recover();
    await user.click(screen.getByRole("button", { name: "Retry prescriptions" }));
    expect(await screen.findByRole("article", { name: averyRx.medication_label })).toBeInTheDocument();
  });
  it("rejects a mismatched later page while preserving earlier valid records, then retries that page", async () => {
    const user = userEvent.setup();
    const { fetchImpl, recover } = httpSetup({ paginated: true });
    await selectAvery(user);
    await screen.findByRole("article", { name: averyRx.medication_label });
    await user.click(await screen.findByRole("button", { name: "Load more prescriptions" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Prescriptions couldn’t be loaded");
    expect(screen.getByRole("article", { name: averyRx.medication_label })).toBeInTheDocument();
    expect(screen.queryByText(caseyRx.medication_label)).not.toBeInTheDocument();
    expect(screen.queryByText("Second Avery prescription")).not.toBeInTheDocument();
    recover();
    await user.click(screen.getByRole("button", { name: "Retry prescriptions" }));
    expect(await screen.findByRole("article", { name: "Second Avery prescription" })).toBeInTheDocument();
    const requests = fetchImpl.mock.calls.map(([url]) => String(url)).filter(url => url.includes("opaque-page-2"));
    expect(requests).toHaveLength(2);
    expect(screen.queryByText(caseyRx.medication_label)).not.toBeInTheDocument();
  });
  it("rejects another patient's detail record before loading related records and recovers on retry", async () => {
    const user = userEvent.setup();
    const { fetchImpl, recover } = httpSetup({ badPatient: true });
    await selectAvery(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("Patient couldn’t be loaded");
    expect(screen.queryByRole("heading", { name: "Casey Sample" })).not.toBeInTheDocument();
    expect(fetchImpl.mock.calls.some(([url]) => String(url).includes("/prescriptions"))).toBe(false);
    recover();
    await user.click(screen.getByRole("button", { name: "Retry patient" }));
    expect(await screen.findByRole("heading", { name: "Avery Demo" })).toBeInTheDocument();
  });
  it("rejects a foreign shipment as an error while keeping Avery's prescription usable", async () => {
    const user = userEvent.setup();
    const { recover } = httpSetup({ badShipment: true });
    await selectAvery(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("Shipments couldn’t be loaded");
    expect(screen.getByRole("article", { name: averyRx.medication_label })).toBeInTheDocument();
    expect(screen.queryByRole("article", { name: `Shipment ${caseyShipment.id}` })).not.toBeInTheDocument();
    const shipmentPanel = screen.getByRole("region", { name: `Shipments for ${averyRx.id}` });
    expect(within(shipmentPanel).queryByText("No shipment recorded")).not.toBeInTheDocument();
    recover();
    await user.click(screen.getByRole("button", { name: "Retry shipments" }));
    expect(await within(shipmentPanel).findByText("No shipment recorded")).toBeInTheDocument();
  });
});

describe("patient isolation for alternate service adapters", () => {
  it("rejects a foreign prescription even when an adapter bypasses HTTP validation", async () => {
    const user = userEvent.setup();
    const service = createFixtureWorkspaceService(0);
    const foreign = await service.getPrescription(caseyRx.id);
    service.listPrescriptions = vi.fn().mockResolvedValue({ items: [foreign], next_cursor: null });
    render(<App service={service} />);
    await selectAvery(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("Prescriptions couldn’t be loaded");
    expect(screen.queryByText(caseyRx.medication_label)).not.toBeInTheDocument();
  });
  it("rejects a foreign patient detail even when an adapter bypasses HTTP validation", async () => {
    const user = userEvent.setup();
    const service = createFixtureWorkspaceService(0);
    service.getPatient = vi.fn().mockResolvedValue(await service.getPatient(casey.id));
    service.listPrescriptions = vi.fn(service.listPrescriptions);
    render(<App service={service} />);
    await selectAvery(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("Patient couldn’t be loaded");
    expect(screen.queryByRole("heading", { name: "Casey Sample" })).not.toBeInTheDocument();
    expect(service.listPrescriptions).not.toHaveBeenCalled();
  });
});
