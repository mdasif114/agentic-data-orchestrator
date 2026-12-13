import { describe, expect, it } from "vitest";
import type { TurnRecord } from "../../../shared/contracts/agent";
import { summarize } from "./summarize";

const turn: TurnRecord = {
  session_id: "s",
  message_id: "m",
  trace_id: "t",
  prompt: "hello",
  message: "hi",
  status: "success",
  started_at: "2026-01-15T10:00:00Z",
  duration_ms: 500,
  error: null,
  metadata: {
    model: "demo",
    duration_ms: 500,
    input_tokens: 10,
    output_tokens: 2,
    thinking_tokens: 0,
    model_calls: 1,
    tool_calls: 0,
    tool_budget: 3,
    tools: [],
  },
};
describe("summarize", () => {
  it("aggregates known counters and preserves real zeros", () => {
    const result = summarize([turn, { ...turn, message_id: "second" }]);
    expect(result.successRate).toBe(100);
    expect(result.averageDuration).toBe(500);
    expect(
      result.counters.find((item) => item.counter === "input_tokens")?.total,
    ).toBe(20);
    expect(
      result.counters.find((item) => item.counter === "tool_calls")?.total,
    ).toBe(0);
  });
  it("does not fabricate totals when usage is missing", () => {
    const result = summarize([
      turn,
      { ...turn, status: "error", metadata: null, duration_ms: 1500 },
    ]);
    expect(result.successRate).toBe(50);
    expect(result.averageDuration).toBe(1000);
    expect(result.counters.every((item) => item.total === null)).toBe(true);
  });
  it("returns unknown averages for no records", () => {
    const result = summarize([]);
    expect(result.count).toBe(0);
    expect(result.averageDuration).toBeNull();
    expect(result.successRate).toBeNull();
  });
});
