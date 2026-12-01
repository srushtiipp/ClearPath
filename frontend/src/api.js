// All backend calls go through here.
const TIMEOUT_MS = 120000;

async function request(method, path, body, isForm = false) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  let res;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: isForm ? undefined : { "Content-Type": "application/json" },
      body: isForm ? body : body ? JSON.stringify(body) : undefined,
      signal: ctrl.signal,
    });
  } catch (e) {
    throw new Error(e.name === "AbortError" ? "Request timed out. Check the backend terminal." :
      "Cannot reach the backend. Is uvicorn running on port 8000?");
  } finally { clearTimeout(timer); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    throw new Error(typeof d === "string" ? d : Array.isArray(d) ? d.map((x) => x.msg).join("; ") : `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  registry: () => request("GET", "/registry"),
  schemes: () => request("GET", "/schemes"),
  extract: (text, existing_facts = null) => request("POST", "/intake/extract", { text, existing_facts }),
  plan: (facts) => request("POST", "/plan", facts),
  whatif: (facts, changes) => request("POST", "/whatif", { facts, changes }),
  cases: () => request("GET", "/cases"),
  createCase: (name, facts) => request("POST", "/cases", { name, facts }),
  getCase: (id) => request("GET", `/cases/${id}`),
  newVersion: (id, facts, note = "") => request("POST", `/cases/${id}/versions`, { facts, note }),
  deleteCase: (id) => request("DELETE", `/cases/${id}`),
  history: (id) => request("GET", `/cases/${id}/history`),
  tracker: (id) => request("GET", `/cases/${id}/tracker`),
  updateTracker: (id, ruleId, body) => request("PUT", `/cases/${id}/tracker/${ruleId}`, body),
  checkDocuments: (form) => request("POST", "/documents/check", form, true),
  getDocuments: (caseId) => request("GET", `/documents/${caseId}`),
  deleteDocument: (caseId, filename) => request("DELETE", `/documents/${caseId}/${encodeURIComponent(filename)}`),
  ocrStatus: () => request("GET", "/documents/ocr/status"),
  samples: () => request("GET", "/samples"),
  department: () => request("GET", "/department/dashboard"),
};
