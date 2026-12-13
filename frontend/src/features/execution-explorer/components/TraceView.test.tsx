import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import * as api from "../../../shared/telemetry/api";
import type { Trace } from "../../../shared/telemetry/contracts";
import { TraceView } from "./TraceView";
vi.mock("@xyflow/react", () => ({
  Position: {Right:"right", Left:"left"},
  ReactFlow: ({
    nodes,
    onNodeClick,
  }: {
    nodes: { id: string; data: { label: string } }[];
    onNodeClick: (event: unknown, node: unknown) => void;
  }) => (
    <div>
      {nodes.map((n) => (
        <button key={n.id} onClick={() => onNodeClick(null, n)}>
          {n.data.label}
        </button>
      ))}
    </div>
  ),
  Background: () => null,
  Controls: () => null,
  MiniMap: () => null,
}));
afterEach(() => vi.restoreAllMocks());
const trace: Trace = {
  trace_id: "t",
  spans: [
    {
      span_id: "s",
      parent_span_id: null,
      trace_id: "t",
      message_id: "m",
      session_id: "c",
      operation: "tool.dispatch",
      service: "agent",
      started_at: "2026-12-13T00:00:00Z",
      duration_ms: 3,
      status: "error",
      level: "ERROR",
      attributes: {
        name: "convert_currency",
        request: { amount: 10 },
        response: { error: "TIMEOUT" },
      },
    },
  ],
};
it("inspects actual failed tool data without inventing downstream nodes", async () => {
  vi.spyOn(api, "loadTrace").mockResolvedValue(trace);
  render(<TraceView traceId="t" tab="flow" />);
  await screen.findByRole("heading", { name: "Execution timeline" });
  await userEvent.click(
    screen.getByRole("button", { name: /convert_currency/ }),
  );
  expect(screen.getByText(/TIMEOUT/)).toBeTruthy();
  expect(screen.queryByText("http.server")).toBeNull();
});
it("explicitly reports missing instrumentation", async () => {
  vi.spyOn(api, "loadTrace").mockRejectedValue(new Error("expired"));
  render(<TraceView traceId="missing" tab="flow" />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "unavailable",
  );
});
