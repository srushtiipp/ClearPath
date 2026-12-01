import { useEffect, useState } from "react";
import { api } from "../api";

// Screen 9: every confirmed profile change is a new version; the plan is recomputed for each.
export default function History({ caseId, refreshKey }) {
  const [rows, setRows] = useState([]);
  useEffect(() => { api.history(caseId).then(setRows).catch(() => {}); }, [caseId, refreshKey]);
  return (
    <div className="card">
      <h3>Profile history</h3>
      <table className="table">
        <thead><tr><th>Version</th><th>Change</th><th>Approvals</th><th>Total days</th><th>Need info</th><th>When</th></tr></thead>
        <tbody>
          {[...rows].reverse().map((r) => (
            <tr key={r.version}>
              <td>v{r.version}</td><td>{r.note}</td><td>{r.approvals.length}</td><td>{r.total_days}</td><td>{r.need_info}</td>
              <td className="muted">{new Date(r.created_at).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" })}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
