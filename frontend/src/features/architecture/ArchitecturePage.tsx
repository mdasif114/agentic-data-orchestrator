import { useState } from "react";
import type { TurnRecord } from "../../shared/contracts/agent";
import { PageHeader } from "../../shared/components/PageHeader";
import { ExecutionGraph } from "../../shared/telemetry/ExecutionGraph";
import { SpanInspector } from "../../shared/telemetry/SpanInspector";
import { useTrace } from "../../shared/telemetry/useTrace";
import type { Span } from "../../shared/telemetry/contracts";
function Recorded({ id }: { id?: string }) {
  const { data, error, loading } = useTrace(id);
  const [selected, setSelected] = useState<Span>();
  return (
    <>
      {loading && <p role="status">Loading…</p>}
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <ExecutionGraph spans={data.spans} onSelect={setSelected} />
          <SpanInspector span={selected} />
        </>
      )}
    </>
  );
}
export function ArchitecturePage({ turns }: { turns: TurnRecord[] }) {
  const [chosen, setChosen] = useState("");
  const id = turns.some(t => t.trace_id === chosen) ? chosen : turns[0]?.trace_id;
  return (
    <section className="page">
      <PageHeader
        title="Architecture"
        description="Recorded operation hierarchy. Only executed and instrumented operations appear."
      />
      <div className="panel">
        <label>
          Execution
          <select value={id ?? ""} onChange={(e) => setChosen(e.target.value)}>
            {!turns.length && <option value="">No recorded turns</option>}
            {turns.map((t) => (
              <option key={t.trace_id} value={t.trace_id}>
                {t.prompt} · {t.status}
              </option>
            ))}
          </select>
        </label>
      </div>
      <Recorded key={id} id={id} />
      <details className="panel">
        <summary>System boundaries (design reference)</summary>
        <p>
          Browser → FastAPI → shared agent service ↔ Gemini. Approved Python
          tools call Go; Go calls Open-Meteo or Frankfurter. This reference is
          not an execution path.
        </p>
      </details>
    </section>
  );
}
