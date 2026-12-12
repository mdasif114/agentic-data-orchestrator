import { describe, expect, it } from "vitest";
import type { DemoPreset } from "../../../shared/contracts/demo";
import { matchPreset } from "./matchPreset";

const sample: DemoPreset = {
  id: "weather", label: "Weather", prompt: "Weather in Dublin?",
  result: { status: "success", duration_ms: 20, message: "Sample", metadata: null },
};

describe("matchPreset", () => {
  it("normalizes whitespace and case", () => {
    expect(matchPreset("  WEATHER   in dublin? ", [sample])).toBe(sample);
  });
  it("does not simulate a response to unsupported prompts", () => {
    expect(matchPreset("Something else", [sample])).toBeUndefined();
  });
});
