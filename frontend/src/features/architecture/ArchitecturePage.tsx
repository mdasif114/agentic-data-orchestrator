import "./styles.css";
import { ArrowDown, Bot, Database, Globe, Server, Workflow } from "lucide-react";
import { PageHeader } from "../../shared/components/PageHeader";

const nodes = [
  { title: "React Developer Console", detail: "Browser UI · port 3000 · REST client", icon: Workflow },
  { title: "Python FastAPI", detail: "Session and turn boundary · port 8000", icon: Server },
  { title: "Shared agent service", detail: "Conversation state, bounded tool execution, validation", icon: Bot },
  { title: "Go backend", detail: "Deterministic weather and currency APIs · port 8080", icon: Database },
  { title: "External data providers", detail: "Open-Meteo and Frankfurter", icon: Globe },
];

export function ArchitecturePage() {
  return <section className="page">
    <PageHeader title="Architecture" description="Understand the system boundaries before exploring live execution paths." />
    <div className="panel"><div className="panel-heading"><h2>System design</h2><span className="pill">Static topology</span></div>
      <p className="muted">Design reference only. The arrows describe intended data flow, not a recorded execution.</p>
      <div className="architecture-stack">{nodes.map(({ title, detail, icon: Icon }, index) => (
        <div key={title} className="architecture-step">
          {index > 0 && <ArrowDown className="flow-arrow" aria-hidden="true" size={20} />}
          <div className="flow-node"><Icon size={24} aria-hidden="true" /><div><strong>{title}</strong><small>{detail}</small></div></div>
          {index === 2 && <div className="architecture-branch"><Bot size={20} aria-hidden="true" /><div><strong>Gemini API</strong><small>Model requests and responses ↔ agent service. Tools are optional.</small></div></div>}
        </div>
      ))}</div>
    </div>
    <div className="panel"><h2>Future execution graphs</h2><p className="muted">When span instrumentation is implemented, the Execution Explorer will show actual model calls, selected tools, backend requests and provider operations. A general chat turn may never reach the Go backend.</p></div>
  </section>;
}
