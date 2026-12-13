import { readDiagnostics } from "../api/client";
import type { Trace, Span, LogPage, LogRecord } from "./contracts";
const obj = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null;
export function isSpan(v: unknown): v is Span {
  return (
    obj(v) &&
    [
      "trace_id",
      "span_id",
      "session_id",
      "message_id",
      "operation",
      "service",
      "started_at",
      "status",
      "level",
    ].every((k) => typeof v[k] === "string") &&
    (v.parent_span_id === null || typeof v.parent_span_id === "string") &&
    (v.duration_ms === null ||
      (typeof v.duration_ms === "number" &&
        Number.isFinite(v.duration_ms) &&
        v.duration_ms >= 0)) &&
    obj(v.attributes)
  );
}
export async function loadTrace(id: string): Promise<Trace> {
  const data = await readDiagnostics("/api/traces/" + encodeURIComponent(id));
  if (
    !obj(data) ||
    data.trace_id !== id ||
    !Array.isArray(data.spans) ||
    !data.spans.every(isSpan)
  )
    throw new Error("Trace unavailable or invalid.");
  return data as unknown as Trace;
}
export async function loadLogs(params: URLSearchParams): Promise<LogPage> {
  const data = await readDiagnostics("/api/logs?" + params.toString());
  if (
    !obj(data) ||
    typeof data.total !== "number" ||
    !Array.isArray(data.items) ||
    !data.items.every(
      (v: unknown): v is LogRecord =>
        obj(v) &&
        typeof v.service === "string" &&
        typeof v.operation === "string" &&
        typeof v.started_at === "string" &&
        typeof v.duration_ms === "number" &&
        typeof v.level === "string",
    )
  )
    throw new Error("Logs unavailable or invalid.");
  return data as unknown as LogPage;
}

export async function loadMetrics(): Promise<import("./contracts").Metrics> {
  const data = await readDiagnostics("/api/metrics");
  const count = (v: unknown) =>
    typeof v === "number" && Number.isFinite(v) && v >= 0;
  if (
    !obj(data) ||
    typeof data.scope !== "string" ||
    ![
      "count",
      "success",
      "errors",
      "active",
      "model_calls",
      "tool_calls",
      "tool_errors",
    ].every((k) => count(data[k])) ||
    !["success_rate", "p50_ms", "p95_ms"].every(
      (k) => data[k] === null || count(data[k]),
    ) ||
    !obj(data.usage) ||
    !["input_tokens", "thinking_tokens", "output_tokens"].every(
      (k) =>
        data.usage &&
        obj(data.usage) &&
        (data.usage[k] === null || count(data.usage[k])),
    ) ||
    data.cost !== null ||
    !obj(data.models) ||
    !Object.values(data.models).every(count) ||
    !Array.isArray(data.samples) ||
    !data.samples.every(
      (s) =>
        obj(s) &&
        typeof s.trace_id === "string" &&
        typeof s.started_at === "string" &&
        count(s.duration_ms) &&
        typeof s.status === "string",
    )
  )
    throw new Error("Measured metrics unavailable or invalid.");
  return data as unknown as import("./contracts").Metrics;
}
export async function loadHealth(): Promise<
  import("./contracts").ServiceHealth
> {
  const data = await readDiagnostics("/api/services/health");
  if (
    !obj(data) ||
    !["checked_at", "agent", "backend", "gemini"].every(
      (k) => typeof data[k] === "string",
    ) ||
    data.cost !== null
  )
    throw new Error("Health unavailable.");
  return data as unknown as import("./contracts").ServiceHealth;
}
