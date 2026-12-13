import type { LogRecord } from "./contracts";
export function LogTable({ items }: { items: LogRecord[] }) {
  if (!items.length) return <p>No retained logs match these filters.</p>;
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Time</th>
            <th>Level</th>
            <th>Service</th>
            <th>Operation</th>
            <th>Trace</th>
            <th>Duration</th>
          </tr>
        </thead>
        <tbody>
          {items.map((e, i) => (
            <tr key={i}>
              <td>{e.started_at}</td>
              <td>{e.level}</td>
              <td>{e.service}</td>
              <td>
                {e.operation} {e.route}
              </td>
              <td>
                <code>{e.trace_id ?? "Unavailable (no turn)"}</code>
              </td>
              <td>
                {e.duration_ms === null
                  ? "Unavailable"
                  : e.duration_ms.toFixed(2) + " ms"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
