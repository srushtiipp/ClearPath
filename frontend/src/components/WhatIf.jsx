import { useState } from "react";
import { api } from "../api";
import { Badge, Busy, ErrorBox } from "./common";

const PRESETS = [
  ["Home → rented shop",           { premises_type: "rented" }],
  ["Hire 12 staff",                { employees: 12 }],
  ["Turnover Rs 2 crore",          { annual_turnover_lakh: 200 }],
  ["Move to a factory, 25 workers",{ premises_type: "industrial", employees: 25, uses_power: true, pollution_category: "green" }],
  ["Start selling packaged",        { sells_packaged: true }],
  ["Sell on Swiggy/Amazon",         { sells_on_marketplace: true }],
];

const fmtDelta = (n, unit = "") => (n > 0 ? `+${n}${unit}` : n < 0 ? `−${-n}${unit}` : `0${unit}`);

export default function WhatIf({ facts }) {
  const [draft, setDraft] = useState({
    annual_turnover_lakh: facts.annual_turnover_lakh ?? 20,
    employees:            facts.employees ?? 0,
    premises_type:        facts.premises_type ?? "home",
    uses_power:           facts.uses_power ?? false,
  });
  const [changes, setChanges] = useState({});
  const [res,     setRes]     = useState(null);
  const [busy,    setBusy]    = useState(false);
  const [error,   setError]   = useState("");

  async function run(ch) {
    setChanges(ch); setBusy(true); setError("");
    try { setRes(await api.whatif(facts, ch)); } catch (e) { setError(e.message); } finally { setBusy(false); }
  }

  function applyPreset(ch) {
    setDraft((d) => ({ ...d, ...ch }));
    run(ch);
  }

  const fromDraft = () => Object.fromEntries(Object.entries(draft).filter(([k, v]) => facts[k] !== v));
  const set       = (k, v) => setDraft((d) => ({ ...d, [k]: v }));

  const before  = res ? res.before.applies : [];
  const after   = res ? res.after.applies  : [];
  const appeared   = new Set(res?.appeared.map((c) => c.id));
  const gone       = new Set(res?.disappeared.map((c) => c.id));
  const dDays  = res ? res.days_after  - res.days_before  : 0;
  const dFees  = res ? res.fees_after  - res.fees_before  : 0;
  const dCount = res ? after.length    - before.length    : 0;
  const noChange = res && appeared.size === 0 && gone.size === 0 && dDays === 0 && dFees === 0;

  return (
    <div className="stack fade-in">
      <div className="card">
        <h3>What-if sandbox</h3>
        <p className="muted">Move a fact and compare the two plans side by side. The rules engine and planner recompute everything; nothing is saved and no AI is involved.</p>

        <div className="sandbox" style={{ marginTop: 14 }}>
          <label>
            Annual turnover: Rs {draft.annual_turnover_lakh} lakh
            <input type="range" min="1" max="5000" step="5" value={draft.annual_turnover_lakh}
              onChange={(e) => set("annual_turnover_lakh", Number(e.target.value))} />
            <div className="threshold-line"><span>Rs 12L FSSAI</span><span>Rs 40L GST</span><span>Rs 2 crore</span></div>
          </label>

          <label>
            Employees: {draft.employees}
            <input type="range" min="0" max="80" step="1" value={draft.employees}
              onChange={(e) => set("employees", Number(e.target.value))} />
            <div className="threshold-line"><span>&lt;10 Shops Act</span><span>10 OSH</span><span>20 EPF</span></div>
          </label>

          <label>
            Premises
            <select value={draft.premises_type} onChange={(e) => set("premises_type", e.target.value)}>
              {["home", "rented", "owned", "industrial"].map((o) => <option key={o}>{o}</option>)}
            </select>
          </label>

          <label>
            Powered machinery
            <div className="seg">
              <button type="button" className={draft.uses_power ? "on" : ""}  onClick={() => set("uses_power", true)}>yes</button>
              <button type="button" className={!draft.uses_power ? "on" : ""} onClick={() => set("uses_power", false)}>no</button>
            </div>
          </label>

          <div style={{ alignSelf: "flex-end" }}>
            <button className="btn" disabled={busy || !Object.keys(fromDraft()).length}
              onClick={() => run(fromDraft())}>Compare</button>
          </div>
        </div>

        <div className="row" style={{ marginTop: 12 }}>
          <span className="small muted">Or try:</span>
          {PRESETS.map(([k, ch]) => <button key={k} className="chip" onClick={() => applyPreset(ch)}>{k}</button>)}
        </div>

        {busy && <Busy text="Recomputing…" />}
        <ErrorBox error={error} />
      </div>

      {res && (
        <>
          <div className="card">
            <h3>Impact of: {Object.entries(changes).map(([k, v]) => `${k.replaceAll("_", " ")} → ${v}`).join(", ")}</h3>
            <div className="delta" style={{ marginTop: 10 }}>
              <div className={`delta-cell ${dCount > 0 ? "up" : dCount < 0 ? "down" : ""}`}>
                <span>Approvals</span><b>{fmtDelta(dCount)}</b>
                <span>{before.length} → {after.length} ({res.appeared.length} new, {res.disappeared.length} dropped)</span>
              </div>
              <div className={`delta-cell ${dDays > 0 ? "up" : dDays < 0 ? "down" : ""}`}>
                <span>Total journey</span><b>{fmtDelta(dDays, " days")}</b>
                <span>{res.days_before} → {res.days_after} days{res.after.total_is_estimate ? " (estimate)" : ""}</span>
              </div>
              <div className={`delta-cell ${dFees > 0 ? "up" : dFees < 0 ? "down" : ""}`}>
                <span>Known fees</span>
                <b>{dFees === 0 ? "Rs 0" : `${dFees > 0 ? "+" : "−"}Rs ${Math.abs(dFees)}`}</b>
                <span>Rs {res.fees_before} → Rs {res.fees_after}</span>
              </div>
              <div className="delta-cell">
                <span>Critical path</span><b>{res.critical_path_changed ? "changed" : "same"}</b>
                <span>{res.after.need_info.length} approval(s) need more info after</span>
              </div>
            </div>

            {noChange && (
              <div className="no-change-note" style={{ marginTop: 14 }}>
                <b>No change in required approvals.</b> The changed facts fall within the same statutory tier as the existing case.
                Both turnover values sit in the same FSSAI state bracket and GST band.
                Try switching premises to <b>industrial</b> or crossing 10 or 20 employees to see approvals change.
              </div>
            )}
          </div>

          <div className="grid-2">
            <div className="card">
              <h3>Before <span className="muted small">({before.length})</span></h3>
              <ul className="plan-list">
                {before.map((c) => (
                  <li key={c.id} className={gone.has(c.id) ? "rem" : ""}>
                    {gone.has(c.id) && <Badge kind="red">−</Badge>}
                    {c.name}
                    {c.on_critical_path && <Badge kind="red">critical</Badge>}
                  </li>
                ))}
              </ul>
            </div>
            <div className="card">
              <h3>After <span className="muted small">({after.length})</span></h3>
              <ul className="plan-list">
                {after.map((c) => (
                  <li key={c.id} className={appeared.has(c.id) ? "add" : ""}>
                    {appeared.has(c.id) && <Badge kind="green">+</Badge>}
                    {c.name}
                    {c.on_critical_path && <Badge kind="red">critical</Badge>}
                  </li>
                ))}
              </ul>
              {res.after.questions.length > 0 && (
                <div className="questions" style={{ marginTop: 10 }}>
                  <b>New questions</b>
                  <ul>{res.after.questions.map((q) => <li key={q.fact}>{q.question}</li>)}</ul>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
