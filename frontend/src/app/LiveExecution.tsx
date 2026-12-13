import { useState } from "react";
import type { Span } from "../shared/telemetry/contracts";
import { ExecutionGraph } from "../shared/telemetry/ExecutionGraph";
import { SpanInspector } from "../shared/telemetry/SpanInspector";
export function LiveExecution({ spans, gap }: { spans: Span[]; gap: boolean }) {
  const [selectedId, setSelected] = useState("");
  const selected = spans.find((s) => s.span_id === selectedId);
  return (
    <details className="panel page" open>
      <summary>Live execution</summary>
      <p role="status">
        {spans.length
          ? "Receiving actual operation events"
          : "Waiting for execution identity…"}
      </p>
      {gap && (
        <p role="alert">
          Some live events are unavailable. Inspect the retained trace after
          completion.
        </p>
      )}
      <p className="muted">
        The server continues if this connection closes. Check history before
        resubmitting.
      </p>
      {spans[0] && <code>Trace {spans[0].trace_id}</code>}
      <ExecutionGraph spans={spans} onSelect={(s) => setSelected(s.span_id)} />
      <SpanInspector span={selected} />
    </details>
  );
}
