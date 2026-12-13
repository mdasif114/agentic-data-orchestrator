import { ReactFlow, Background, Controls, MiniMap } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { Span } from "./contracts";
import { layout } from "./layout";
export function ExecutionGraph({
  spans,
  onSelect,
}: {
  spans: Span[];
  onSelect?: (span: Span) => void;
}) {
  const graph = layout(spans);
  if (!spans.length) return <p>No recorded operations are available.</p>;
  return (
    <div
      style={{
        height: 480,
        width: "100%",
        border: "1px solid #D7E1D8",
        borderRadius: 10,
      }}
      role="region"
      aria-label="Recorded execution graph"
    >
      <ReactFlow
        nodes={graph.nodes}
        edges={graph.edges}
        fitView
        minZoom={0.1}
        nodesDraggable={false}
        onNodeClick={(_, node) => {
          const s = spans.find((s) => s.span_id === node.id);
          if (s) onSelect?.(s);
        }}
      >
        <Background />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
}
