import type { TraceContext, TurnRecord } from "./agent";

/** A fixed example, never a real execution or an API request. */
export interface DemoPreset {
  id: string;
  label: string;
  prompt: string;
  result: Omit<TurnRecord, keyof TraceContext | "prompt" | "started_at" | "error">;
  failure?: { code: string; message: string };
}
