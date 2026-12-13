import { ArrowDown, Bot, Route, Wrench } from "lucide-react";
import type { TurnRecord } from "../../../shared/contracts/agent";
import { Status } from "../../../shared/components/Status";

export function FlowSummary({ turn }: { turn: TurnRecord }) {
  const metadata = turn.metadata;
  return <section className="panel flow-panel">
    <h2>Recorded operation summary</h2>
    <p className="muted">Reported counters and tool outcomes, not a reconstructed trace. Exact timing, call order between model and tools, HTTP paths and provider spans are unavailable.</p>
    <div className="flow-node"><Route size={23} aria-hidden="true" /><div><strong>API turn</strong><small>Session and trace identity</small></div><Status state={turn.status} /></div>
    <ArrowDown className="flow-arrow" aria-hidden="true" size={20} />
    <div className="flow-node"><Bot size={23} aria-hidden="true" /><div><strong>Model execution</strong><small>{metadata ? metadata.model_calls + " reported model calls" : "No model metrics recorded"}</small></div></div>
    <ArrowDown className="flow-arrow" aria-hidden="true" size={20} />
    <div className="flow-node"><Wrench size={23} aria-hidden="true" /><div><strong>Tool outcomes</strong><small>{metadata ? metadata.tool_calls + " accepted / " + metadata.tool_budget + " budget" : "Unavailable"}</small></div></div>
    {metadata && (metadata.tools.length
      ? <ul className="tool-list">{metadata.tools.map((tool, index) => <li key={index}><code>{tool.name}</code><Status state={tool.status} /></li>)}</ul>
      : <p className="subtle-note">No tool requests recorded for this turn.</p>)}
    <p className="subtle-note">This grouping is not a chronological execution graph. Go and external provider details require later instrumentation.</p>
  </section>;
}
