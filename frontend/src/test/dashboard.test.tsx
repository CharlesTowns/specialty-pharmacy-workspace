import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { createFixtureWorkspaceService } from "../services/fixtureWorkspaceService";
import type { PrescriptionList } from "../../../B03/types/contracts";

const service = () => createFixtureWorkspaceService(0);
async function select(user: ReturnType<typeof userEvent.setup>, name: string) {
  await user.click(
    await screen.findByRole("button", { name: new RegExp(name) }),
  );
}

describe("patient workspace", () => {
  it("shows Avery’s prescription, then clears it for Emery’s empty records", async () => {
    const user = userEvent.setup();
    render(<App service={service()} />);
    expect(screen.getByText("No patient selected")).toBeInTheDocument();
    await select(user, "Avery Demo");
    expect(
      await screen.findByText(
        "Demo Specialty Therapy A (synthetic; not a real drug)",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Nov 2, 2027")).toBeInTheDocument();
    await select(user, "Emery Test");
    expect(
      screen.queryByText(
        "Demo Specialty Therapy A (synthetic; not a real drug)",
      ),
    ).not.toBeInTheDocument();
    expect(
      await screen.findByText("No prescriptions recorded"),
    ).toBeInTheDocument();
  });

  it("preserves zero refills and separates pending renewal from pharmacist review", async () => {
    const user = userEvent.setup();
    render(<App service={service()} />);
    await select(user, "Blair Example");
    expect(await screen.findByText("Pending renewal")).toBeInTheDocument();
    expect(screen.getByText("0")).toBeInTheDocument();
    expect(screen.getByText("Not flagged")).toBeInTheDocument();
    expect(screen.getByText("Not recorded")).toBeInTheDocument();
    expect(
      screen.getByText(/Provider office contacted October 26/),
    ).toBeInTheDocument();
    expect(screen.getByText(/Oct 29, 2027.*UTC/)).toBeInTheDocument();
    await select(user, "Drew Fictional");
    expect(
      await screen.findByText("Pharmacist review required"),
    ).toBeInTheDocument();
    expect(screen.getByText("On hold")).toBeInTheDocument();
  });

  it("searches case-insensitively, trims whitespace, and shows no matches", async () => {
    const user = userEvent.setup();
    render(<App service={service()} />);
    const input = screen.getByRole("searchbox");
    await user.type(input, "  aVeRy  ");
    expect(
      await screen.findByRole("button", { name: /Avery Demo/ }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Blair Example/ }),
    ).not.toBeInTheDocument();
    await user.clear(input);
    await user.type(input, "unknown");
    expect(await screen.findByText(/No matching patients/)).toBeInTheDocument();
  });

  it("discards an old patient’s prescription response after switching", async () => {
    const user = userEvent.setup();
    const mock = service();
    const avery = await mock.listPrescriptions({ patient_id: "pat_001" });
    const original = mock.listPrescriptions;
    let finish!: (value: PrescriptionList) => void;
    mock.listPrescriptions = vi.fn((query) =>
      query.patient_id === "pat_001"
        ? new Promise<PrescriptionList>((resolve) => {
            finish = resolve;
          })
        : original(query),
    );
    render(<App service={mock} />);
    await select(user, "Avery Demo");
    await screen.findByText("Loading prescriptions…");
    await select(user, "Emery Test");
    await screen.findByText("No prescriptions recorded");
    await act(async () => finish(avery));
    expect(
      screen.queryByText(
        "Demo Specialty Therapy A (synthetic; not a real drug)",
      ),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Emery Test" }),
    ).toBeInTheDocument();
  });

  it("retains the patient summary when prescriptions fail and supports retry", async () => {
    const user = userEvent.setup();
    const mock = service();
    mock.listPrescriptions = vi
      .fn(mock.listPrescriptions)
      .mockRejectedValueOnce(new Error("failure"));
    render(<App service={mock} />);
    await select(user, "Avery Demo");
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Prescriptions couldn’t be loaded",
    );
    expect(
      screen.getByRole("heading", { name: "Avery Demo" }),
    ).toBeInTheDocument();
    await user.click(
      screen.getByRole("button", { name: "Retry prescriptions" }),
    );
    expect(
      await screen.findByText(
        "Demo Specialty Therapy A (synthetic; not a real drug)",
      ),
    ).toBeInTheDocument();
  });

  it("reports missing patients without rendering their prescriptions", async () => {
    const user = userEvent.setup();
    const mock = service();
    mock.getPatient = vi.fn().mockRejectedValue({ httpStatus: 404 });
    mock.listPrescriptions = vi.fn(mock.listPrescriptions);
    render(<App service={mock} />);
    await select(user, "Avery Demo");
    expect(await screen.findByText("Patient not found")).toBeInTheDocument();
    expect(mock.listPrescriptions).not.toHaveBeenCalled();
  });

  it("supports directory errors and pagination without duplicate patients", async () => {
    const user = userEvent.setup();
    const mock = service();
    const list = mock.listPatients;
    mock.listPatients = vi
      .fn((query) => list({ ...query, limit: 2 }))
      .mockRejectedValueOnce(new Error("failure"));
    render(<App service={mock} />);
    await screen.findByText("Patients couldn’t be loaded.");
    await user.click(screen.getByRole("button", { name: "Retry patients" }));
    await screen.findByRole("button", { name: /Avery Demo/ });
    await user.click(
      screen.getByRole("button", { name: "Load more patients" }),
    );
    await screen.findByRole("button", { name: /Drew Fictional/ });
    await user.click(
      screen.getByRole("button", { name: "Load more patients" }),
    );
    await screen.findByRole("button", { name: /Emery Test/ });
    await waitFor(() =>
      expect(
        screen.queryByRole("button", { name: "Load more patients" }),
      ).not.toBeInTheDocument(),
    );
    expect(screen.getAllByRole("button", { name: /Avery Demo/ })).toHaveLength(
      1,
    );
  });
});

describe("fixture adapter contract", () => {
  it("scopes prescriptions, isolates returned objects, and distinguishes unknown records", async () => {
    const mock = service();
    const result = await mock.listPrescriptions({ patient_id: "pat_001" });
    expect(result.items.map((rx) => rx.id)).toEqual(["rx_001"]);
    result.items[0].patient_id = "pat_005";
    expect((await mock.getPrescription("rx_001")).patient_id).toBe("pat_001");
    expect(
      (await mock.listPrescriptions({ patient_id: "pat_999" })).items,
    ).toEqual([]);
    await expect(mock.getPatient("pat_999")).rejects.toMatchObject({
      httpStatus: 404,
    });
  });
  it("rejects cursors reused with different filters and invalid limits", async () => {
    const mock = service();
    const first = await mock.listPatients({ limit: 1 });
    await expect(
      mock.listPatients({ q: "Avery", cursor: first.next_cursor! }),
    ).rejects.toMatchObject({ httpStatus: 422 });
    await expect(mock.listPatients({ limit: 0 })).rejects.toMatchObject({
      httpStatus: 422,
    });
  });
});
