import { useState } from "react";
import { Badge, Days, Source, Warnings, label } from "./common";

function wrap(text, max = 26) {
  const lines = [""];
  for (const w of text.split(" ")) {
    const cur = lines[lines.length - 1];
    if ((cur + " " + w).trim().length <= max) lines[lines.length - 1] = (cur + " " + w).trim();
    else lines.push(w);
  }
  return lines.length > 2 ? [lines[0], lines[1].slice(0, max - 1) + "…"] : lines;
}

function Dag({ plan }) {
  const colW = 236, nodeW = 204, nodeH = 70, gap = 14, padX = 16, headH = 30;
  const byId = Object.fromEntries(plan.applies.map((c) => [c.id, c]));
  const succ = {};
  plan.applies.forEach((c) => c.waits_for.forEach((p) => { (succ[p] = succ[p] || []).push(c.id); }));
  const cols = plan.levels.map((l) => [...l]);
  const idx = {};
  const index = () => cols.forEach((l) => l.forEach((id, j) => { idx[id] = j; }));
  const mean  = (xs) => xs.reduce((a, b) => a + b, 0) / xs.length;
  cols[0].sort((a, b) => (byId[b].on_critical_path - byId[a].on_critical_path) || ((succ[b] ? 1 : 0) - (succ[a] ? 1 : 0)));
  index();
  for (let pass = 0; pass < 2; pass++) {
    for (let i = 1; i < cols.length; i++) {
      cols[i].sort((a, b) =>
        mean(byId[a].waits_for.filter((p) => p in idx).map((p) => idx[p]).concat([99])) -
        mean(byId[b].waits_for.filter((p) => p in idx).map((p) => idx[p]).concat([99])));
      index();
    }
    if (cols.length > 1) {
      cols[0].sort((a, b) =>
        (succ[a] ? mean(succ[a].map((s) => idx[s])) : 50 + idx[a]) -
        (succ[b] ? mean(succ[b].map((s) => idx[s])) : 50 + idx[b]));
      index();
    }
  }
  const pos = {};
  cols.forEach((lvl, i) => lvl.forEach((id, j) => { pos[id] = { x: padX + i * colW, y: headH + 8 + j * (nodeH + gap) }; }));
  const rows  = Math.max(1, ...plan.levels.map((l) => l.length));
  const width = padX * 2 + plan.levels.length * colW - (colW - nodeW);
  const height = headH + 16 + rows * (nodeH + gap);
  const cp = plan.critical_path;
  const critEdge  = (a, b) => cp.includes(a) && cp.indexOf(b) === cp.indexOf(a) + 1;
  const daysText  = (c) => c.days == null ? "timeline unknown" : c.days_official ? `${c.days} days · official` : `~${c.days} days · estimate`;
  return (
    <div className="dag-wrap">
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img"
           aria-label={`Approval dependency graph: ${plan.levels.length} steps`}>
        <defs>
          <marker id="arr"      viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M0 0L10 5L0 10z" fill="#94a3b8" /></marker>
          <marker id="arr-crit" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M0 0L10 5L0 10z" fill="var(--crit)" /></marker>
        </defs>
        {plan.levels.map((_, i) => (
          <text key={i} x={padX + i * colW} y={18} fontSize="11" fontWeight="700" fill="var(--muted)" letterSpacing=".06em">
            STEP {i + 1}{i === 0 ? " · FILE TOGETHER" : ""}
          </text>
        ))}
        {plan.applies.flatMap((c) => c.waits_for.filter((p) => pos[p]).map((p) => {
          const a = pos[p], b = pos[c.id], crit = critEdge(p, c.id);
          const x1 = a.x + nodeW, y1 = a.y + nodeH / 2, x2 = b.x - 2, y2 = b.y + nodeH / 2, mx = (x1 + x2) / 2;
          return <path key={p + c.id} d={`M${x1} ${y1} C${mx} ${y1} ${mx} ${y2} ${x2} ${y2}`} fill="none"
            stroke={crit ? "var(--crit)" : "#cbd5e1"} strokeWidth={crit ? 2.5 : 1.4}
            markerEnd={`url(#${crit ? "arr-crit" : "arr"})`} />;
        }))}
        {Object.entries(pos).map(([id, p]) => {
          const c = byId[id], crit = c.on_critical_path, lines = wrap(c.name);
          return (
            <g key={id}>
              <title>{`${c.name} — ${c.authority}. ${daysText(c)}${c.fee_inr != null ? `, fee Rs ${c.fee_inr}` : ""}`}</title>
              <rect x={p.x} y={p.y} width={nodeW} height={nodeH} rx="8"
                fill={crit ? "var(--crit-bg)" : "#fff"}
                stroke={crit ? "var(--crit)" : "var(--line-strong)"} strokeWidth={crit ? 2 : 1.2} />
              {lines.map((ln, k) => (
                <text key={k} x={p.x + 12} y={p.y + 20 + k * 16} fontSize="12.5" fontWeight="600" fill="var(--text)">{ln}</text>
              ))}
              <text x={p.x + 12} y={p.y + nodeH - 11} fontSize="11.5"
                fill={c.days == null ? "var(--muted)" : c.days_official ? "var(--green)" : "var(--amber)"}>{daysText(c)}</text>
              {!c.mandatory && <text x={p.x + nodeW - 10} y={p.y + nodeH - 11} fontSize="11" textAnchor="end" fill="var(--blue)">optional</text>}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

function ApprovalCard({ c, names }) {
  const [open, setOpen] = useState(false);
  return (
    <div className={`approval-card ${c.on_critical_path ? "crit" : ""}`}>
      <div className="row">
        <span className="approval-name">{c.name}</span>
        <span className="spacer" />
        <Days item={c} />
      </div>
      <div className="approval-authority">{c.authority}</div>
      <div className="row" style={{ gap: 4 }}>
        {c.on_critical_path && <Badge kind="red">critical path</Badge>}
        {!c.mandatory        && <Badge kind="blue">recommended</Badge>}
        {c.slack_days > 0    && <Badge kind="grey">{c.slack_days} days slack</Badge>}
        {c.fee_inr != null   && <Badge kind="grey">fee Rs {c.fee_inr}{c.fee_note ? "*" : ""}</Badge>}
      </div>
      {c.waits_for.length > 0 && <div className="small muted">After: {c.waits_for.map((w) => names[w] || w).join(", ")}</div>}
      <button className="link small" onClick={() => setOpen(!open)}>{open ? "Hide details" : "Why & documents"}</button>
      {open && (
        <div className="approval-drawer">
          <p>{c.why}</p>
          <div className="small"><b>Matched:</b> {c.reasons.join("; ")}</div>
          {c.depends_basis && <div className="small muted">Order basis: {c.depends_basis}</div>}
          <div className="small"><b>Documents:</b> {c.documents.map(label).join(", ") || "Standard KYC"}</div>
          <Source item={c} />
        </div>
      )}
    </div>
  );
}

export default function Plan({ plan, onAnswer }) {
  const names   = Object.fromEntries([...plan.applies, ...plan.need_info].map((c) => [c.id, c.name]));
  const [mode, setMode]   = useState("phases"); // phases | graph | docs
  const [critOnly, setCritOnly] = useState(false);
  const [showNA, setShowNA]     = useState(false);
  const shown = critOnly ? plan.applies.filter((c) => c.on_critical_path) : plan.applies;

  return (
    <div className="stack fade-in">
      <Warnings warnings={plan.warnings} />
      {plan.sector.notice && <div className="alert alert-warn">{plan.sector.notice}</div>}

      {plan.start_first && (
        <div className="crit-banner">
          <b>Start first: {names[plan.start_first]}.</b>{" "}
          Critical path: {plan.critical_path.map((i) => names[i]).join(" → ")} — any delay here delays the whole journey.
        </div>
      )}

      <p className="small muted" style={{ margin: 0 }}>
        {plan.levels.length} step(s) · known fees Rs {plan.known_fees_inr}
        {plan.fees_unknown_count > 0 && ` (+${plan.fees_unknown_count} not yet known)`}
        {plan.unknown_duration.length > 0 && ` · ${plan.unknown_duration.length} timeline(s) not known`}
      </p>

      {/* view switcher */}
      <div className="row plan-view-seg">
        <div className="seg">
          <button type="button" className={mode === "phases" ? "on" : ""} onClick={() => setMode("phases")}>Phase timeline</button>
          <button type="button" className={mode === "graph"  ? "on" : ""} onClick={() => setMode("graph")}>Dependency graph</button>
          <button type="button" className={mode === "docs"   ? "on" : ""} onClick={() => setMode("docs")}>Documents required</button>
        </div>
        <label className="plan-filter">
          <input type="checkbox" checked={critOnly} onChange={(e) => setCritOnly(e.target.checked)} />
          Critical path only ({plan.critical_path.length})
        </label>
      </div>

      {/* pending questions */}
      {plan.questions.length > 0 && (
        <div className="card">
          <h4>We need more information</h4>
          <p className="muted">These approvals can't be decided yet. The system asks instead of guessing.</p>
          <ul>{plan.questions.map((q) => <li key={q.fact}>{q.question}</li>)}</ul>
          <div className="small muted">Undecided: {plan.need_info.map((n) => n.name).join(", ")}</div>
          {onAnswer && <button className="btn btn-ghost btn-sm" style={{ marginTop: 8 }} onClick={onAnswer}>Answer in profile</button>}
        </div>
      )}

      {/* phase timeline */}
      {mode === "phases" && (
        <div className="stack">
          {plan.levels.map((lvl, lvlIdx) => {
            const cards = lvl.map((id) => shown.find((c) => c.id === id)).filter(Boolean);
            if (!cards.length) return null;
            return (
              <div key={lvlIdx} className="phase-block">
                <div className="phase-label">
                  Step {lvlIdx + 1}
                  <span className="small">{lvlIdx === 0 ? "— file all together now" : "— after the step before"}</span>
                </div>
                <div className="phase-cards">
                  {cards.map((c) => <ApprovalCard key={c.id} c={c} names={names} />)}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* dependency graph */}
      {mode === "graph" && (
        <div className="card">
          <div className="row" style={{ marginBottom: 10 }}>
            <h3 style={{ margin: 0 }}>Approval journey</h3>
            <span className="spacer" />
            <div className="dag-legend">
              <span><i style={{ background: "var(--crit)" }} />critical path</span>
              <span><i style={{ background: "#a9b6c9" }} />needs this first</span>
              <span style={{ color: "var(--green)" }}>official timeline</span>
              <span style={{ color: "var(--amber)" }}>estimate</span>
            </div>
          </div>
          <Dag plan={plan} />
        </div>
      )}

      {/* required documents */}
      {mode === "docs" && (
        <div className="card">
          <h3>Documents to prepare ({plan.documents_required.length})</h3>
          <div className="doc-checklist" style={{ marginTop: 10 }}>
            {plan.documents_required.map((d) => (
              <div key={d} className="doc-chip">{label(d)}</div>
            ))}
          </div>
        </div>
      )}

      {/* not applicable */}
      <div className="card" style={{ padding: "12px 16px" }}>
        <button className="link small" onClick={() => setShowNA(!showNA)}>
          {showNA ? "Hide" : "Show"} {plan.not_applicable.length} approvals that do not apply
        </button>
        {showNA && (
          <ul className="na-list small" style={{ marginTop: 10, padding: 0 }}>
            {plan.not_applicable.map((n) => (
              <li key={n.id}><b>{n.name}</b>: {n.reasons.join("; ") || "conditions not met"}</li>
            ))}
          </ul>
        )}
      </div>

      <p className="muted small">{plan.disclaimer}</p>
    </div>
  );
}
