import { useState } from "react";
import { api } from "../api";
import FactsForm from "./FactsForm";
import History from "./History";
import { ErrorBox } from "./common";

export default function Profile({ c, sectors, refreshKey, onSaved }) {
  const [facts, setFacts] = useState(c.facts);
  const [error, setError] = useState("");
  const missing = c.plan?.questions?.map((q) => q.fact) || [];

  async function save() {
    try {
      await api.newVersion(c.id, facts);
      onSaved();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div className="stack fade-in">
      <div className="card">
        <h3>Business profile <span className="muted small">(v{c.versions.length})</span></h3>
        <p className="muted">Changing a fact creates a new version and recalculates the plan.</p>
        <FactsForm facts={facts} onChange={setFacts} sectors={sectors} missing={missing} />
        <div className="row" style={{ marginTop: 10 }}>
          <span className="spacer" />
          <button className="btn" onClick={save}>Save as new version</button>
        </div>
        <ErrorBox error={error} />
      </div>

      <History caseId={c.id} refreshKey={refreshKey} />
    </div>
  );
}
