import type { TurnRecord } from "../../../shared/contracts/agent";

type Counter =
  | "input_tokens"
  | "thinking_tokens"
  | "output_tokens"
  | "model_calls"
  | "tool_calls";

function total(turns: TurnRecord[], counter: Counter): number | null {
  const values = turns.map((turn) => turn.metadata?.[counter]);
  if (!values.length || values.some((value) => value == null)) return null;
  return values.reduce<number>((sum, value) => sum + (value ?? 0), 0);
}

export function summarize(turns: TurnRecord[]) {
  const success = turns.filter((turn) => turn.status === "success").length;
  return {
    count: turns.length,
    success,
    errors: turns.length - success,
    successRate: turns.length
      ? Math.round((success / turns.length) * 100)
      : null,
    averageDuration: turns.length
      ? Math.round(
          turns.reduce((sum, turn) => sum + turn.duration_ms, 0) / turns.length,
        )
      : null,
    counters: (
      [
        "input_tokens",
        "thinking_tokens",
        "output_tokens",
        "model_calls",
        "tool_calls",
      ] satisfies Counter[]
    ).map((counter) => ({ counter, total: total(turns, counter) })),
  };
}
