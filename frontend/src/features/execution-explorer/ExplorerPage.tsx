import "./styles.css";
import { ArrowLeft } from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router";
import type { TurnRecord } from "../../shared/contracts/agent";
import { EmptyState } from "../../shared/components/EmptyState";
import { PageHeader } from "../../shared/components/PageHeader";
import { TurnMetrics } from "../../shared/components/TurnMetrics";
import { inspectorTab, traceLink } from "../../shared/utils/traceLinks";
import type { InspectorTab } from "../../shared/utils/traceLinks";
import { formatDuration } from "../../shared/utils/format";
import { FlowSummary } from "./components/FlowSummary";
import { TurnIdentity } from "./components/TurnIdentity";

const tabs: { value: InspectorTab; label: string }[] = [
  { value: "overview", label: "Overview" }, { value: "flow", label: "Flow" },
  { value: "logs", label: "Logs" }, { value: "json", label: "JSON" },
];

export function ExplorerPage({ turns, messageId }: { turns: TurnRecord[]; messageId?: string }) {
  const [params] = useSearchParams();
  const tab = inspectorTab(params.get("tab"));
  const navigate = useNavigate();
  const selected = messageId ? turns.find((turn) => turn.message_id === messageId) : turns[0];
  return <section className="page">
    <PageHeader title="Execution Explorer" description="Inspect the identifiers, outcome and available metrics for a single recorded turn."
      actions={selected && <Link className="secondary-button" to={"/chat/" + selected.session_id}><ArrowLeft size={16} aria-hidden="true" /> Back to chat</Link>} />
    <div className="panel selector-panel">
      <label htmlFor="inspect-turn">Select a conversation turn</label>
      <select id="inspect-turn" value={selected?.message_id ?? ""} onChange={(event) => navigate(traceLink(event.target.value, tab))}>
        {!selected && <option value="" disabled>Choose an available turn</option>}
        {turns.map((turn) => <option key={turn.message_id} value={turn.message_id}>{turn.prompt} ({turn.status}) · {turn.message_id.slice(-6)}</option>)}
      </select>
    </div>
    {!selected ? <EmptyState title="Turn not found" description="Choose an recorded turn from an active session." /> : <>
      <nav className="tabs" aria-label="Execution details">{tabs.map((item) => <Link key={item.value}
        to={traceLink(selected.message_id, item.value)} aria-current={tab === item.value ? "page" : undefined}
        className={tab === item.value ? "tab active" : "tab"}>{item.label}</Link>)}</nav>
      <TurnIdentity turn={selected} />
      {tab === "overview" && <section className="panel"><h2>Execution metrics</h2><TurnMetrics metadata={selected.metadata} duration={selected.duration_ms} />
        {selected.error && <div className="error-panel"><strong>{selected.error.code}</strong><p>{selected.error.message}</p></div>}</section>}
      {tab === "flow" && <FlowSummary turn={selected} />}
      {tab === "logs" && <section className="panel"><h2>Turn outcome</h2>
        <p className="muted">Only the turn summary is available. Application logs, timestamps per operation and provider payloads are not collected yet.</p>
        <dl className="identity-list"><div><dt>Outcome</dt><dd>{selected.status}</dd></div><div><dt>Duration</dt><dd>{formatDuration(selected.duration_ms)}</dd></div>
          {selected.error && <div><dt>Safe error</dt><dd>{selected.error.code}: {selected.error.message}</dd></div>}</dl></section>}
      {tab === "json" && <section className="panel"><h2>Turn JSON</h2><pre className="json-view">{JSON.stringify({ ...selected, prompt: "[redacted in inspector]", message: "[redacted in inspector]" }, null, 2)}</pre></section>}
    </>}
  </section>;
}
