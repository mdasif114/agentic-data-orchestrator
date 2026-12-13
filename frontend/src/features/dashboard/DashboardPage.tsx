import "./styles.css";
import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import type { TurnRecord } from "../../shared/contracts/agent";
import type { Metrics, ServiceHealth } from "../../shared/telemetry/contracts";
import { loadMetrics, loadHealth } from "../../shared/telemetry/api";
import { PageHeader } from "../../shared/components/PageHeader";
import { formatCount, formatDuration } from "../../shared/utils/format";
export function DashboardPage(_: { turns: TurnRecord[] }) {
  const [metrics, setMetrics] = useState<Metrics>();
  const [health, setHealth] = useState<ServiceHealth>();
  const [error, setError] = useState("");
  const [received, setReceived] = useState("");
  useEffect(() => {
    let mounted = true;
    let running = false;
    let polls = 0;
    async function poll() {
      if (running) return;
      running = true;
      try {
        const data = await loadMetrics();
        if (mounted) {
          setMetrics(data);
          setReceived(new Date().toISOString());
          setError("");
        }
      } catch {
        if (mounted)
          setError(
            "Metrics unavailable. Any displayed values are the last successful sample.",
          );
      }
      if (polls++ % 3 === 0) {
        try {
          const data = await loadHealth();
          if (mounted) setHealth(data);
        } catch {
          if (mounted) setHealth(undefined);
        }
      }
      running = false;
    }
    void poll();
    const timer = setInterval(() => void poll(), 5000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, []);
  const cards = metrics
    ? [
        ["Retained turns", String(metrics.count)],
        ["Successful", String(metrics.success)],
        ["Failed", String(metrics.errors)],
        ["Active", String(metrics.active)],
        [
          "Success rate",
          metrics.success_rate === null
            ? "Unavailable"
            : (metrics.success_rate * 100).toFixed(1) + "%",
        ],
        ["p50 latency", formatDuration(metrics.p50_ms)],
        ["p95 latency", formatDuration(metrics.p95_ms)],
      ]
    : [];
  return (
    <section className="page">
      <PageHeader
        title="Dashboard"
        description="Actual process-local measurements. Counts and percentiles cover retained traces, not lifetime traffic."
      />
      {error && <p role="alert">{error}</p>}
      {!metrics && !error && <p role="status">Loading measured metrics…</p>}
      <div className="dashboard-grid">
        {cards.map(([label, value]) => (
          <section className="panel dashboard-card" key={label}>
            <h2>{label}</h2>
            <strong>{value}</strong>
          </section>
        ))}
      </div>
      {metrics && (
        <>
          <section className="panel">
            <h2>Measured turn latency</h2>
            {metrics.samples.length ? (
              <div
                style={{ height: 280, minWidth: 0 }}
                role="figure"
                  aria-label="Measured turn latency chart"
              >
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={metrics.samples.map((s) => ({
                      ...s,
                      time: new Date(s.started_at).toLocaleTimeString(),
                    }))}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="time" />
                    <YAxis unit=" ms" />
                    <Tooltip />
                    <Line
                      dataKey="duration_ms"
                      stroke="#355E48"
                      name="Duration (ms)"
                      isAnimationActive={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p>No retained turn measurements available.</p>
            )}
          </section>
          <section className="panel">
            <h2>Model and tool usage</h2>
            <dl className="metrics-grid">
              {[
                ["Model requests", metrics.model_calls],
                ["Accepted tool executions", metrics.tool_calls],
                ["Tool errors", metrics.tool_errors],
                ["Input tokens", metrics.usage.input_tokens],
                ["Thinking tokens", metrics.usage.thinking_tokens],
                ["Output tokens", metrics.usage.output_tokens],
              ].map(([label, value]) => (
                <div className="metric" key={String(label)}>
                  <dt>{label}</dt>
                  <dd>{formatCount(value as number | null)}</dd>
                </div>
              ))}
            </dl>
            <p className="muted">
              A missing usage value makes the total unavailable. No cost
              estimates are configured.
            </p>
            <pre className="json-view">
              {JSON.stringify(metrics.models, null, 2)}
            </pre>
          </section>
        </>
      )}
      <section className="panel">
        <h2>Service health</h2>
        <dl className="identity-list">
          {["agent", "backend", "gemini"].map((name) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>
                {health?.[name as "agent" | "backend" | "gemini"] ??
                  "Unavailable"}
              </dd>
            </div>
          ))}
        </dl>
        <p className="muted">
          Gemini is not probed with paid requests. Cost: unavailable. Last
          probe: {health?.checked_at ?? "unavailable"}.
        </p>
      </section>
      <p className="subtle-note">
        Metrics refresh every 5 seconds; health every 15 seconds. Received at:{" "}
        {received || "unavailable"}. Deletion, expiry and restart remove
        measurements.
      </p>
    </section>
  );
}
