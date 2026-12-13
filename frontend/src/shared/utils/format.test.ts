import { expect, it } from "vitest";
import { formatCount, formatDuration } from "./format";
import { inspectorTab, traceLink } from "./traceLinks";

it("distinguishes missing metrics from zero", () => {
  expect(formatCount(null)).toBe("Unavailable");
  expect(formatCount(0)).toBe("0");
  expect(formatDuration(1420)).toBe("1.42 s");
  expect(formatDuration(0)).toBe("0 ms");
});

it("constructs encoded turn links and validates tab names", () => {
  expect(traceLink("a/b", "logs")).toBe("/explorer/a%2Fb?tab=logs");
  expect(inspectorTab("unknown")).toBe("overview");
  expect(inspectorTab("flow")).toBe("flow");
});
