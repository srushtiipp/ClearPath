import { Badge, Source } from "./common";

const KIND = { eligible: "green", need_info: "amber", not_eligible: "grey" };

export default function Schemes({ schemes }) {
  return (
    <div className="stack">
      {schemes.map((s) => (
        <div key={s.id} className="card">
          <div className="row"><h3>{s.name}</h3><span className="spacer" /><Badge kind={KIND[s.status]}>{s.status.replace("_", " ")}</Badge></div>
          <p>{s.benefit}</p>
          {s.reasons.length > 0 && <div className="small">Matched: {s.reasons.join("; ")}</div>}
          {s.missing_facts.length > 0 && <div className="small">Needs: {s.missing_facts.join(", ")}</div>}
          <Source item={s} />
        </div>
      ))}
    </div>
  );
}
