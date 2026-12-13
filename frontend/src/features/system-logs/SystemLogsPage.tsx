import "./styles.css";
import { useEffect, useState } from "react";
import type { TurnRecord } from "../../shared/contracts/agent";
import { PageHeader } from "../../shared/components/PageHeader";
import { loadLogs } from "../../shared/telemetry/api";
import { LogTable } from "../../shared/telemetry/LogTable";
import type { LogPage } from "../../shared/telemetry/contracts";
export function SystemLogsPage(_: { turns: TurnRecord[] }) {
  const [service, setService] = useState("");
  const [level, setLevel] = useState("");
  const [trace, setTrace] = useState("");
  const [since, setSince] = useState("");
  const [page, setPage] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [data, setData] = useState<LogPage>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setData(undefined);
    setError("");
    const params = new URLSearchParams({
      service,
      level,
      trace_id: trace,
      offset: String(page * 100),
      limit: "100",
      ...(since ? { since: new Date(since).toISOString() } : {}),
    });
    void loadLogs(params)
      .then((d) => {
        if (active) setData(d);
      })
      .catch(() => {
        if (active) setError("Logs unavailable. Check the service.");
      });
    return () => {
      active = false;
    };
  }, [service, level, trace, page, refresh, since]);
  const items = (data?.items ?? []).filter(
    (e) => !since || Date.parse(e.started_at) >= Date.parse(since),
  );
  return (
    <section className="page">
      <PageHeader
        title="System Logs"
        description="Retained structured agent and correlated backend records. Browser console and container stdout remain separate."
      />
      <div className="panel filters">
        <label>
          Service
          <select
            aria-label="Service"
            value={service}
            onChange={(e) => {
              setService(e.target.value);
              setPage(0);
            }}
          >
            <option value="">All</option>
            <option value="agent">Agent</option>
            <option value="backend">Backend</option>
          </select>
        </label>
        <label>
          Level
          <select
            aria-label="Level"
            value={level}
            onChange={(e) => {
              setLevel(e.target.value);
              setPage(0);
            }}
          >
            <option value="">All</option>
            <option>INFO</option>
            <option>ERROR</option>
          </select>
        </label>
        <label>
          Trace ID
          <input
            value={trace}
            onChange={(e) => {
              setTrace(e.target.value);
              setPage(0);
            }}
          />
        </label>
        <label>
          Since (local time)
          <input
            type="datetime-local"
            value={since}
            onChange={(e) => setSince(e.target.value)}
          />
        </label>
      </div>
      {error && <p role="alert">{error}</p>}
      {!data && !error && <p role="status">Loading logs…</p>}
      <section className="panel">
        <LogTable items={items} />
      </section>
      <div className="turn-actions">
        <button
          className="secondary-button"
          onClick={() => setRefresh((r) => r + 1)}
        >
          Refresh
        </button>
        <button
          className="secondary-button"
          disabled={!page}
          onClick={() => setPage((p) => p - 1)}
        >
          Previous
        </button>
        <button
          className="secondary-button"
          disabled={!data || (page + 1) * 100 >= data.total}
          onClick={() => setPage((p) => p + 1)}
        >
          Next
        </button>
        <a
          className="secondary-button"
          download="logs.json"
          href={
            "data:application/json;charset=utf-8," +
            encodeURIComponent(JSON.stringify(items, null, 2))
          }
        >
          Export redacted page
        </a>
      </div>
    </section>
  );
}
