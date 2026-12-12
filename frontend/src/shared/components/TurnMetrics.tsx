import type { TurnMetadata } from "../contracts/agent";
import { formatCount, formatDuration } from "../utils/format";

export function TurnMetrics({ metadata, duration }: {
  metadata: TurnMetadata | null; duration: number;
}) {
  const metrics = [
    ["Latency", formatDuration(duration)],
    ["Model calls", formatCount(metadata?.model_calls)],
    ["Tool calls", metadata ? metadata.tool_calls + " / " + metadata.tool_budget : "Unavailable"],
    ["Input tokens", formatCount(metadata?.input_tokens)],
    ["Thinking tokens", formatCount(metadata?.thinking_tokens)],
    ["Output tokens", formatCount(metadata?.output_tokens)],
  ];
  return <dl className="metrics-grid">{metrics.map(([label, value]) => (
    <div className="metric" key={label}><dt>{label}</dt><dd>{value}</dd></div>
  ))}</dl>;
}
