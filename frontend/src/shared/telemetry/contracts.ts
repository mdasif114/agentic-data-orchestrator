export interface Span {
  trace_id: string;
  span_id: string;
  parent_span_id: string | null;
  session_id: string;
  message_id: string;
  operation: string;
  service: string;
  started_at: string;
  duration_ms: number;
  status: string;
  level: string;
  attributes: Record<string, unknown>;
}
export interface Trace {
  trace_id: string;
  spans: Span[];
}
export interface LogRecord {
  service: string;
  operation: string;
  trace_id: string | null;
  level: string;
  started_at: string;
  duration_ms: number;
  status?: string;
  route?: string;
}
export interface LogPage {
  total: number;
  items: LogRecord[];
}
