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
    typeof v.duration_ms === "number" &&
    Number.isFinite(v.duration_ms) &&
    v.duration_ms >= 0 &&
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
