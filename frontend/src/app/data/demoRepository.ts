import type { Conversation, TraceContext, TurnRecord } from "../../shared/contracts/agent";
import type { DemoPreset } from "../../shared/contracts/demo";

export const presets: readonly DemoPreset[] = [
  {
    id: "weather", label: "Weather in Dublin", prompt: "What is the weather in Dublin, Ireland?",
    result: {
      message: "**Demo weather report**\n\nDublin is 10°C and cloudy in this sample.\n\nThis is fixture data, not a current forecast.",
      status: "success", duration_ms: 1420,
      metadata: {
        model: "gemini-demo", duration_ms: 1420, input_tokens: 420,
        thinking_tokens: 0, output_tokens: 66, model_calls: 2,
        tool_calls: 1, tool_budget: 3,
        tools: [{ name: "get_current_weather", status: "success" }],
      },
    },
  },
  {
    id: "clarify", label: "Missing location", prompt: "How is the weather today?",
    result: {
      message: "Which city would you like the weather for?", status: "success", duration_ms: 580,
      metadata: {
        model: "gemini-demo", duration_ms: 580, input_tokens: 36,
        thinking_tokens: null, output_tokens: 12, model_calls: 1,
        tool_calls: 0, tool_budget: 3, tools: [],
      },
    },
  },
  {
    id: "currency", label: "Currency conversion", prompt: "Convert 100 EUR to USD.",
    result: {
      message: "**Demo conversion:** 100 EUR = 108 USD at an illustrative rate of 1.08.\n\nThis is not a live exchange rate.",
      status: "success", duration_ms: 970,
      metadata: {
        model: "gemini-demo", duration_ms: 970, input_tokens: 180,
        thinking_tokens: 0, output_tokens: 40, model_calls: 2,
        tool_calls: 1, tool_budget: 3,
        tools: [{ name: "convert_currency", status: "success" }],
      },
    },
  },
  {
    id: "failure", label: "Upstream timeout", prompt: "Show me a timeout example.",
    result: { message: null, status: "error", duration_ms: 15000, metadata: null },
    failure: { code: "UPSTREAM_TIMEOUT", message: "The model request timed out." },
  },
];

function makeTurn(preset: DemoPreset, ids: TraceContext, time: string): TurnRecord {
  return {
    ...structuredClone(preset.result), ...ids, prompt: preset.prompt, started_at: time,
    error: preset.failure ? { ...preset.failure, ...ids } : null,
  };
}

export function demoTurn(preset: DemoPreset, sessionId: string): TurnRecord {
  return makeTurn(preset, {
    session_id: sessionId, message_id: crypto.randomUUID(),
    trace_id: crypto.randomUUID().replaceAll("-", ""),
  }, new Date().toISOString());
}

export function initialConversations(): Conversation[] {
  return presets.map((preset, index) => {
    const suffix = String(index + 1).padStart(12, "0");
    const sessionId = "10000000-0000-4000-8000-" + suffix;
    const time = "2026-01-15T10:0" + index + ":00Z";
    const turn = makeTurn(preset, {
      session_id: sessionId,
      message_id: "20000000-0000-4000-8000-" + suffix,
      trace_id: "a".repeat(20) + suffix,
    }, time);
    return {
      session_id: sessionId, title: preset.label, created_at: time,
      updated_at: time, turns: [turn],
    };
  });
}
