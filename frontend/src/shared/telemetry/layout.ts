import { Position } from "@xyflow/react";
import type { Span } from "./contracts";
/** Parent links alone define edges; missing parents never create fictional nodes. */
export function layout(spans: Span[]) {
  const known = new Map(spans.map((s) => [s.span_id, s]));
  const depth = (s: Span, seen = new Set<string>()): number => {
    if (
      !s.parent_span_id ||
      !known.has(s.parent_span_id) ||
      seen.has(s.span_id)
    )
      return 0;
    seen.add(s.span_id);
    return Math.min(20, 1 + depth(known.get(s.parent_span_id)!, seen));
  };
  const rows = new Map<number, number>();
  const nodes = [...known.values()]
    .sort((a, b) => a.started_at.localeCompare(b.started_at))
    .map((s) => {
      const column = depth(s);
      const row = rows.get(column) ?? 0;
      rows.set(column, row + 1);
      return {
        id: s.span_id,
        sourcePosition: Position.Right,
        targetPosition: Position.Left,
        position: { x: column * 270, y: row * 140 },
        data: {
          label: `${s.service} · ${s.operation}\n${String(s.attributes.name ?? s.attributes.route ?? "")}\n${s.status} · ${s.duration_ms === null ? "duration unavailable" : s.duration_ms.toFixed(1) + " ms"}`,
        },
        style: {
          whiteSpace: "pre-line" as const,
          width: 240,
          borderColor: s.status === "error" ? "#9B3734" : "#355E48",
          background: "#F7F8F3",
          color: "#26352D",
        },
      };
    });
  const edges = spans
    .filter((s) => s.parent_span_id && known.has(s.parent_span_id))
    .map((s) => ({
      id: s.parent_span_id + "-" + s.span_id,
      source: s.parent_span_id!,
      target: s.span_id,
    }));
  return { nodes, edges };
}
