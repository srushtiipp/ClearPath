const STEPS = [
  ["Describe your business", "In plain words. Names, PAN and phone numbers are removed before the AI reads it."],
  ["Rules decide", "Plain code checks your facts against a sourced rule book. The AI never decides."],
  ["See the order to file", "What can run in parallel, and which approval to start first."],
  ["Check your documents", "Mismatched names and addresses are caught on your own machine."],
];

export default function Landing() {
  return (
    <section className="hero">
      <div>
        <h1>Know every approval your business needs, and the order to file them.</h1>
        <p>ClearPath finds the licences and registrations that apply to a business in Maharashtra, shows the source for each one, and plans which to start first.</p>
        <div className="row">
          <a className="btn btn-lg" href="#start">Start a plan</a>
          <span className="trust">Guidance with sources, not legal approval. Confirm with the department before filing.</span>
        </div>
      </div>
      <ol className="route">
        {STEPS.map(([t, s]) => <li key={t}><b>{t}</b><span>{s}</span></li>)}
      </ol>
    </section>
  );
}
