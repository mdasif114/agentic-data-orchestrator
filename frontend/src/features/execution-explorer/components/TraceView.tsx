import { useState } from "react";
import { ExecutionGraph } from "../../../shared/telemetry/ExecutionGraph";
import { SpanInspector } from "../../../shared/telemetry/SpanInspector";
import { useTrace } from "../../../shared/telemetry/useTrace";
import { LogTable } from "../../../shared/telemetry/LogTable";
import type { Span } from "../../../shared/telemetry/contracts";
export function TraceView({ traceId, tab }: { traceId: string; tab: string }) {
  const { data, error, loading } = useTrace(traceId);
  const [selected, setSelected] = useState<Span>();
  if (loading) return <p role="status">Loading recorded execution…</p>;
  if (error) return <p role="alert">{error}</p>;
  const spans = data?.spans ?? [];
  return (
    <>
      {data?.truncated && <p role="alert">Trace retention limit reached; some operations are unavailable.</p>}
      {tab === "flow" && (
        <>
          <ExecutionGraph spans={spans} onSelect={setSelected} />
          <section className="panel">
            <h2>Execution timeline</h2>
            <p className="muted">
              Wall-clock start and measured duration. Nested durations overlap;
              provider measurements end at headers.
            </p>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Start</th>
                    <th>Operation</th>
                    <th>Status</th>
                    <th>Duration</th>
                  </tr>
                </thead>
                <tbody>
                  {[...spans]
                    .sort((a, b) => a.started_at.localeCompare(b.started_at))
                    .map((s) => (
                      <tr key={s.span_id}>
                        <td>{s.started_at}</td>
                        <td>
                          <button
                            className="text-button"
                            onClick={() => setSelected(s)}
                          >
                            {s.service} · {s.operation}
                          </button>
                        </td>
                        <td>{s.status}</td>
                        <td>{s.duration_ms === null ? "Running" : s.duration_ms.toFixed(2)+" ms"}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </section>
          <SpanInspector span={selected} />
        </>
      )}
      {tab === "logs" && (
        <section className="panel">
          <h2>Execution logs</h2>
          <LogTable items={spans} />
        </section>
      )}
      {tab === "json" && (
        <section className="panel">
          <h2>Redacted trace JSON</h2>
          <pre className="json-view">{JSON.stringify(data, null, 2)}</pre>
          <a
            className="secondary-button"
            download={`trace-${traceId}.json`}
            href={
              "data:application/json;charset=utf-8," +
              encodeURIComponent(JSON.stringify(data, null, 2))
            }
          >
            Export trace
          </a>
        </section>
      )}
    </>
  );
}
