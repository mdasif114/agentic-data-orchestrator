/** Mirrors agent/app/contracts.py and agent/app/turn.py. No transport logic. */
export interface TraceContext {
  session_id: string;
  message_id: string;
  trace_id: string;
}

export interface ToolSummary {
  name: string;
  status: "success" | "error" | "rejected";
}

export interface TurnMetadata {
  model: string;
  duration_ms: number;
  input_tokens: number | null;
  thinking_tokens: number | null;
  output_tokens: number | null;
  model_calls: number;
  tool_calls: number;
  tool_budget: number;
  tools: ToolSummary[];
}

export interface ErrorResponse {
  code: string;
  message: string;
  session_id: string | null;
  message_id: string | null;
  trace_id: string | null;
}

export interface ChatRequest {
  session_id?: string | null;
  message: string;
}

export interface ChatResponse extends TraceContext {
  message: string;
  metadata: TurnMetadata;
}

export interface TurnRecord extends TraceContext {
  prompt: string;
  message: string | null;
  status: "success" | "error";
  started_at: string;
  duration_ms: number;
  metadata: TurnMetadata | null;
  error: ErrorResponse | null;
}

export interface SessionSummary {
  session_id: string;
  created_at: string;
  updated_at: string;
}

export interface SessionDetail extends SessionSummary {
  turns: TurnRecord[];
}

/** Client-owned view model, not an additional field on the REST API. */
export interface Conversation extends SessionDetail {
  title: string;
}
