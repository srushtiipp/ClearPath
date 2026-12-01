import { Badge } from "./common";

// The rule book: sectors and every rule with its source and verification status.
export default function Registry({ registry }) {
  if (!registry) return null;
  return (
    <div className="stack">
      <div className="card">
        <h2>Rule book</h2>
        <p className="muted">Snapshot {registry.snapshot_date}. {registry.rule_count} rules, {registry.verified_count} verified against an official page.
          Mode: {registry.strict_verified ? "production (unverified rules ignored)" : "demo (unverified rules shown with a badge)"}.</p>
      </div>
      <div className="card">
        <h3>Sector registry</h3>
        <table className="table"><tbody>
          {registry.sectors.map((s) => (
            <tr key={s.key}><td>{s.name}</td><td className="muted">NIC {s.nic_division}</td>
              <td>{s.status === "covered" ? <Badge kind="green">covered</Badge> : <Badge kind="grey">rules not yet added</Badge>}</td></tr>
          ))}
        </tbody></table>
      </div>
      <div className="card">
        <h3>Rules</h3>
        <table className="table"><tbody>
          {registry.rules.map((r) => (
            <tr key={r.id}><td className="mono">{r.id}</td><td>{r.name}</td><td>{r.layer}{r.sector !== "all" ? ` · ${r.sector}` : ""}</td>
              <td>{r.verified ? <Badge kind="green">verified</Badge> : <Badge kind="amber">needs official check</Badge>}</td>
              <td><a href={r.source} target="_blank" rel="noreferrer">source</a></td></tr>
          ))}
        </tbody></table>
      </div>
    </div>
  );
}
