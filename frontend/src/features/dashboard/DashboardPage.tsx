import "./styles.css";
import type { TurnRecord } from "../../shared/contracts/agent";
import { PageHeader } from "../../shared/components/PageHeader";
import { formatCount, formatDuration } from "../../shared/utils/format";
import { summarize } from "./model/summarize";

export function DashboardPage({ turns }: { turns: TurnRecord[] }) {
  const summary = summarize(turns);
  const items = [
    ["Recorded turns", String(summary.count)], ["Successful turns", String(summary.success)],
    ["Failed turns", String(summary.errors)], ["Success rate", summary.successRate == null ? "Unavailable" : summary.successRate + "%"],
    ["Average latency", formatDuration(summary.averageDuration)],
  ];
  return <section className="page">
    <PageHeader title="Dashboard" description="Metrics derived from the retained conversation turns. Service-level monitoring is unavailable." />
    <div className="dashboard-grid">{items.map(([label, value]) => <section key={label} className="panel dashboard-card"><h2>{label}</h2><strong>{value}</strong></section>)}</div>
    <div className="panel"><h2>Execution counters</h2><p className="muted">Totals are unavailable when any contributing turn lacks the counter. Missing values are never treated as zero.</p>
      <dl className="metrics-grid">{summary.counters.map(({ counter, total }) => <div key={counter} className="metric"><dt>{counter.replaceAll("_", " ")}</dt><dd>{formatCount(total)}</dd></div>)}</dl></div>
    <div className="panel"><h2>Service health</h2><div className="service-list">
      <div><strong>React console</strong><span>Browser running</span></div><div><strong>Python agent</strong><span>Not connected</span></div>
      <div><strong>Go API</strong><span>Not connected</span></div><div><strong>Gemini</strong><span>Not connected</span></div></div>
      <p className="subtle-note">No health probes or cost estimates are performed.</p></div>
  </section>;
}
