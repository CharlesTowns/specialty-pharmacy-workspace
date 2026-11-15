import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { LibrarianPanel } from "../components/LibrarianPanel";
import { createFixtureWorkspaceService } from "../services/fixtureWorkspaceService";
import { LibrarianError } from "../services/librarianService";
import type { LibrarianResponse } from "../../../B03/types/contracts";
import responses from "../../../B03/fixtures/librarian-responses.json";

const answers = responses as LibrarianResponse[];
async function submit(user: ReturnType<typeof userEvent.setup>, question = "What next fill date is recorded?") {
  await user.type(screen.getByRole("textbox", { name: "Question for the librarian" }), question);
  await user.click(screen.getByRole("button", { name: "Ask librarian" }));
}
describe("staff AI librarian", () => {
  it("shows answer, cited evidence, limitations, and selected-patient request", async () => {
    const user = userEvent.setup();
    const query = vi.fn().mockResolvedValue(answers[0]);
    render(<LibrarianPanel patientId="pat_001" patientName="Avery Demo" service={{ query }} />);
    expect(screen.getByRole("button", { name: "Ask librarian" })).toBeDisabled();
    await submit(user);
    expect(query).toHaveBeenCalledWith({ patient_id: "pat_001", question: "What next fill date is recorded?" }, expect.any(AbortSignal));
    expect(await screen.findByText(answers[0].answer)).toBeInTheDocument();
    expect(screen.getByText(answers[0].sources[0].excerpt)).toBeInTheDocument();
    const link = screen.getByRole("link", { name: "[src_001]" });
    expect(document.getElementById(link.getAttribute("href")!.slice(1))).toHaveTextContent("Avery prescription snapshot");
    expect(screen.getByText(answers[0].limitations[0])).toBeInTheDocument();
  });
  it.each([answers[1], answers[2], { ...answers[1], pharmacist_review_required: true,
    review_reasons: ["Clinical judgment requires a pharmacist."], answer: "A pharmacist must review this clinical question." }])("displays evidence gaps and review flags for $status", async answer => {
    const user = userEvent.setup();
    render(<LibrarianPanel patientId={answer.patient_id} patientName="Demo" service={{ query: vi.fn().mockResolvedValue(answer) }} />);
    await submit(user);
    expect(await screen.findByText(answer.answer)).toBeInTheDocument();
    for (const missing of answer.missing_information) expect(screen.getByText(missing)).toBeInTheDocument();
    if (answer.pharmacist_review_required) expect(screen.getByRole("alert")).toHaveTextContent("Pharmacist review required");
  });
  it("clears the previous answer during a new request and retries the submitted question", async () => {
    const user = userEvent.setup();
    const query = vi.fn().mockResolvedValueOnce(answers[0]).mockRejectedValueOnce(new LibrarianError("Provider offline", true, "req_099"))
      .mockResolvedValueOnce(answers[0]);
    render(<LibrarianPanel patientId="pat_001" patientName="Avery" service={{ query }} />);
    await submit(user);
    await screen.findByText(answers[0].answer);
    await user.click(screen.getByRole("button", { name: "Ask librarian" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Provider offline");
    expect(screen.queryByText(answers[0].answer)).not.toBeInTheDocument();
    await user.clear(screen.getByRole("textbox"));
    await user.type(screen.getByRole("textbox"), "An edited question");
    await user.click(screen.getByRole("button", { name: "Retry question" }));
    await screen.findByText(answers[0].answer);
    expect(query.mock.calls[2][0].question).toBe("What next fill date is recorded?");
  });
  it("hides retry for non-retryable errors and disables AI in standalone fixture mode", async () => {
    const user = userEvent.setup();
    const { unmount } = render(<LibrarianPanel patientId="pat_001" patientName="Avery" service={{ query: vi.fn().mockRejectedValue(new LibrarianError("Invalid output")) }} />);
    await submit(user);
    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid output");
    expect(screen.queryByRole("button", { name: "Retry question" })).not.toBeInTheDocument();
    unmount();
    render(<LibrarianPanel patientId="pat_001" patientName="Avery" />);
    expect(screen.getByRole("status")).toHaveTextContent("require backend API mode");
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  });
  it("aborts requests on patient switch and ignores late answers, including switching back", async () => {
    const user = userEvent.setup();
    let resolve!: (answer: LibrarianResponse) => void;
    const query = vi.fn().mockImplementation(() => new Promise<LibrarianResponse>(done => { resolve = done; }));
    render(<App service={createFixtureWorkspaceService(0)} librarianService={{ query }} />);
    await user.click(await screen.findByRole("button", { name: /Avery Demo/ }));
    await screen.findByRole("textbox", { name: "Question for the librarian" });
    await submit(user);
    expect(screen.getByRole("button", { name: "Asking…" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: /Emery Test/ }));
    await waitFor(() => expect(query.mock.calls[0][1].aborted).toBe(true));
    await act(async () => { resolve(answers[0]); });
    await screen.findByRole("textbox", { name: "Question for the librarian" });
    expect(screen.queryByText(answers[0].answer)).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Avery Demo/ }));
    expect(await screen.findByRole("textbox", { name: "Question for the librarian" })).toHaveValue("");
    expect(within(screen.getByRole("region", { name: "AI Librarian" })).queryByText(answers[0].answer)).not.toBeInTheDocument();
  });
});
