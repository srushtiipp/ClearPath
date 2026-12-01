const fmtDate = (d) => new Date(d).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });

export default function Overview({ cases, onOpenCase, onNewCase, onNavigate, registry, onDeleteCase }) {
  const covered = registry?.sectors?.filter((s) => s.status === "covered").length;
  return (
    <div className="stack fade-in">
      <div>
        <h1>Your approval plans</h1>
        <p className="muted" style={{ margin: "12px 0 22px", maxWidth: 580 }}>
          Describe a business in plain words. ClearPath works out which approvals apply, the order to file them in,
          and shows the source for every one.
        </p>
        <button className="btn btn-lg" onClick={onNewCase}>Plan a new business</button>
      </div>

      <div className="legal-note" role="note">
        <span><b>Guidance, not legal approval.</b> ClearPath gives sourced guidance and preparation support. Confirm each requirement with the issuing authority before you file.</span>
      </div>

      {cases.length === 0 ? (
        <div className="card empty-state">
          <h3>Nothing here yet</h3>
          <p className="muted small" style={{ maxWidth: 400, margin: "0 auto" }}>Your first plan takes a minute: write a few sentences about the business and confirm what we understood.</p>
        </div>
      ) : (
        <div className="card">
          <h3>Saved cases</h3>
          <div className="overview-list">
            {cases.map((c) => (
              <div key={c.id} className="case-tile" onClick={() => onOpenCase(c.id)}>
                <div className="grow">
                  <h4>{c.name}</h4>
                  <div className="sub">Version {c.version} · changed {fmtDate(c.updated_at)}</div>
                </div>
                {onDeleteCase && (
                  <button className="btn-link-danger" title={`Delete ${c.name}`}
                          onClick={(e) => { e.stopPropagation(); onDeleteCase(c.id, c.name); }}>Delete</button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="card">
        <h3>How it works</h3>
        <div className="steps">
          <div><span className="step-num">1</span><h4>Describe</h4><p>Write a few sentences about the business. Names, PAN and phone numbers are removed before the AI reads anything.</p></div>
          <div><span className="step-num">2</span><h4>Confirm</h4><p>Check the facts we picked up. Anything missing is highlighted, and we ask instead of guessing.</p></div>
          <div><span className="step-num">3</span><h4>Follow the plan</h4><p>See which approvals apply, what can be filed together, and which one to start first.</p></div>
        </div>
      </div>

      <div className="card">
        <h3>What else is here</h3>
        <dl className="glossary">
          <div><dt><button className="link" onClick={() => onNavigate("rules")}>Rule book</button></dt>
            <dd>Every rule ClearPath uses, with its official source and whether a person has checked it.</dd></div>
          <div><dt><button className="link" onClick={() => onNavigate("schemes")}>Schemes</button></dt>
            <dd>Government subsidies and loan schemes for small businesses, with the conditions to qualify.</dd></div>
          <div><dt><button className="link" onClick={() => onNavigate("department")}>Department view</button></dt>
            <dd>For officials: shows how complete each application is and where approvals get stuck, using your saved cases.</dd></div>
          <div><dt>Sector rules</dt>
            <dd>Approvals that only apply to one industry, such as food processing, on top of those that apply to every business.</dd></div>
        </dl>
      </div>

      {registry && (
        <p className="small muted" style={{ margin: 0 }}>
          {registry.verified_count} of {registry.rule_count} rules have been checked by a person against the official page.
          {covered != null && ` Sector-specific rules are available for ${covered} of ${registry.sectors.length} sectors.`}
        </p>
      )}
    </div>
  );
}
