import type {
  ChatResponse,
  ErrorResponse,
  SessionDetail,
  SessionSummary,
  TurnRecord,
} from "../contracts/agent";

export class ApiError extends Error {
  constructor(
    public readonly detail: ErrorResponse,
    public readonly status: number,
  ) {
    super(detail.message);
  }
}
const object = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null;
const ids = (v: Record<string, unknown>) =>
  ["session_id", "message_id", "trace_id"].every(
    (k) => typeof v[k] === "string",
  );
function isTurn(v: unknown): v is TurnRecord {
  return (
    object(v) &&
    ids(v) &&
    typeof v.prompt === "string" &&
    typeof v.started_at === "string" &&
    typeof v.duration_ms === "number" &&
    (v.status === "success" || v.status === "error") &&
    (v.message === null || typeof v.message === "string") &&
    (v.metadata === null || isMetadata(v.metadata))
  );
}
function isMetadata(v: unknown): boolean {
  return (
    object(v) &&
    typeof v.model === "string" &&
    ["duration_ms", "model_calls", "tool_calls", "tool_budget"].every(
      (k) => typeof v[k] === "number" && Number(v[k]) >= 0,
    ) &&
    ["input_tokens", "thinking_tokens", "output_tokens"].every(
      (k) => v[k] === null || (typeof v[k] === "number" && Number(v[k]) >= 0),
    ) &&
    Array.isArray(v.tools) &&
    v.tools.every(
      (t) =>
        object(t) &&
        typeof t.name === "string" &&
        ["success", "error", "rejected"].includes(String(t.status)),
    )
  );
}
const summary = (v: unknown): v is SessionSummary =>
  object(v) &&
  typeof v.session_id === "string" &&
  typeof v.created_at === "string" &&
  typeof v.updated_at === "string";
export const sessionDetail = (v: unknown): v is SessionDetail =>
  summary(v) && object(v) && Array.isArray(v.turns) && v.turns.every(isTurn);

async function request(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<unknown> {
  const requestId = crypto.randomUUID();
  const start = performance.now();
  console.info(
    JSON.stringify({
      service: "frontend",
      operation: "http.start",
      request_id: requestId,
      method,
      route: path.split("?")[0],
    }),
  );
  for (let attempt = 0; ; attempt++) {
    try {
      const response = await fetch(path, {
        method,
        headers: {
          "X-Request-ID": requestId,
          ...(body === undefined ? {} : { "Content-Type": "application/json" }),
        },
        body: body === undefined ? undefined : JSON.stringify(body),
        signal: AbortSignal.timeout(method === "POST" ? 100_000 : 10_000),
      });
      console.info(
        JSON.stringify({
          service: "frontend",
          operation: "http.complete",
          request_id: requestId,
          trace_id: response.headers.get("X-Trace-ID"),
          status_code: response.status,
          duration_ms: performance.now() - start,
        }),
      );
      if (response.status === 204) return null;
      const data: unknown = await response.json();
      if (!response.ok) {
        const detail: ErrorResponse = {
          code:
            object(data) && typeof data.code === "string"
              ? data.code
              : "REQUEST_FAILED",
          message:
            "Request failed. Check the service and conversation history before trying again.",
          session_id:
            object(data) && typeof data.session_id === "string"
              ? data.session_id
              : null,
          message_id:
            object(data) && typeof data.message_id === "string"
              ? data.message_id
              : null,
          trace_id:
            object(data) && typeof data.trace_id === "string"
              ? data.trace_id
              : null,
        };
        throw new ApiError(detail, response.status);
      }
      return data;
    } catch (error) {
      console.info(
        JSON.stringify({
          service: "frontend",
          operation: "http.failure",
          request_id: requestId,
          attempt,
          duration_ms: performance.now() - start,
        }),
      );
      if (method === "GET" && attempt === 0 && !(error instanceof ApiError))
        continue;
      if (error instanceof ApiError) throw error;
      throw new Error(
        method === "POST"
          ? "Connection lost or timed out. The turn may have completed. Refresh history before resubmitting."
          : "Unable to read the agent service.",
      );
    }
  }
}
export const api = {
  async sessions(): Promise<SessionSummary[]> {
    const data = await request("/api/sessions");
    if (!Array.isArray(data) || !data.every(summary))
      throw new Error("Invalid session response.");
    return data;
  },
  async detail(id: string): Promise<SessionDetail> {
    const data = await request("/api/sessions/" + encodeURIComponent(id));
    if (!sessionDetail(data)) throw new Error("Invalid conversation response.");
    return data;
  },
  async chat(
    message: string,
    session_id?: string,
    onEvent?: (event: unknown) => void,
  ): Promise<ChatResponse> {
    if (onEvent) return streamChat(message, session_id, onEvent);
    const data = await request("/api/chat", "POST", {
      message,
      session_id: session_id ?? null,
    });
    if (
      !object(data) ||
      !ids(data) ||
      typeof data.message !== "string" ||
      !isMetadata(data.metadata)
    )
      throw new Error(
        "Invalid chat response. Refresh history before resubmitting.",
      );
    return data as unknown as ChatResponse;
  },
  async delete(id: string) {
    await request("/api/sessions/" + encodeURIComponent(id), "DELETE");
  },
};

/** Read-only diagnostics use the same bounded transport policy as sessions. */
export async function readDiagnostics(path: string): Promise<unknown> {
  return request(path);
}

export function parseEventFrame(frame: string): unknown | undefined {
  const data = frame
    .split("\n")
    .filter((line) => line.startsWith("data: "))
    .map((line) => line.slice(6))
    .join("\n");
  return data ? JSON.parse(data) : undefined;
}

async function streamChat(
  message: string,
  session_id: string | undefined,
  onEvent: (event: unknown) => void,
): Promise<ChatResponse> {
  const requestId = crypto.randomUUID();
  console.info(
    JSON.stringify({
      service: "frontend",
      operation: "chat.submit",
      request_id: requestId,
    }),
  );
  let response: Response;
  try {
    response = await fetch("/api/chat/events", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Request-ID": requestId,
      },
      body: JSON.stringify({ message, session_id: session_id ?? null }),
      signal: AbortSignal.timeout(180_000),
    });
    if (!response.ok || !response.body)
      throw new Error(
        "Unable to start live execution. Refresh history before resubmitting.",
      );
  } catch {
    console.info(
      JSON.stringify({
        service: "frontend",
        operation: "chat.failure",
        request_id: requestId,
      }),
    );
    throw new Error(
      "Unable to start live execution. Refresh history before resubmitting.",
    );
  }
  if (!response.body) throw new Error("Live execution unavailable.");
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const chunk = await reader.read();
      if (chunk.done)
        throw new Error(
          "Execution connection closed before the result. Refresh history before resubmitting.",
        );
      buffer += decoder.decode(chunk.value, { stream: true });
      if (buffer.length > 1_000_000)
        throw new Error("Execution event limit exceeded. Refresh history.");
      let boundary: number;
      while ((boundary = buffer.indexOf("\n\n")) >= 0) {
        const frame = buffer.slice(0, boundary);
        buffer = buffer.slice(boundary + 2);
        const event = parseEventFrame(frame);
        if (!object(event)) continue;
        if (event.type === "result") {
          const result = event.result;
          if (
            !object(result) ||
            !ids(result) ||
            typeof result.message !== "string" ||
            !isMetadata(result.metadata)
          )
            throw new Error("Invalid result. Refresh history.");
          console.info(
            JSON.stringify({
              service: "frontend",
              operation: "chat.complete",
              trace_id: result.trace_id,
              request_id: requestId,
            }),
          );
          return result as unknown as ChatResponse;
        }
        if (event.type === "error") {
          const detail = event.error;
          if (!object(detail))
            throw new Error("Execution failed. Refresh history.");
          throw new ApiError(
            {
              code:
                typeof detail.code === "string"
                  ? detail.code
                  : "EXECUTION_FAILED",
              message: "The agent could not complete this turn.",
              session_id:
                typeof detail.session_id === "string"
                  ? detail.session_id
                  : null,
              message_id:
                typeof detail.message_id === "string"
                  ? detail.message_id
                  : null,
              trace_id:
                typeof detail.trace_id === "string" ? detail.trace_id : null,
            },
            502,
          );
        }
        console.info(
          JSON.stringify({
            service: "frontend",
            operation: "chat.event",
            type: event.type,
            trace_id: object(event.span) ? event.span.trace_id : event.trace_id,
            request_id: requestId,
          }),
        );
        onEvent(event);
      }
    }
  } catch (error) {
    console.info(
      JSON.stringify({
        service: "frontend",
        operation: "chat.failure",
        request_id: requestId,
      }),
    );
    if (error instanceof ApiError) throw error;
    throw new Error(
      "Live execution interrupted. The server may finish the turn. Refresh history before resubmitting.",
    );
  } finally {
    await reader.cancel().catch(() => undefined);
  }
}
