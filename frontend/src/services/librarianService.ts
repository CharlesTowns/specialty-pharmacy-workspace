import Ajv2020 from "ajv/dist/2020";
import addFormats from "ajv-formats";
import schema from "../../../B03/contracts/ai-librarian-response.schema.json";
import type { LibrarianRequest, LibrarianResponse } from "../../../B03/types/contracts";

const ajv = new Ajv2020({ strict: false });
addFormats(ajv);
const validate = ajv.compile<LibrarianResponse>(schema);

export type LibrarianService = {
  query: (request: LibrarianRequest, signal?: AbortSignal) => Promise<LibrarianResponse>;
};

export class LibrarianError extends Error {
  constructor(message: string, public readonly retryable = false, public readonly requestId?: string) {
    super(message);
    this.name = "LibrarianError";
  }
}

export function createLibrarianService({
  baseUrl = "/api/v1", fetchImpl = globalThis.fetch.bind(globalThis), timeoutMs = 25000,
}: { baseUrl?: string; fetchImpl?: typeof fetch; timeoutMs?: number } = {}): LibrarianService {
  return {
    async query(request, signal) {
      const question = request.question.trim();
      if (!question || question.length > 2000 || !/^[a-z]+_[0-9]{3}$/.test(request.patient_id)) {
        throw new LibrarianError("Enter a question of up to 2,000 characters for the selected patient.");
      }
      const controller = new AbortController();
      const abort = () => controller.abort();
      signal?.addEventListener("abort", abort, { once: true });
      if (signal?.aborted) controller.abort();
      const timer = setTimeout(abort, timeoutMs);
      try {
        const response = await fetchImpl(`${baseUrl.replace(/\/$/, "")}/librarian/query`, {
          method: "POST",
          headers: { Accept: "application/json", "Content-Type": "application/json" },
          body: JSON.stringify({ patient_id: request.patient_id, question }),
          signal: controller.signal,
        });
        const body = await response.json().catch(() => {
          throw new LibrarianError("The librarian returned an unreadable response. Try again later.", true);
        });
        if (!response.ok) {
          const error = body?.error;
          const messages: Record<string, string> = {
            NOT_FOUND: "This patient could not be found. Select another patient.",
            INVALID_REQUEST: "The question could not be accepted. Check it and submit again.",
            PROVIDER_UNAVAILABLE: "The AI service is unavailable. Please try again later.",
            SERVICE_UNAVAILABLE: "Required patient information is unavailable. Please try again later.",
            INVALID_AI_OUTPUT: "The AI response could not be verified. No answer is displayed.",
          };
          throw new LibrarianError(
            typeof error?.code === "string" && Object.hasOwn(messages, error.code)
              ? messages[error.code] : "The librarian request failed. Try again later.",
            error?.retryable === true,
            typeof error?.request_id === "string" ? error.request_id : undefined,
          );
        }
        if (!validate(body) || body.patient_id !== request.patient_id) {
          throw new LibrarianError("The librarian response did not match this patient or the expected format. No answer is displayed.");
        }
        const ids = new Set(body.sources.map(source => source.id));
        if (ids.size !== body.sources.length || body.claims.some(claim => claim.source_ids.some(id => !ids.has(id)))) {
          throw new LibrarianError("The answer contains invalid source references. No answer is displayed.");
        }
        return body;
      } catch (error) {
        if (signal?.aborted) throw new DOMException("Cancelled", "AbortError");
        if (error instanceof LibrarianError) throw error;
        throw new LibrarianError(controller.signal.aborted
          ? "The librarian request timed out. Try again."
          : "The librarian could not be reached. Check the backend connection and try again.", true);
      } finally {
        clearTimeout(timer);
        signal?.removeEventListener("abort", abort);
      }
    },
  };
}
