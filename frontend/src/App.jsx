import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import Intake from "./components/Intake";
import Plan from "./components/Plan";
import WhatIf from "./components/WhatIf";
import Documents from "./components/Documents";
import Tracker from "./components/Tracker";
import Schemes from "./components/Schemes";
import Profile from "./components/Profile";
import Registry from "./components/Registry";
import DepartmentView from "./components/DepartmentView";
import Guidelines from "./components/Guidelines";
import Overview from "./components/Overview";
import { ErrorBox } from "./components/common";

// History now lives inside Profile, so there are six tabs instead of seven.
const TABS = [
  { id: "Journey plan", label: "Plan" },
  { id: "What-if",      label: "What-if" },
  { id: "Documents",    label: "Documents" },
  { id: "Tracker",      label: "Tracker" },
  { id: "Schemes",      label: "Schemes" },
  { id: "Profile",      label: "Profile" },
];

const NAV = [
  ["overview", "Overview"],
  ["department", "Department view"],
  ["rules", "Rule book"],
  ["schemes", "Schemes"],
  ["guidelines", "Guide"],
];

// General scheme list, straight from data/schemes/schemes.yaml (not hard-coded in the UI).
function SchemesPage() {
  const [schemes, setSchemes] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.schemes().then(setSchemes).catch((e) => setError(e.message)); }, []);
  return (
    <div className="stack fade-in">
      <div>
        <h1>Schemes</h1>
        <p className="muted" style={{ marginTop: 10 }}>Support schemes in the rule book. Open a case and use its Schemes tab to see which ones fit that business.</p>
      </div>
      <ErrorBox error={error} />
      {schemes && <Schemes schemes={schemes} />}
    </div>
  );
}

export default function App() {
  const [registry, setRegistry] = useState(null);
  const [cases, setCases] = useState([]);
  const [caseSearch, setCaseSearch] = useState("");
  const [view, setView] = useState("overview");
  const [caseId, setCaseId] = useState(null);
  const [c, setC] = useState(null);
  const [tab, setTab] = useState(TABS[0].id);
  const [refreshKey, setRefreshKey] = useState(0);
  const [error, setError] = useState("");

  const loadCases = useCallback(() => api.cases().then(setCases).catch((e) => setError(e.message)), []);

  useEffect(() => {
    api.registry().then(setRegistry).catch((e) => setError(e.message));
    loadCases();
  }, [loadCases]);

  useEffect(() => {
    if (view === "case" && caseId)
      api.getCase(caseId).then((x) => { setC(x); setError(""); }).catch((e) => setError(e.message));
  }, [view, caseId, refreshKey]);

  const goNew = () => { setView("new"); setC(null); };
  const openCase = (id) => { setCaseId(id); setView("case"); setTab(TABS[0].id); };
  const refresh = () => { setRefreshKey((k) => k + 1); loadCases(); };
  const deleteCase = async (id, name) => {
    if (!window.confirm(`Delete "${name || "this project"}" and all its saved data?`)) return;
    try {
      await api.deleteCase(id);
      if (caseId === id) { setCaseId(null); setC(null); setView("overview"); }
      loadCases();
    } catch (e) { setError(e.message || "Failed to delete project"); }
  };
  const sectors = registry?.sectors || [];
  const filtered = cases.filter((x) => x.name.toLowerCase().includes(caseSearch.toLowerCase()));

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand" onClick={() => setView("overview")}>Clear<span>Path</span></div>
        <button className="btn-new-case" onClick={goNew}>New case</button>

        <div className="nav-section-label">Explore</div>
        <nav className="side-nav">
          {NAV.map(([id, text]) => (
            <button key={id} className={view === id ? "active" : ""} onClick={() => setView(id)}>{text}</button>
          ))}
        </nav>

        <div className="nav-section-label">Your cases</div>
        {cases.length > 4 && <input className="case-search-input" placeholder="Filter…" value={caseSearch} onChange={(e) => setCaseSearch(e.target.value)} />}
        <ul className="case-list">
          {filtered.map((x) => (
            <li key={x.id} className={`case-item ${view === "case" && x.id === caseId ? "active" : ""}`} onClick={() => openCase(x.id)}>
              <span className="case-name">{x.name}</span>
              <span className="version-pill">v{x.version}</span>
              <button className="case-delete-btn" title={`Delete "${x.name}"`} aria-label={`Delete ${x.name}`}
                      onClick={(e) => { e.stopPropagation(); deleteCase(x.id, x.name); }}>×</button>
            </li>
          ))}
          {!cases.length && <li className="empty">No cases yet.</li>}
        </ul>

        <div className="sidebar-footer">
          {registry && <p>Rule book of {registry.snapshot_date}: {registry.verified_count} of {registry.rule_count} rules verified.{" "}
            {registry.strict_verified ? "Production mode." : "Demo mode: unverified rules carry a badge."}</p>}
          <p className="legal">Sourced guidance, not legal approval.</p>
        </div>
      </aside>

      <main className="main">
        <div className="content">
          <ErrorBox error={error} />

          {view === "overview" && <Overview cases={cases} onOpenCase={openCase} onNewCase={goNew} onNavigate={setView} registry={registry} onDeleteCase={deleteCase} />}
          {view === "new" && <Intake sectors={sectors} onSaved={(id) => { loadCases(); openCase(id); }} />}
          {view === "rules" && <Registry registry={registry} />}
          {view === "department" && <DepartmentView />}
          {view === "guidelines" && <Guidelines />}
          {view === "schemes" && <SchemesPage />}

          {view === "case" && c && (
            <div className="fade-in">
              <div className="case-header">
                <div className="grow">
                  <h1>{c.name}</h1>
                  <div className="case-meta-line">
                    {[c.plan.sector.name || "Sector not set", c.facts.city, c.facts.premises_type,
                      c.facts.annual_turnover_lakh != null && `Rs ${c.facts.annual_turnover_lakh} lakh`,
                      c.facts.employees != null && `${c.facts.employees} employees`].filter(Boolean).join(" · ")}
                  </div>
                </div>
                <button className="btn-outline-danger" onClick={() => deleteCase(c.id, c.name)}>Delete</button>
              </div>

              <div className="kpi-strip">
                <div className="kpi-cell"><b>{c.plan.total_days}{c.plan.total_is_estimate ? "*" : ""}</b><span>days in total{c.plan.total_is_estimate ? " (includes estimates)" : ""}</span></div>
                <div className="kpi-cell"><b>{c.plan.applies.length}</b><span>approvals apply</span></div>
                <div className="kpi-cell" title={c.readiness.components.documents.checked ? c.readiness.components.documents.note : "Check your documents to raise this"}>
                  <b>{c.readiness.score}</b><span>readiness, {c.readiness.level}</span>
                </div>
                {c.plan.need_info.length > 0 && (
                  <div className="kpi-cell link-cell" onClick={() => setTab("Profile")}>
                    <b>{c.plan.need_info.length}</b><span>waiting for your answers</span>
                  </div>
                )}
              </div>

              <nav className="case-tabs-nav">
                {TABS.map((t) => (
                  <button key={t.id} className={`tab ${t.id === tab ? "active" : ""}`} onClick={() => setTab(t.id)}>{t.label}</button>
                ))}
              </nav>

              {tab === "Journey plan" && <Plan plan={c.plan} onAnswer={() => setTab("Profile")} />}
              {tab === "What-if" && <WhatIf facts={c.facts} />}
              {tab === "Documents" && <Documents caseId={c.id} facts={c.facts} required={c.plan.documents_required} onChecked={refresh} />}
              {tab === "Tracker" && <Tracker caseId={c.id} refreshKey={refreshKey} />}
              {tab === "Schemes" && <Schemes schemes={c.plan.schemes} />}
              {tab === "Profile" && <Profile key={refreshKey} c={c} sectors={sectors} refreshKey={refreshKey} onSaved={() => { refresh(); setTab("Journey plan"); }} />}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
