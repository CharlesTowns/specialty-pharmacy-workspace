import { useEffect, useId, useRef, useState } from "react";
import type { LibrarianResponse } from "../../../B03/types/contracts";
import { LibrarianError, type LibrarianService } from "../services/librarianService";
import { timestamp } from "../dates";

export function LibrarianPanel({ patientId, patientName, service }: {
  patientId: string; patientName: string; service?: LibrarianService;
}) {
  const id = useId();
  const [question, setQuestion] = useState("");
  const [submitted, setSubmitted] = useState("");
  const [result, setResult] = useState<LibrarianResponse | null>(null);
  const [error, setError] = useState<LibrarianError | null>(null);
  const [loading, setLoading] = useState(false);
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => { pending.current?.abort(); }, []);

  async function ask(text: string) {
    if (!service || pending.current || !text.trim()) return;
    const controller = new AbortController();
    pending.current = controller;
    setLoading(true);
    setError(null);
    setResult(null);
    setSubmitted(text.trim());
    try {
      const response = await service.query({ patient_id: patientId, question: text.trim() }, controller.signal);
      if (!controller.signal.aborted) setResult(response);
    } catch (reason) {
      if (!controller.signal.aborted) setError(reason instanceof LibrarianError
        ? reason : new LibrarianError("The librarian request failed. Try again.", true));
    } finally {
      if (!controller.signal.aborted) {
        pending.current = null;
        setLoading(false);
      }
    }
  }

  return (
    <section className="librarian-panel" aria-labelledby={`${id}-heading`}>
      <div className="librarian-heading">
        <div><span className="eyebrow">Staff assistance</span><h2 id={`${id}-heading`}>AI Librarian</h2></div>
        <span className="badge">Alpha</span>
      </div>
      <p>Ask about recorded prescriptions and shipments for <strong>{patientName}</strong> ({patientId}). Answers use retrieved evidence and may require pharmacist review.</p>
      {!service ? <p className="librarian-notice" role="status">AI questions require backend API mode. The standalone fixture dashboard does not generate AI answers.</p> : (
        <form onSubmit={event => { event.preventDefault(); void ask(question); }}>
          <label htmlFor={`${id}-question`}>Question for the librarian</label>
          <textarea id={`${id}-question`} value={question} maxLength={2000} rows={3}
            disabled={loading} required aria-describedby={`${id}-hint`}
            placeholder="What next fill date is recorded?"
            onChange={event => setQuestion(event.target.value)} />
          <div className="librarian-actions"><small id={`${id}-hint`}>Fictional records only · {question.length}/2,000 characters</small>
            <button type="submit" disabled={loading || !question.trim()}>{loading ? "Asking…" : "Ask librarian"}</button></div>
        </form>
      )}
      {loading && <p role="status">Checking retrieved information for {patientName}…</p>}
      {error && <div className="librarian-notice" role="alert">
        <p>{error.message}</p>
        {error.requestId && <p className="librarian-meta">Request reference: {error.requestId}</p>}
        {error.retryable && <button onClick={() => void ask(submitted)}>Retry question</button>}
      </div>}
      {result && <div className="librarian-result">
        <p role="status" className="librarian-status">{result.status === "answered" ? "Answer available" : result.status === "conflicting_evidence" ? "Conflicting evidence" : "Insufficient evidence"}</p>
        <p className="librarian-meta">Your question: {submitted}</p>
        {result.pharmacist_review_required && <div className="librarian-notice" role="alert">
          <h3>Pharmacist review required</h3>
          <ul>{result.review_reasons.map((reason, index) => <li key={index}>{reason}</li>)}</ul>
        </div>}
        <h3>Answer</h3><p className="librarian-answer">{result.answer}</p>
        {result.missing_information.length > 0 && <><h3>Missing information</h3><ul>{result.missing_information.map((text, index) => <li key={index}>{text}</li>)}</ul></>}
        {result.claims.length > 0 && <><h3>Statements and sources</h3><ul>{result.claims.map((claim, index) => <li key={index}>
          {claim.text} {claim.source_ids.map(sourceId => <a className="librarian-citation" key={sourceId} href={`#${id}-${sourceId}`}>[{sourceId}]</a>)}
        </li>)}</ul></>}
        <h3>Supporting sources</h3>
        {result.sources.length === 0 ? <p>No supporting sources returned.</p> : <ul className="librarian-sources">{result.sources.map(source => <li id={`${id}-${source.id}`} key={source.id} tabIndex={-1}>
          <strong>{source.title}</strong><span className="librarian-meta">{source.id} · {source.kind === "simulated_record" ? "Simulated record" : "Synthetic reference"}{source.record_id ? ` · ${source.record_id}` : ""}</span>
          <p>{source.excerpt}</p><span className="librarian-meta">{source.locator} · Retrieved {timestamp(source.retrieved_at)}</span>
        </li>)}</ul>}
        <h3>Limitations</h3><ul>{result.limitations.map((text, index) => <li key={index}>{text}</li>)}</ul>
        <p className="librarian-meta">Generated {timestamp(result.generated_at)} · Request {result.request_id}</p>
      </div>}
      <p className="librarian-disclaimer">Informational assistance for staff using fictional data. This tool does not change records or replace pharmacist judgment.</p>
    </section>
  );
}
