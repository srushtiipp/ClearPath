import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { Badge, Busy, ErrorBox, label } from "./common";

function Marked({ value, other }) {
  const ABBR = { rd: "road", nr: "near", opp: "opposite", apt: "apartments", apts: "apartments", bldg: "building" };
  const norm = (w) => { const x = w.toLowerCase().replace(/[^\w]/g, ""); return ABBR[x] || x; };
  const otherWords = new Set((other || "").split(/\s+/).map(norm));
  return <>{value.split(/(\s+)/).map((w, i) =>
    w.trim() && other != null && !otherWords.has(norm(w))
      ? <mark key={i} className="diff-tok">{w}</mark>
      : <span key={i}>{w}</span>)}</>;
}

const guessType = (name) =>
  /mark|grade|score|result|transcript/i.test(name) ? "student_marksheet"
  : /degree|diploma|cert/i.test(name) ? "degree_certificate"
  : /rent|lease|licen/i.test(name) ? "premises_proof"
  : /bill|electric|utility/i.test(name) ? "address_proof"
  : /noc/i.test(name) ? "owner_noc"
  : /pan|aadhaar|id/i.test(name) ? "identity_proof"
  : "student_marksheet";

function fmtSize(bytes) {
  if (!bytes) return "0 B";
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}

export default function Documents({ caseId, facts, required = [], onChecked }) {
  const [rows, setRows] = useState([]);
  const [res, setRes] = useState(null);
  const [storedDocs, setStoredDocs] = useState([]);
  const [samples, setSamples] = useState([]);
  const [ocrEngine, setOcrEngine] = useState(null);
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const fileInputRef = useRef(null);

  const loadStored = () => {
    if (caseId != null) {
      api.getDocuments(caseId).then((data) => {
        setStoredDocs(data.stored_files || []);
      }).catch(() => {});
    }
  };

  useEffect(() => {
    api.samples().then(setSamples).catch(() => {});
    api.ocrStatus().then(setOcrEngine).catch(() => {});
    loadStored();
  }, [caseId]);

  const types = [
    ...new Set([
      ...(required || []),
      "student_marksheet",
      "degree_certificate",
      "transcript",
      "premises_proof",
      "address_proof",
      "owner_noc",
      "identity_proof",
    ]),
  ];

  const setRow = (i, patch) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  const addFiles = (fileList) => {
    if (!fileList || fileList.length === 0) return;
    const fileArray = Array.from(fileList);
    setError("");
    setSuccess("");
    const newItems = fileArray.map((f) => ({
      file: f,
      type: guessType(f.name || ""),
    }));
    setRows((prev) => [...prev, ...newItems]);
  };

  async function check() {
    const ready = rows.filter((r) => r.file);
    if (!ready.length) return setError("Please choose or drop at least one PDF or image document first.");
    const form = new FormData();
    ready.forEach((r) => form.append("files", r.file));
    form.append("doc_types", JSON.stringify(ready.map((r) => r.type)));
    form.append("facts", JSON.stringify(facts || {}));
    if (caseId != null) form.append("case_id", String(caseId));

    setBusy(true);
    setError("");
    setSuccess("");
    try {
      const data = await api.checkDocuments(form);
      setRes(data);
      if (data.stored_files) {
        setStoredDocs(data.stored_files);
      }
      setRows([]); // clear upload queue once successfully submitted
      setSuccess(data.message || "Documents successfully uploaded, scanned via OCR, and verified.");
      onChecked?.();
    } catch (e) {
      setError(e.message || "Document upload or verification failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDeleteStored(filename) {
    if (!window.confirm(`Delete ${filename} from storage?`)) return;
    try {
      await api.deleteDocument(caseId, filename);
      loadStored();

      // Clear the analysis of the deleted document immediately
      setRes((prev) => {
        if (!prev) return null;
        const remainingDocs = (prev.documents || []).filter((d) => d.filename !== filename);
        if (remainingDocs.length === 0) {
          // If no documents remain in analysis, completely remove the analysis card
          return null;
        }
        // Filter out findings that were associated with this document
        const remainingFindings = (prev.findings || []).filter(
          (f) => f.a?.doc !== filename && f.b?.doc !== filename
        );
        return {
          ...prev,
          documents: remainingDocs,
          findings: remainingFindings,
          ok: remainingFindings.filter((f) => f.severity === "high").length === 0,
        };
      });

      setSuccess(`Deleted "${filename}" and cleared its analysis.`);
      onChecked?.();
    } catch (e) {
      setError(e.message || "Failed to delete file.");
    }
  }

  return (
    <div className="stack fade-in">
      <div className="card">
        <div className="row" style={{ marginBottom: 6 }}>
          <h3>Document Vault & Verification</h3>
          <span className="spacer" />
          {ocrEngine?.available ? (
            <span className="badge b-green" title={`Tesseract OCR ${ocrEngine.version} operational`}>
              Tesseract OCR Active (v{ocrEngine.version})
            </span>
          ) : (
            <span className="badge b-amber">OCR Checking...</span>
          )}
        </div>

        <p className="muted">
          Upload PDF marksheets, certificates, or compliance documents. Scanned image-based documents are processed locally with <b>Tesseract OCR</b>.
          Academic scores, roll numbers, arithmetic consistency, and cross-document identities are verified automatically in code.
        </p>

        {samples.length > 0 && (
          <p className="small" style={{ margin: "0 0 14px" }}>
            <b>Test samples available:</b>{" "}
            {samples.map((s) => (
              <a key={s} href={`/api/samples/${s}`} className="sample" download style={{ marginRight: 12 }}>
                {s}
              </a>
            ))}
          </p>
        )}

        {/* Dropzone with full clickable area and transparent native file input overlay */}
        <label
          className={`dropzone ${over ? "over" : ""}`}
          style={{
            display: "block",
            cursor: "pointer",
            position: "relative",
            minHeight: "110px",
            userSelect: "none",
          }}
          onDragOver={(e) => { e.preventDefault(); e.stopPropagation(); setOver(true); }}
          onDragLeave={(e) => { e.preventDefault(); e.stopPropagation(); setOver(false); }}
          onDrop={(e) => {
            e.preventDefault();
            e.stopPropagation();
            setOver(false);
            if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
              addFiles(e.dataTransfer.files);
            }
          }}
        >
          <div style={{ pointerEvents: "none" }}>
            <p style={{ margin: "0 0 4px", fontWeight: 500, fontSize: 15 }}>
              Drag and drop PDF or image documents here, or <span className="link" style={{ textDecoration: "underline", fontWeight: 600 }}>browse files</span>
            </p>
            <span className="small muted">Accepts digital & scanned .pdf, .png, .jpg, and .txt up to 10 MB per file</span>
          </div>

          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg,text/plain"
            multiple
            style={{
              position: "absolute",
              top: 0,
              left: 0,
              width: "100%",
              height: "100%",
              opacity: 0,
              cursor: "pointer",
            }}
            onClick={(e) => {
              // Reset value so selecting the same file again triggers onChange
              e.target.value = null;
            }}
            onChange={(e) => {
              if (e.target.files && e.target.files.length > 0) {
                addFiles(e.target.files);
              }
            }}
          />
        </label>

        {/* Selected files queued for upload */}
        {rows.length > 0 && (
          <div style={{
            marginTop: 16,
            padding: "16px 18px",
            background: "var(--soft)",
            borderRadius: "14px",
            border: "1.5px solid var(--line-strong)",
          }}>
            <div className="row" style={{ marginBottom: 10 }}>
              <h4 style={{ margin: 0, color: "var(--accent)" }}>
                Selected files ready to upload ({rows.length}):
              </h4>
              <span className="spacer" />
              <button
                className="link small"
                style={{ color: "var(--crit)", cursor: "pointer", fontWeight: 500 }}
                onClick={() => setRows([])}
              >
                Clear all
              </button>
            </div>

            {rows.map((r, i) => (
              <div
                key={i}
                className="doc-row"
                style={{
                  background: "var(--panel)",
                  padding: "10px 14px",
                  borderRadius: "10px",
                  margin: "8px 0",
                  border: "1px solid var(--line)",
                  display: "flex",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: 12,
                }}
              >
                <span className="small grow" style={{ fontWeight: 600, minWidth: "180px" }}>
                  {r.file.name} <span className="muted" style={{ fontWeight: 400 }}>({fmtSize(r.file.size)})</span>
                </span>
                <div className="row" style={{ gap: 8, alignItems: "center" }}>
                  <span className="small muted">Type:</span>
                  <select
                    className="doc-type-select"
                    value={r.type}
                    onChange={(e) => setRow(i, { type: e.target.value })}
                    style={{ padding: "6px 10px", borderRadius: "8px" }}
                  >
                    {types.map((t) => <option key={t} value={t}>{label(t)}</option>)}
                  </select>
                  <button
                    className="link small"
                    onClick={() => setRows(rows.filter((_, j) => j !== i))}
                    style={{ marginLeft: 6, color: "var(--crit)" }}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}

            <div className="row" style={{ marginTop: 14 }}>
              <span className="spacer" />
              <button
                className="btn"
                disabled={busy}
                onClick={check}
                style={{ padding: "10px 22px", fontSize: 14, fontWeight: 600 }}
              >
                {busy ? "Executing OCR & Checking..." : "Upload & Run OCR Verification"}
              </button>
            </div>
          </div>
        )}

        {busy && <Busy text="Rendering pages and executing Tesseract OCR engine on server…" />}
        {success && <div className="alert alert-success" style={{ marginTop: 12 }}>{success}</div>}
        <ErrorBox error={error} />
      </div>

      {/* Permanently Stored Documents */}
      {caseId != null && storedDocs.length > 0 && (
        <div className="card">
          <div className="row" style={{ marginBottom: 10 }}>
            <h3>Stored Documents in Vault ({storedDocs.length})</h3>
            <span className="spacer" />
            <span className="badge b-green">Saved to Server</span>
          </div>
          <div className="overview-list">
            {storedDocs.map((doc) => (
              <div key={doc.id || doc.filename} className="case-tile" style={{ padding: "10px 14px", cursor: "default" }}>
                <div className="grow">
                  <div style={{ fontWeight: 600, fontSize: 14 }}>{doc.filename}</div>
                  <div className="sub" style={{ marginTop: 2 }}>
                    Type: <b>{label(doc.doc_type)}</b> · Size: {fmtSize(doc.file_size)} · Uploaded {new Date(doc.created_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}
                  </div>
                </div>
                <div className="row" style={{ gap: 10 }}>
                  <a
                    className="btn btn-sm btn-ghost"
                    href={`/api/documents/file/${caseId}/${encodeURIComponent(doc.filename)}`}
                    target="_blank"
                    rel="noreferrer"
                    style={{ textDecoration: "none" }}
                  >
                    View / Download
                  </a>
                  <button
                    className="btn-link-danger small"
                    onClick={() => handleDeleteStored(doc.filename)}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Verification Results */}
      {res && (
        <div className="card">
          <div className="row">
            <h3>Verification Findings</h3>
            <span className="spacer" />
            {res.ok
              ? <Badge kind="green">All Consistent</Badge>
              : <Badge kind="red">{res.findings?.length || 0} Issue(s) Flagged</Badge>}
            <button
              className="btn btn-sm btn-ghost"
              style={{ marginLeft: 8, fontSize: 12, padding: "3px 9px", cursor: "pointer" }}
              onClick={() => setRes(null)}
              title="Close and clear this analysis card"
            >
              Clear Analysis
            </button>
          </div>

          {res.errors && res.errors.map((e, i) => (
            <div key={i} className="alert alert-warn" style={{ margin: "10px 0" }}>{e}</div>
          ))}

          {res.documents && res.documents.map((d) => (
            <div key={d.filename} style={{ margin: "14px 0", paddingBottom: 12, borderBottom: "1px solid var(--line)" }}>
              <div className="row" style={{ marginBottom: 8 }}>
                <span style={{ fontWeight: 600, fontSize: 15 }}>{d.filename}</span>
                <span className="muted small">· {label(d.doc_type)}</span>
                <span className="spacer" />
                {d.ocr_info?.ocr_used ? (
                  <span className={`ocr-pill ${d.ocr_info.ocr_confidence >= 75 ? "high" : "scanned"}`}>
                    Scanned (Tesseract OCR: {d.ocr_info.ocr_confidence}%)
                  </span>
                ) : (
                  <span className="ocr-pill">
                    Digital Text Layer (100%)
                  </span>
                )}
                {d.ocr_info?.content_type === "mixed" && (
                  <span className="ocr-pill scanned">Mixed PDF ({d.ocr_info.total_pages} pages)</span>
                )}
              </div>

              {/* Student Marksheet & Academic Details Card */}
              {d.student_info && Object.keys(d.student_info).length > 0 && (
                <div className="student-card">
                  <div className="row">
                    <h4 style={{ margin: 0, color: "var(--accent)" }}>Extracted Academic Information</h4>
                    <span className="spacer" />
                    {d.validation?.is_valid ? (
                      <span className="badge b-green">Arithmetic Valid</span>
                    ) : (
                      <span className="badge b-red">Inconsistency Flagged</span>
                    )}
                  </div>

                  <div className="student-grid">
                    {d.student_info.student_name && (
                      <div className="student-field">
                        <span className="lbl">Student Name</span>
                        <span className="val">{d.student_info.student_name}</span>
                      </div>
                    )}
                    {d.student_info.roll_no && (
                      <div className="student-field">
                        <span className="lbl">Roll / Seat No</span>
                        <span className="val mono">{d.student_info.roll_no}</span>
                      </div>
                    )}
                    {d.student_info.reg_no && (
                      <div className="student-field">
                        <span className="lbl">Registration / PRN</span>
                        <span className="val mono">{d.student_info.reg_no}</span>
                      </div>
                    )}
                    {d.student_info.institution && (
                      <div className="student-field">
                        <span className="lbl">Institution / Board</span>
                        <span className="val">{d.student_info.institution}</span>
                      </div>
                    )}
                    {d.student_info.exam_name && (
                      <div className="student-field">
                        <span className="lbl">Examination / Degree</span>
                        <span className="val">{d.student_info.exam_name}</span>
                      </div>
                    )}
                    {d.student_info.academic_year && (
                      <div className="student-field">
                        <span className="lbl">Academic Year / Session</span>
                        <span className="val">{d.student_info.academic_year}</span>
                      </div>
                    )}
                    {d.student_info.issue_date && (
                      <div className="student-field">
                        <span className="lbl">Issue / Result Date</span>
                        <span className="val">{d.student_info.issue_date}</span>
                      </div>
                    )}
                  </div>

                  {/* Marks & Performance Highlight */}
                  {(d.student_info.marks_obtained != null || d.student_info.percentage != null) && (
                    <div className="marks-highlight">
                      {d.student_info.marks_obtained != null && d.student_info.total_marks != null && (
                        <div className="stat">
                          <span className="stat-val">{d.student_info.marks_obtained} / {d.student_info.total_marks}</span>
                          <span className="stat-lbl">Marks Obtained / Maximum</span>
                        </div>
                      )}
                      {d.student_info.percentage != null && (
                        <div className="stat">
                          <span className="stat-val">{d.student_info.percentage}%</span>
                          <span className="stat-lbl">Stated Percentage</span>
                        </div>
                      )}
                      {d.student_info.calculated_percentage != null && (
                        <div className="stat">
                          <span className="stat-val">{d.student_info.calculated_percentage}%</span>
                          <span className="stat-lbl">Calculated Ratio</span>
                        </div>
                      )}
                      {d.student_info.grade && (
                        <div className="stat">
                          <span className="stat-val">{d.student_info.grade}</span>
                          <span className="stat-lbl">Grade / Division</span>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Validation Checks Checklist */}
                  {d.validation?.checks && d.validation.checks.length > 0 && (
                    <div style={{ marginTop: 12 }}>
                      <span className="small muted" style={{ fontWeight: 600 }}>Validation Checks:</span>
                      {d.validation.checks.map((c, ci) => (
                        <div
                          key={ci}
                          className={`check-pill ${c.passed ? (c.severity === "info" ? "pass" : "warn") : "fail"}`}
                        >
                          {c.message}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Standard Key-Value Fields (Business / Identity) */}
              {d.fields && Object.keys(d.fields).length > 0 && (
                <div className="field-chips" style={{ marginTop: 6 }}>
                  {Object.entries(d.fields).map(([k, v]) => (
                    <span key={k}><b>{k.replace("_", " ")}:</b> {v}</span>
                  ))}
                </div>
              )}
            </div>
          ))}

          {/* Cross-Document Mismatch Findings */}
          {res.findings && res.findings.map((f, i) => (
            <div key={i} className={`finding sev-${f.severity}`}>
              <b>{f.kind.replaceAll("_", " ")}</b> — {f.message}
              {f.similarity != null && <span className="muted"> (similarity {f.similarity}%)</span>}
              {f.a && (
                <div className="pair">
                  <div><span className="doc">{f.a.doc}</span><Marked value={String(f.a.value)} other={f.b?.value ? String(f.b.value) : null} /></div>
                  {f.b && <div><span className="doc">{f.b.doc}</span><Marked value={String(f.b.value)} other={String(f.a.value)} /></div>}
                </div>
              )}
            </div>
          ))}

          {res.missing?.length > 0 && (
            <div className="alert alert-warn" style={{ marginTop: 14 }}>
              <b>Required documents still missing:</b> {res.missing.map(label).join(", ")}
            </div>
          )}

          {/* Authenticity Notice */}
          <div className="auth-disclaimer">
            <div>
              <b>Authenticity Notice & Limitation:</b>
              <p style={{ margin: "4px 0 0", fontSize: 13, lineHeight: 1.5 }}>
                {res.authenticity_notice ||
                  "Automated OCR extracts and verifies internal mathematical consistency within uploaded documents. It does not verify official authenticity against university registrars, state education boards, or government repositories (DigiLocker / National Academic Depository)."}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
