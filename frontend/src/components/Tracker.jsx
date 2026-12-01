import { useEffect, useState } from "react";
import { api } from "../api";
import { Badge, ErrorBox } from "./common";

// Screen 6: pending / submitted / done against official (or estimated) timelines.
export default function Tracker({ caseId, refreshKey }) {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => { api.tracker(caseId).then(setItems).catch((e) => setError(e.message)); }, [caseId, refreshKey]);

  async function update(it, patch) {
    const body = { status: it.status, submitted_on: it.submitted_on, completed_on: it.completed_on, ...patch };
    if (body.status === "submitted" && !body.submitted_on) body.submitted_on = new Date().toISOString().slice(0, 10);
    if (body.status === "done" && !body.completed_on) body.completed_on = new Date().toISOString().slice(0, 10);
    try { setItems(await api.updateTracker(caseId, it.id, body)); } catch (e) { setError(e.message); }
  }

  return (
    <div className="card">
      <h3>Tracker</h3>
      <p className="muted">Due date = submitted date + official timeline (or labelled estimate).</p>
      <ErrorBox error={error} />
      <table className="table">
        <thead><tr><th>Approval</th><th>Status</th><th>Submitted</th><th>Timeline</th><th>Due</th><th></th></tr></thead>
        <tbody>
          {items.map((it) => (
            <tr key={it.id} className={it.overdue ? "overdue" : ""}>
              <td>{it.name} {it.on_critical_path && <Badge kind="red">critical</Badge>}</td>
              <td>
                <select value={it.status} onChange={(e) => update(it, { status: e.target.value })}>
                  <option value="pending">pending</option><option value="submitted">submitted</option><option value="done">done</option>
                </select>
              </td>
              <td><input type="date" value={it.submitted_on || ""} onChange={(e) => update(it, { submitted_on: e.target.value || null })} /></td>
              <td>{it.timeline_days == null ? "—" : `${it.timeline_days} d${it.timeline_official ? "" : " (est.)"}`}</td>
              <td>{it.due_on || "—"}</td>
              <td>{it.status === "done" ? <Badge kind="green">done</Badge> : it.overdue ? <Badge kind="red">overdue {-it.days_left} d</Badge>
                : it.days_left != null ? <Badge kind="grey">{it.days_left} d left</Badge> : null}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
