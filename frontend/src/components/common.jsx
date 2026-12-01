import { useEffect, useState } from "react";

export const FACTS = [
  { key: "sector", label: "Sector", type: "sector" },
  { key: "food_category", label: "Kind of food business", type: "select",
    options: ["general_manufacturing", "grain_milling", "dairy_processing", "meat_processing", "food_service",
              "proprietary_food_supplements", "eou_exporter"] },
  { key: "city", label: "City", type: "text" },
  { key: "premises_type", label: "Premises", type: "select", options: ["home", "rented", "owned", "industrial"] },
  { key: "annual_turnover_lakh", label: "Annual turnover (Rs lakh)", type: "number" },
  { key: "employees", label: "Employees (excluding owner)", type: "int" },
  { key: "stage", label: "Stage", type: "select", options: ["planning", "operating"] },
  { key: "supply_type", label: "Mainly sells", type: "select", options: ["goods", "services"] },
  { key: "uses_power", label: "Powered machinery", type: "bool" },
  { key: "pollution_category", label: "Pollution category (CPCB/MPCB)", type: "select", options: ["white", "green", "orange", "red", "blue"] },
  { key: "capital_investment_crore", label: "Capital investment (Rs crore)", type: "number" },
  { key: "sells_packaged", label: "Pre-packaged products", type: "bool" },
  { key: "interstate_sales", label: "Sells to other states", type: "bool" },
  { key: "sells_on_marketplace", label: "Online marketplaces", type: "bool" },
  { key: "exports_food", label: "Makes food for export", type: "bool" },
];

export const DOC_LABELS = {
  pan_card: "PAN card", identity_proof: "Identity proof", premises_proof: "Premises proof (rent agreement / ownership)",
  bank_proof: "Bank proof", photo: "Photograph", aadhaar_number: "Aadhaar number", employee_list: "Employee list",
  layout_plan: "Layout plan", machinery_list: "Machinery list", project_report: "Project report",
  mpcb_cte_certificate: "MPCB CTE certificate", owner_noc: "Owner NOC", product_label_sample: "Product label sample",
  water_test_report: "Water test report", food_safety_plan: "Food safety management plan", address_proof: "Address proof (utility bill)",
  student_marksheet: "Student Marksheet / Grade Card", degree_certificate: "Degree Certificate", transcript: "Academic Transcript",
  school_leaving_certificate: "School Leaving Certificate",
};

export const label = (k) => DOC_LABELS[k] || k.replaceAll("_", " ");

export function ErrorBox({ error }) {
  return error ? <div className="alert alert-error">{error}</div> : null;
}

export function Badge({ kind = "grey", children, title }) {
  return <span className={`badge b-${kind}`} title={title}>{children}</span>;
}

export function Busy({ text }) {
  const [s, setS] = useState(0);
  useEffect(() => { const id = setInterval(() => setS((x) => x + 1), 1000); return () => clearInterval(id); }, []);
  return <p className="muted">{text} <b>{s}s</b></p>;
}

export function Source({ item }) {
  return (
    <div className="source">
      <a href={item.source} target="_blank" rel="noreferrer">Source</a>
      <span> · checked {item.last_checked}</span>
      {item.verified ? <Badge kind="green">verified</Badge> : <Badge kind="amber" title="Checked against a secondary source; a person must confirm it on the official page">needs official check</Badge>}
      {item.source_note && <div className="muted small">{item.source_note}</div>}
    </div>
  );
}

export function Days({ item }) {
  if (item.days == null) return <Badge kind="grey">timeline unknown</Badge>;
  return item.days_official
    ? <Badge kind="green" title={item.timeline_note}>{item.days} days (official)</Badge>
    : <Badge kind="amber" title={item.timeline_note}>~{item.days} days (estimate)</Badge>;
}

// Text sent to the AI with [TYPE_n] placeholders shown as pills.
export function Redacted({ text }) {
  const parts = text.split(/(\[[A-Z]+_\d+\])/g);
  return <>{parts.map((p, i) => /^\[[A-Z]+_\d+\]$/.test(p) ? <span key={i} className="pill">{p}</span> : p)}</>;
}

// Circular readiness gauge (0-100).
export function Gauge({ score, size = 54 }) {
  const r = (size - 8) / 2, c = 2 * Math.PI * r, pct = Math.max(0, Math.min(100, score));
  const color = pct >= 80 ? "var(--green)" : pct >= 50 ? "#b7791f" : "var(--crit)";
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`Readiness ${pct}%`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#e6ebf2" strokeWidth="6" />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="6" strokeLinecap="round"
              strokeDasharray={`${(pct / 100) * c} ${c}`} transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      <text x="50%" y="50%" textAnchor="middle" dominantBaseline="central" fontSize="14" fontWeight="700" fill="var(--text)">{pct}</text>
    </svg>
  );
}

export function Warnings({ warnings }) {
  if (!warnings?.length) return null;
  return (
    <div className="warnings">
      <b>Please check your profile ({warnings.length})</b>
      <ul>{warnings.map((w) => <li key={w.code}>{w.message}</li>)}</ul>
    </div>
  );
}
