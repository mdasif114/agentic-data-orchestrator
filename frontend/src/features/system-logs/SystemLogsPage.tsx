import "./styles.css";
import { useState } from "react";
import { Link } from "react-router";
import type { TurnRecord } from "../../shared/contracts/agent";
import { PageHeader } from "../../shared/components/PageHeader";
import { Status } from "../../shared/components/Status";
import { EmptyState } from "../../shared/components/EmptyState";
import { formatTime, formatDuration, shortId } from "../../shared/utils/format";
import { traceLink } from "../../shared/utils/traceLinks";

export function SystemLogsPage({ turns }: { turns: TurnRecord[] }) {
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const results = [...turns].sort((a, b) => Date.parse(b.started_at) - Date.parse(a.started_at))
    .filter((turn) => (status === "all" || turn.status === status) &&
      [turn.prompt, turn.trace_id, turn.error?.code ?? ""].join(" ").toLowerCase().includes(query.trim().toLowerCase()));
  return <section className="page">
    <PageHeader title="System Logs" description="Explore recorded turn outcomes. Centralised application logs are not connected." />
    <div className="panel"><div className="panel-heading"><h2>Turn records</h2><span className="pill">{results.length} records</span></div>
      <div className="filters">
        <label>Search records<input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Prompt, trace ID or error code" /></label>
        <label>Outcome<select value={status} onChange={(event) => setStatus(event.target.value)}><option value="all">All outcomes</option><option value="success">Success</option><option value="error">Error</option></select></label>
      </div>
      {results.length ? <div className="table-scroll"><table><thead><tr><th>Time</th><th>Outcome</th><th>Prompt / trace</th><th>Duration</th><th>Details</th></tr></thead>
        <tbody>{results.map((turn) => <tr key={turn.message_id}><td>{formatTime(turn.started_at)}</td><td><Status state={turn.status} /></td>
          <td>{turn.prompt}<br /><code>{shortId(turn.trace_id)}…</code></td><td>{formatDuration(turn.duration_ms)}</td>
          <td><Link className="text-button" to={traceLink(turn.message_id, "logs")}>Inspect</Link></td></tr>)}</tbody></table></div>
        : <EmptyState title="No matching records" description="Try a different search or outcome filter." />}
    </div>
    <p className="subtle-note">These are turn summaries, not Python, Go or Gemini logs. No stack traces, credentials or provider payloads are available.</p>
  </section>;
}
