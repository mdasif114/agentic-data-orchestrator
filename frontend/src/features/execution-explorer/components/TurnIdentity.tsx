import type { TurnRecord } from "../../../shared/contracts/agent";
import { Status } from "../../../shared/components/Status";
import { formatTime } from "../../../shared/utils/format";

export function TurnIdentity({ turn }: { turn: TurnRecord }) {
  const ids = [
    ["Session ID", turn.session_id],
    ["Message ID", turn.message_id],
    ["Trace ID", turn.trace_id],
  ];
  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Turn identity</h2>
        <Status state={turn.status} />
      </div>
      <p className="prompt-preview">{turn.prompt}</p>
      <dl className="identity-list">
        {ids.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>
              <code>{value}</code>
            </dd>
          </div>
        ))}
        <div>
          <dt>Started at</dt>
          <dd>{formatTime(turn.started_at)}</dd>
        </div>
      </dl>
    </section>
  );
}
