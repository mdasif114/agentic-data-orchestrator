export interface Span {
  trace_id: string;
  span_id: string;
  parent_span_id: string | null;
  session_id: string;
  message_id: string;
  operation: string;
  service: string;
  started_at: string;
  duration_ms: number | null;
  status: string;
  level: string;
  attributes: Record<string, unknown>;
}
export interface Trace {
  truncated?: boolean;
  trace_id: string;
  spans: Span[];
}
export interface LogRecord {
  service: string;
  operation: string;
  trace_id: string | null;
  level: string;
  started_at: string;
  duration_ms: number | null;
  status?: string;
  route?: string;
}
export interface LogPage {
  total: number;
  items: LogRecord[];
}
export interface Metrics {
  scope: string;
  count: number;
  success: number;
  errors: number;
  active: number;
  success_rate: number | null;
  p50_ms: number | null;
  p95_ms: number | null;
  model_calls: number;
  tool_calls: number;
  tool_errors: number;
  usage: {
    input_tokens: number | null;
    thinking_tokens: number | null;
    output_tokens: number | null;
  };
  cost: null;
  models: Record<string, number>;
  samples: {
    trace_id: string;
    started_at: string;
    duration_ms: number;
    status: string;
  }[];
}
export interface ServiceHealth {
  checked_at: string;
  agent: string;
  backend: string;
  gemini: string;
  cost: null;
}
