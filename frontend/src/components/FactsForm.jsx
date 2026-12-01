import { FACTS } from "./common";

// Editable business profile. Missing facts the rules need are highlighted.
export default function FactsForm({ facts, onChange, sectors, missing = [] }) {
  const set = (k, v) => onChange({ ...facts, [k]: v });
  return (
    <div className="facts-grid">
      {FACTS.map((f) => {
        const v = facts[f.key];
        const need = missing.includes(f.key);
        let input;
        if (f.type === "sector") {
          input = (
            <select value={v ?? ""} onChange={(e) => set(f.key, e.target.value || null)}>
              <option value="">— not known —</option>
              {sectors.map((s) => <option key={s.key} value={s.key}>{s.name}{s.status === "covered" ? "" : " (rules not yet added)"}</option>)}
            </select>);
        } else if (f.type === "select") {
          input = (
            <select value={v ?? ""} onChange={(e) => set(f.key, e.target.value || null)}>
              <option value="">— not known —</option>
              {f.options.map((o) => <option key={o} value={o}>{o}</option>)}
            </select>);
        } else if (f.type === "bool") {
          input = (
            <select value={v == null ? "" : v ? "yes" : "no"} onChange={(e) => set(f.key, e.target.value === "" ? null : e.target.value === "yes")}>
              <option value="">— not known —</option><option value="yes">yes</option><option value="no">no</option>
            </select>);
        } else {
          input = (
            <input type={f.type === "text" ? "text" : "number"} value={v ?? ""} min={0}
                   step={f.type === "int" ? 1 : "any"}
                   onChange={(e) => {
                     const raw = e.target.value;
                     set(f.key, raw === "" ? null : f.type === "text" ? raw : f.type === "int" ? parseInt(raw, 10) : parseFloat(raw));
                   }} />);
        }
        return (
          <label key={f.key} className={need ? "need" : v == null ? "unknown" : ""}>
            <span>{f.label}{need && <em> · needed</em>}</span>
            {input}
          </label>
        );
      })}
    </div>
  );
}
