import { useEffect, useState } from "react";
import { api } from "../api";
import FactsForm from "./FactsForm";
import { Busy, ErrorBox, Redacted, Warnings } from "./common";

const EXAMPLES = {
  "Home bakery": "I want to start a home bakery in Pune making cakes to order. Just me, no staff. I use a small electric oven. Not sure yet about turnover.",
  "Snacks factory": "We are setting up a packaged namkeen factory in an industrial unit near Pune with 25 workers and powered frying and packing machines. Expected turnover Rs 4 crore. We will ship to Gujarat and Karnataka too. No exports, no online marketplaces. MPCB green category, capital investment about Rs 3 crore.",
  "With personal data": "My name is Sneha Kulkarni, PAN ABCDE1234F, phone 9876543210. I run a cake shop in my own shop in Pune with 12 employees, turnover Rs 1.2 crore, and we sell on Swiggy.",
  "Textiles (no rules yet)": "Garment stitching unit in a rented shop in Pune with 6 tailors and powered sewing machines, turnover Rs 30 lakh, planning stage, local sales only.",
};

// Screen 1 (describe) + Screen 2 (confirm profile). Nothing is saved until "Confirm & save".
export default function Intake({ sectors, onSaved }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [facts, setFacts] = useState(null);
  const [preview, setPreview] = useState(null);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState("");
  const [view, setView] = useState("sent");          // redaction inspector: sent | raw
  const [error, setError] = useState("");

  async function read() {
    setBusy("Redacting personal data, then the AI reads your description..."); setError(""); setResult(null);
    try {
      const r = await api.extract(text);
      setResult(r); setFacts(r.facts);
    } catch (e) { setError(e.message); } finally { setBusy(""); }
  }

  // live preview of what the rules engine decides as the user edits facts
  useEffect(() => {
    if (!facts) return;
    const id = setTimeout(() => api.plan(facts).then(setPreview).catch(() => {}), 250);
    return () => clearTimeout(id);
  }, [facts]);

  async function save() {
    setBusy("Saving profile..."); setError("");
    try {
      const c = await api.createCase(name || "My business", facts);
      onSaved(c.id);
    } catch (e) { setError(e.message); } finally { setBusy(""); }
  }

  const missing = preview?.questions.map((q) => q.fact) || [];
  return (
    <div className="stack">
      <div className="card">
        <h2>1 · Describe your business</h2>
        <p className="muted">Write in plain language. Personal details (names, PAN, Aadhaar, phone) are removed by code before anything reaches the AI.</p>
        <textarea rows={5} value={text} onChange={(e) => setText(e.target.value)}
                  placeholder="e.g. I want to start a home bakery in Pune..." />
        <div className="row">
          {Object.entries(EXAMPLES).map(([k, v]) => <button key={k} className="chip" onClick={() => setText(v)}>{k}</button>)}
          <span className="spacer" />
          <button className="btn" disabled={!!busy || text.trim().length < 10} onClick={read}>Read my description</button>
        </div>
        {busy && <Busy text={busy} />}
        <ErrorBox error={error} />
      </div>

      {result && facts && (
        <>
          <div className="card">
            <div className="row">
              <h3>Redaction inspector</h3><span className="spacer" />
              <div className="seg">
                <button className={view === "raw" ? "on" : ""} onClick={() => setView("raw")}>Your description</button>
                <button className={view === "sent" ? "on" : ""} onClick={() => setView("sent")}>Sent to the AI</button>
              </div>
            </div>
            <p className="muted">Redaction runs first, in plain code, before any AI call. {result.redaction.items.length
              ? `${result.redaction.items.length} item(s) masked: ${Object.entries(result.redaction.counts).map(([k, v]) => `${v} ${k}`).join(", ")}.`
              : "No personal identifiers found."} Your original text stays in this browser tab.</p>
            {view === "sent"
              ? <pre className="sent"><Redacted text={result.redaction.sent_to_ai} /></pre>
              : <pre className="sent raw">{text}</pre>}
          </div>

          <div className="card">
            <h2>2 · Confirm your business profile</h2>
            <p className="muted">The AI extracted these facts. It leaves a fact empty when your text didn't say it, so the app asks instead of guessing. Fix anything wrong before saving.</p>
            {result.unclear?.length > 0 && <div className="alert alert-warn">AI was unsure about: {result.unclear.join("; ")}</div>}
            <Warnings warnings={preview?.warnings} />
            <FactsForm facts={facts} onChange={setFacts} sectors={sectors} missing={missing} />
            {preview?.questions.length > 0 && (
              <div className="questions">
                <b>Follow-up questions ({preview.questions.length})</b>: answering these decides {preview.need_info.length} more approval(s).
                <ul>{preview.questions.map((q) => <li key={q.fact}>{q.question}</li>)}</ul>
              </div>
            )}
            {preview && (
              <p className="muted">Live preview: <b>{preview.applies.length}</b> approvals apply, <b>{preview.need_info.length}</b> need more info,
                total ≈ <b>{preview.total_days}</b> days{preview.total_is_estimate ? " (estimate)" : ""}.</p>
            )}
            <div className="row">
              <input className="grow" placeholder="Name this case, e.g. Sneha's bakery" value={name} onChange={(e) => setName(e.target.value)} />
              <button className="btn" disabled={!!busy} onClick={save}>Confirm & save</button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
