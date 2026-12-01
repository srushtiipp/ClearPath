import { useState } from "react";

const SECTIONS = [
  {
    id: "fssai",
    label: "FSSAI Food Safety",
    title: "FSSAI Food Safety Licensing (2026 Tiers)",
    summary: "Three-tier regulatory framework based on turnover and production capacity.",
    items: [
      {
        tier: "Registration (Basic)",
        threshold: "Annual turnover up to Rs 12 Lakh",
        details:
          "Applicable for petty food business operators, home-based bakeries, hawkers, and small canteens. Instant online registration with Rs 100 annual fee.",
      },
      {
        tier: "State Licence",
        threshold: "Annual turnover Rs 12 Lakh – Rs 20 Crore",
        details:
          "Applies to standard manufacturing units, restaurants, packaged food units, and regional distributors operating in Maharashtra.",
      },
      {
        tier: "Central Licence",
        threshold: "Annual turnover above Rs 20 Crore or multi-state operations",
        details:
          "Mandatory for large-scale food processors, 100% export-oriented units, and businesses selling across multiple states or on large e-commerce platforms.",
      },
    ],
  },
  {
    id: "mpcb",
    label: "MPCB Pollution Consents",
    title: "MPCB Pollution Consents (Maharashtra)",
    summary: "MPCB classifies industries into White, Green, Orange, and Red based on Pollution Index (PI).",
    items: [
      {
        tier: "White Category (PI 1–20)",
        threshold: "Non-polluting industries",
        details:
          "No Consent to Establish (CTE) or Operate (CTO) required. Only a simple self-declaration intimation to MPCB.",
      },
      {
        tier: "Green Category (PI 21–40)",
        threshold: "Low pollution — bakery, flour mills, light garment assembly",
        details:
          "Simplified CTE and CTO granted within 30–45 days. Expedited review under Maharashtra single window.",
      },
      {
        tier: "Orange Category (PI 41–59)",
        threshold: "Medium pollution — food canning, dairy processing, pharmaceuticals",
        details:
          "Requires comprehensive effluent and air treatment plans, site inspection, and valid water and power bills.",
      },
      {
        tier: "Red Category (PI 60+)",
        threshold: "High pollution — distilleries, chemical manufacturing, tanneries",
        details:
          "Strict environmental clearance, public consultation where applicable, and continuous emission monitoring.",
      },
    ],
  },
  {
    id: "osh",
    label: "Shops Act vs Factory Act",
    title: "Shops Act vs Factory Act (OSH Code 2020)",
    summary:
      "Premises and employment thresholds determine whether you fall under Municipal Shops Act or DISHE Factory Rules.",
    items: [
      {
        tier: "Shops & Establishments Intimation",
        threshold: "Fewer than 10 workers",
        details:
          "Under the Maharashtra Shops Act amendment, establishments with fewer than 10 employees do not require a licence — only an online intimation receipt (no renewal needed).",
      },
      {
        tier: "Establishment Registration",
        threshold: "10 or more workers",
        details:
          "Formal registration certificate required within 30 days of commencement, valid for 1–10 years.",
      },
      {
        tier: "Factory Licence (DISHE)",
        threshold: "10+ workers using power, or 20+ workers without power in manufacturing",
        details:
          "Requires Directorate of Industrial Safety & Health (DISH) plan approval before construction and an operating licence before manufacturing begins.",
      },
    ],
  },
  {
    id: "statutory",
    label: "Taxes & Social Security",
    title: "Taxes & Social Security — EPF, ESIC, Professional Tax",
    summary: "Mandatory registrations triggered by headcount and turnover.",
    items: [
      {
        tier: "GST Registration",
        threshold: "Turnover above Rs 40 Lakh (Goods) or Rs 20 Lakh (Services/Maharashtra)",
        details:
          "Voluntary registration is available for claiming Input Tax Credit (ITC) or selling on online marketplaces (Amazon, Flipkart, Swiggy, Zomato).",
      },
      {
        tier: "Professional Tax (PTEC and PTRC)",
        threshold: "All businesses in Maharashtra",
        details:
          "PTEC is paid by the company or proprietor (Rs 2,500/year). PTRC is required to deduct and remit tax from employees earning above Rs 7,500/month.",
      },
      {
        tier: "ESIC and EPF",
        threshold: "ESIC: 10+ employees earning up to Rs 21,000/month. EPF: 20+ employees",
        details:
          "Provides medical insurance (ESIC) and retirement pension benefits (EPF). Shram Suvidha portal provides unified registration.",
      },
    ],
  },
];

export default function Guidelines() {
  const [activeId, setActiveId] = useState(SECTIONS[0].id);
  const sec = SECTIONS.find((s) => s.id === activeId) || SECTIONS[0];

  return (
    <div className="stack fade-in">
      <div className="card">
        <div className="row">
          <div>
            <h2>Maharashtra Regulatory &amp; Compliance Guidelines</h2>
            <p className="muted" style={{ margin: 0 }}>
              Practical breakdown of approval thresholds, legal triggers, and government rules in Maharashtra.
            </p>
          </div>
          <span className="spacer" />
          <span className="badge b-blue">Verified November 2026</span>
        </div>
      </div>

      <div className="guidelines-layout">
        {/* left nav */}
        <div className="card" style={{ padding: "12px 10px", display: "flex", flexDirection: "column", gap: 4 }}>
          <div className="small muted" style={{ marginBottom: 6, padding: "0 4px", fontWeight: 600, letterSpacing: ".04em", textTransform: "uppercase", fontSize: 11 }}>
            Regulatory Chapters
          </div>
          {SECTIONS.map((s) => (
            <button
              key={s.id}
              className={`guidelines-nav-btn${s.id === activeId ? " active" : ""}`}
              onClick={() => setActiveId(s.id)}
            >
              {s.label}
            </button>
          ))}
        </div>

        {/* right content */}
        <div className="stack">
          <div className="card">
            <h3 style={{ marginBottom: 2 }}>{sec.title}</h3>
            <p className="muted small" style={{ margin: "0 0 16px" }}>{sec.summary}</p>
            <div className="stack" style={{ gap: 10 }}>
              {sec.items.map((item, i) => (
                <div key={i} className="guideline-entry">
                  <div className="row" style={{ marginBottom: 6 }}>
                    <b style={{ color: "var(--navy)", fontSize: 14 }}>{item.tier}</b>
                    <span className="spacer" />
                    <span className="badge b-amber" style={{ maxWidth: 300, textAlign: "right", whiteSpace: "normal", lineHeight: 1.3, fontSize: 11.5 }}>{item.threshold}</span>
                  </div>
                  <p className="muted small" style={{ margin: 0, lineHeight: 1.55 }}>{item.details}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
