import type { Span } from "./contracts";
export function SpanInspector({ span }: { span?: Span }) {
  return (
    <section className="panel">
      <h2>Operation inspector</h2>
      {span ? (
        <>
          <p>
            {span.service} · {span.operation} · {span.status}
          </p>
          <p className="muted">
            {span.started_at} ·{" "}
            {span.duration_ms === null
              ? "Duration unavailable (running)"
              : span.duration_ms.toFixed(2) + " ms"}{" "}
            · span {span.span_id}
          </p>
          <p className="muted">
            Allowlisted request/response fields only. Prompts, provider
            reasoning and credentials are excluded.
          </p>
          {!("request" in span.attributes) && (
            <p className="muted">Request payload: excluded or unavailable.</p>
          )}
          {!("response" in span.attributes) && (
            <p className="muted">Response payload: excluded or unavailable.</p>
          )}
          {!("code_location" in span.attributes) && (
            <p className="muted">
              Code location: unavailable for this operation.
            </p>
          )}
          <pre className="json-view">
            {JSON.stringify(span.attributes, null, 2)}
          </pre>
        </>
      ) : (
        <p className="muted">
          Select a graph node or timeline operation to inspect its recorded
          data.
        </p>
      )}
    </section>
  );
}
