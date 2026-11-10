import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { ShipmentPanel } from "../components/ShipmentPanel";
import { createFixtureWorkspaceService } from "../services/fixtureWorkspaceService";
import type { ShipmentList } from "../../../B03/types/contracts";

const service = () => createFixtureWorkspaceService(0);
async function select(user: ReturnType<typeof userEvent.setup>, name: string) {
  await user.click(
    await screen.findByRole("button", { name: new RegExp(name) }),
  );
}
describe("shipment panel", () => {
  it("shows the linked preparing record and nonfunctional tracking reference", async () => {
    const user = userEvent.setup();
    render(<App service={service()} />);
    await select(user, "Avery Demo");
    const card = await screen.findByRole("article", {
      name: "Shipment shp_001",
    });
    expect(card).toHaveTextContent("pat_001");
    expect(card).toHaveTextContent("rx_001");
    expect(card).toHaveTextContent("Preparing");
    expect(card).toHaveTextContent("Nov 4, 2027");
    expect(card).toHaveTextContent("Demo Carrier");
    expect(card).toHaveTextContent("DEMO-NOT-TRACKABLE-001");
    expect(within(card).queryByRole("link")).not.toBeInTheDocument();
    expect(card).toHaveTextContent("Not guaranteed");
    expect(card).toHaveTextContent("No live carrier tracking");
  });
  it("preserves delay uncertainty and clears shipment data on patient switch", async () => {
    const user = userEvent.setup();
    render(<App service={service()} />);
    await select(user, "Casey Sample");
    expect(
      await screen.findByText("Delayed", { exact: true }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Simulated sorting delay; revised estimate is unconfirmed.",
      ),
    ).toBeInTheDocument();
    await select(user, "Blair Example");
    expect(await screen.findByText("No shipment recorded")).toBeInTheDocument();
    expect(
      screen.queryByText("DEMO-NOT-TRACKABLE-003"),
    ).not.toBeInTheDocument();
    await select(user, "Emery Test");
    await screen.findByText("No prescriptions recorded");
    expect(
      screen.queryByRole("region", { name: /Shipments for/ }),
    ).not.toBeInTheDocument();
  });
  it("keeps prescriptions usable during shipment errors and retries", async () => {
    const user = userEvent.setup();
    const mock = service();
    mock.listShipments = vi
      .fn(mock.listShipments)
      .mockRejectedValueOnce(new Error("Unavailable"));
    render(<App service={mock} />);
    await select(user, "Avery Demo");
    await screen.findByRole("button", { name: "Retry shipments" });
    expect(
      screen.getByText("Demo Specialty Therapy A (synthetic; not a real drug)"),
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Retry shipments" }));
    expect(
      await screen.findByRole("article", { name: "Shipment shp_001" }),
    ).toBeInTheDocument();
  });
  it("discards late shipment responses from a previous patient", async () => {
    const user = userEvent.setup();
    const mock = service();
    const records = await mock.listShipments({ patient_id: "pat_001" });
    const original = mock.listShipments;
    let finish!: (value: ShipmentList) => void;
    mock.listShipments = vi.fn((query) =>
      query.patient_id === "pat_001"
        ? new Promise<ShipmentList>((resolve) => {
            finish = resolve;
          })
        : original(query),
    );
    render(<App service={mock} />);
    await select(user, "Avery Demo");
    await screen.findByText("Loading shipments…");
    await select(user, "Blair Example");
    await screen.findByText("No shipment recorded");
    await act(async () => finish(records));
    expect(
      screen.queryByText("DEMO-NOT-TRACKABLE-001"),
    ).not.toBeInTheDocument();
  });
  it("reads later pages and excludes other patients and prescriptions", async () => {
    const mock = service();
    const record = await mock.getShipment("shp_001");
    mock.listShipments = vi
      .fn()
      .mockResolvedValueOnce({
        items: [
          { ...record, patient_id: "pat_003" },
          { ...record, prescription_id: "rx_003" },
        ],
        next_cursor: "next",
      })
      .mockResolvedValueOnce({ items: [record], next_cursor: null });
    render(
      <ShipmentPanel
        patientId="pat_001"
        prescriptionId="rx_001"
        service={mock}
      />,
    );
    expect(
      await screen.findByRole("article", { name: "Shipment shp_001" }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("article")).toHaveLength(1);
    expect(mock.listShipments).toHaveBeenLastCalledWith({
      patient_id: "pat_001",
      cursor: "next",
    });
  });
  it("renders delivered time instead of an estimate without adding a fixture", async () => {
    const mock = service();
    const record = await mock.getShipment("shp_001");
    mock.listShipments = vi
      .fn()
      .mockResolvedValue({
        items: [
          {
            ...record,
            status: "delivered",
            delivered_at: "2027-10-25T14:20:00Z",
          },
        ],
        next_cursor: null,
      });
    render(
      <ShipmentPanel
        patientId="pat_001"
        prescriptionId="rx_001"
        service={mock}
      />,
    );
    await screen.findByRole("article", { name: "Shipment shp_001" });
    expect(screen.getByText(/Oct 25, 2027.*02:20 PM UTC/)).toBeInTheDocument();
    expect(screen.queryByText(/Estimated delivery/)).not.toBeInTheDocument();
  });
});
