import { useEffect, useState } from "react";
import { api } from "../api";
import { Badge, ErrorBox, Gauge } from "./common";

const KIND = { name_mismatch: "Name differs between documents", address_mismatch: "Address differs between documents",
               expired: "Expired document", city_mismatch: "Address not in the stated city" };

// Screen 8: department-side view, aggregated from the cases saved in this instance. No simulated data.
export default function DepartmentView() {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.department().then(setD).catch((e) => setError(e.message)); }, []);
  if (error) return <ErrorBox error={error} />;
  if (!d) return <p className="muted">Loading…</p>;
  return (
    <div className="stack">
      <div className="card">
        <h2>Department view</h2>
        <p className="muted">{d.data_note}</p>
        {d.case_count === 0 && <div className="alert alert-info">No saved cases yet. Save a few cases (and mark tracker dates) to see this view fill up.</div>}
      </div>
      <div className="hud">
        <div className="gauge">{d.avg_readiness != null ? <Gauge score={Math.round(d.avg_readiness)} /> : <b>—</b>}<div><b style={{ fontSize: 16 }}>Average readiness</b><span>across {d.case_count} application(s)</span></div></div>
        <div><b>{d.case_count}</b><span>applications</span></div>
        <div><b>{d.cases.filter((c) => c.need_info > 0).length}</b><span>waiting for applicant info</span></div>
        <div className="crit"><b>{d.overdue_total}</b><span>approvals overdue</span></div>
        <div><b>{d.cases.filter((c) => c.documents_checked).length}</b><span>with documents checked</span></div>
      </div>
      <div className="card">
        <h3>Applications, least ready first</h3>
        <table className="table">
          <thead><tr><th>Application</th><th>Readiness</th><th className="num">Approvals</th><th className="num">Need info</th><th className="num">Planned days</th><th>Start first</th></tr></thead>
          <tbody>{d.cases.map((c) => (
            <tr key={c.id}>
              <td><b>{c.name}</b> <span className="muted small">v{c.version}</span></td>
              <td style={{ minWidth: 140 }}><div className="row"><div className="meter grow" style={{ minWidth: 70 }}><i style={{ width: `${c.readiness}%`,
                background: c.readiness >= 80 ? "var(--green)" : c.readiness >= 50 ? "#b7791f" : "var(--crit)" }} /></div><b>{c.readiness}</b></div></td>
              <td className="num">{c.approvals}</td><td className="num">{c.need_info || "—"}</td>
              <td className="num">{c.total_days}{c.total_is_estimate ? "*" : ""}</td>
              <td className="small">{c.start_first?.replaceAll("_", " ") || "—"}</td>
            </tr>))}</tbody>
        </table>
        <p className="small muted">* includes estimated timelines.</p>
      </div>
      <div className="grid-2">
        <div className="card">
          <h3>Bottlenecks: most often on the critical path</h3>
          {d.bottlenecks.length ? <ol>{d.bottlenecks.map((b) => <li key={b.id}><b>{b.name}</b> <span className="muted">— {b.cases_on_critical_path} application(s)</span></li>)}</ol>
            : <p className="muted">No data yet.</p>}
        </div>
        <div className="card">
          <h3>Common document issues</h3>
          {d.document_issues.length ? <ul>{d.document_issues.map((x) => <li key={x.kind}>{KIND[x.kind] || x.kind}: <b>{x.count}</b></li>)}</ul>
            : <p className="muted">No document checks saved yet.</p>}
        </div>
      </div>
      <div className="card">
        <h3>By authority</h3>
        <table className="table">
          <thead><tr><th>Authority</th><th className="num">Approvals</th><th className="num">Avg planned days</th><th className="num">Submitted</th><th className="num">Done</th>
            <th className="num">Avg actual days</th><th className="num">Within official time</th><th className="num">Overdue</th></tr></thead>
          <tbody>{d.authorities.map((a) => (
            <tr key={a.authority}>
              <td>{a.authority}</td><td className="num">{a.approvals}</td><td className="num">{a.avg_planned_days ?? "—"}</td>
              <td className="num">{a.submitted}</td><td className="num">{a.done}</td><td className="num">{a.avg_actual_days ?? "—"}</td>
              <td className="num">{a.sla_measured ? `${a.sla_within_official}/${a.sla_measured}` : "—"}</td>
              <td className="num">{a.overdue ? <Badge kind="red">{a.overdue}</Badge> : "—"}</td>
            </tr>))}</tbody>
        </table>
        <p className="small muted">Actual days and "within official time" need submitted and completed dates in the Tracker.</p>
      </div>
    </div>
  );
}
