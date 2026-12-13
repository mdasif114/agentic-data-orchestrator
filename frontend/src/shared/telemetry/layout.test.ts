import { expect, it } from "vitest";
import type { Span } from "./contracts";
import { layout } from "./layout";
const span = (id: string, parent: string | null): Span => ({
  span_id: id,
  parent_span_id: parent,
  trace_id: "t",
  session_id: "s",
  message_id: "m",
  operation: "turn",
  service: "agent",
  started_at: "2026-12-13T00:00:00Z",
  duration_ms: 1,
  status: "success",
  level: "INFO",
  attributes: {},
});
it("builds only recorded nodes and observed parent links", () => {
  const result = layout([
    span("root", null),
    span("child", "root"),
    span("orphan", "missing"),
  ]);
  expect(result.nodes).toHaveLength(3);
  expect(result.edges).toHaveLength(1);
  expect(result.edges[0].source).toBe("root");
});
it("bounds malformed cyclic input", () => {
  expect(layout([span("a", "b"), span("b", "a")]).nodes).toHaveLength(2);
});
