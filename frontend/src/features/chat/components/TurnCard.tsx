import { Bot, Route, ScrollText, UserRound } from "lucide-react";
import { Link } from "react-router";
import Markdown from "react-markdown";
import type { TurnRecord } from "../../../shared/contracts/agent";
import { Status } from "../../../shared/components/Status";
import { TurnMetrics } from "../../../shared/components/TurnMetrics";
import { formatTime, shortId } from "../../../shared/utils/format";
import { traceLink } from "../../../shared/utils/traceLinks";

export function TurnCard({ turn }: { turn: TurnRecord }) {
  return <article className="turn-card" aria-label="Conversation turn">
    <div className="user-turn">
      <div className="message-label"><UserRound size={15} aria-hidden="true" /> You <time>{formatTime(turn.started_at)}</time></div>
      <p className="user-message">{turn.prompt}</p>
      <div className="turn-actions">
        <Link className="text-button" to={traceLink(turn.message_id, "flow")}><Route size={15} aria-hidden="true" /> Flow</Link>
        <Link className="text-button" to={traceLink(turn.message_id, "logs")}><ScrollText size={15} aria-hidden="true" /> Logs</Link>
      </div>
    </div>
    <div className="agent-turn">
      <div className="agent-avatar"><Bot size={20} aria-hidden="true" /></div>
      <div className="agent-content">
        <div className="message-label">Orchestrator <Status state={turn.status} /></div>
        {turn.status === "success"
          ? <div className="markdown"><Markdown skipHtml>{turn.message ?? "No response recorded."}</Markdown></div>
          : <div className="error-panel" role="alert"><strong>{turn.error?.code ?? "ERROR"}</strong><p>{turn.error?.message ?? "No error details recorded."}</p></div>}
        <details className="turn-details" open>
          <summary>Execution metrics <code>{shortId(turn.trace_id)}</code></summary>
          <TurnMetrics metadata={turn.metadata} duration={turn.duration_ms} />
          <div className="model-line">Model: <code>{turn.metadata?.model ?? "Unavailable"}</code></div>
        </details>
      </div>
    </div>
  </article>;
}
