"""
Generates the official 4-Person Project Contribution PDF Report for ClearPath.
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas
import sys

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawString(54, 36, "ClearPath Project — 4-Person Contribution & Code Distribution Report")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, page_str)
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.5)
        self.line(54, 48, 558, 48)
        self.restoreState()


def build_pdf(filename="docs/PROJECT_TEAM_CONTRIBUTIONS.pdf"):
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#0f766e"),
        spaceAfter=15,
    )
    h1_style = ParagraphStyle(
        "Heading1_Custom",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=14,
        spaceAfter=8,
    )
    h2_style = ParagraphStyle(
        "Heading2_Custom",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body_Custom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14.5,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6,
    )
    bullet_style = ParagraphStyle(
        "Bullet_Custom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#334155"),
        leftIndent=15,
        spaceAfter=4,
    )
    code_path_style = ParagraphStyle(
        "CodePath",
        parent=styles["Normal"],
        fontName="Courier-Bold",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0f766e"),
    )
    role_badge_style = ParagraphStyle(
        "RoleBadge",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#0f766e"),
    )

    story = []

    # Title & Header
    story.append(Paragraph("ClearPath System Architecture", title_style))
    story.append(Paragraph("Official 4-Person Contribution Division & Code Walkthrough Guide", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f766e"), spaceAfter=15))

    story.append(Paragraph(
        "This document details the exact 4-part architectural breakdown of the <b>ClearPath</b> project. "
        "It provides each team member with their assigned technical domain, the exact files they own and "
        "must open during the presentation, what each file does, the internal code functions to demonstrate, "
        "and clear talking points for the presentation. <b>Person 4 is assigned the frontend presentation tier "
        "which is visual, intuitive, and the easiest part to explain.</b>",
        body_style
    ))
    story.append(Spacer(1, 10))

    # Summary Allocation Table
    table_data = [
        [
            Paragraph("<b>Member</b>", body_style),
            Paragraph("<b>Assigned Domain & Role</b>", body_style),
            Paragraph("<b>Key Files to Open & Present</b>", body_style),
            Paragraph("<b>Difficulty Level</b>", body_style),
        ],
        [
            Paragraph("<b>Person 1</b>", body_style),
            Paragraph("Document Intelligence, Tesseract OCR Engine & Academic Marksheet Verification", body_style),
            Paragraph("ocr.py<br/>reader.py<br/>api/documents.py<br/>test_ocr_pipeline.py", code_path_style),
            Paragraph("Advanced<br/>(Computer Vision / OCR)", body_style),
        ],
        [
            Paragraph("<b>Person 2</b>", body_style),
            Paragraph("Compliance Logic, Approval DAG, Critical Path & Readiness Scoring", body_style),
            Paragraph("critical_path.py<br/>graph.py<br/>engine.py<br/>whatif.py<br/>readiness.py", code_path_style),
            Paragraph("Advanced<br/>(Graph Theory / PERT)", body_style),
        ],
        [
            Paragraph("<b>Person 3</b>", body_style),
            Paragraph("Privacy PII Masking, Gemini LLM Intake & Backend Data Persistence", body_style),
            Paragraph("redactor.py<br/>gemini.py<br/>session.py<br/>api/cases.py<br/>smoke_test.py", code_path_style),
            Paragraph("Moderate<br/>(Privacy / API / DB)", body_style),
        ],
        [
            Paragraph("<b>Person 4</b>", body_style),
            Paragraph("Frontend UI/UX, Dropzone Experience, Journey Plan & Styling", body_style),
            Paragraph("Documents.jsx<br/>Plan.jsx<br/>Tracker.jsx<br/>App.jsx<br/>styles.css", code_path_style),
            Paragraph("<b>Basic & Visual (Easy)</b><br/>(UI Components / Design)", body_style),
        ],
    ]

    t = Table(table_data, colWidths=[65, 175, 175, 89])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
    ]))
    story.append(t)
    story.append(Spacer(1, 15))

    # =========================================================================
    # PERSON 1 SECTION
    # =========================================================================
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=10))
    story.append(Paragraph("PERSON 1: Document Intelligence & OCR Verification Engineer", h1_style))
    story.append(Paragraph("<b>Domain:</b> Tesseract OCR Engine, In-Memory Page Rendering, Marksheet Extraction & Arithmetic Validation", role_badge_style))
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "<b>Role Overview:</b> Person 1 owns the document ingestion and optical character recognition (OCR) "
        "pipeline. When an applicant uploads a scanned marksheet or certificate, Person 1's code determines whether "
        "the page contains digital text or needs image OCR, runs Tesseract at 200 DPI in memory, extracts student marks "
        "and credentials, and mathematically verifies that obtained marks do not exceed total marks.",
        body_style
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Files to Open and Present:</b>", h2_style))

    p1_files = [
        ("clearpath/backend/app/documents/ocr.py",
         "The core OCR engine. Explain: (1) <code>get_tesseract_status()</code> detects the binary dynamically; "
         "(2) <code>process_document_ocr()</code> inspects each page—if character count >= 40 it uses digital text, otherwise renders 200 DPI Pixmap for Tesseract; "
         "(3) <code>extract_student_information()</code> parses student name, roll number, marks obtained, and total marks; "
         "(4) <code>validate_student_information()</code> asserts obtained <= total marks and checks percentage consistency."),
        ("clearpath/backend/app/documents/reader.py",
         "The high-level reader interface. Explain how <code>read_document_content()</code> safely catches exceptions and routes PDF and image files."),
        ("clearpath/backend/app/api/documents.py",
         "The multipart upload and vault API. Explain: (1) <code>check()</code> stores uploads permanently in <code>data/uploads/{case_id}</code>; "
         "(2) <code>delete_document()</code> removes files from disk/DB and automatically re-evaluates or clears the check summary."),
        ("clearpath/backend/tests/test_ocr_pipeline.py",
         "The comprehensive test suite. Run <code>pytest -v backend/tests/test_ocr_pipeline.py</code> live on screen to prove all 10 OCR scenarios pass."),
    ]

    for fpath, desc in p1_files:
        story.append(Paragraph(f"• <b>File:</b> <code>{fpath}</code>", bullet_style))
        story.append(Paragraph(f"  <i>What it does:</i> {desc}", bullet_style))
        story.append(Spacer(1, 4))

    story.append(Paragraph("<b>Exact Presentation Talking Script for Person 1:</b>", h2_style))
    story.append(Paragraph(
        "<i>\"I built the Document Intelligence and Tesseract OCR verification subsystem. Our biggest problem was that users upload "
        "both digital PDFs and low-resolution scanned image marksheets. In <code>ocr.py</code>, my code classifies each page on the fly. "
        "If it's digital, we extract text instantly with zero overhead. If it's a scan, we render it at 200 DPI in memory without writing temporary files, "
        "preprocess it with Pillow for contrast, and execute Tesseract 5.5 to extract student scores. My validation engine then mathematically verifies "
        "that obtained marks are less than total marks and checks for percentage discrepancies, catching forged or corrupted documents locally without sending "
        "any private files to external cloud APIs.\"</i>",
        body_style
    ))

    # =========================================================================
    # PERSON 2 SECTION
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("PERSON 2: Compliance Logic & Critical Path Engineer", h1_style))
    story.append(Paragraph("<b>Domain:</b> Rule Engine, Approval Dependency DAG, Critical Path Algorithm (PERT) & Readiness Scoring", role_badge_style))
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "<b>Role Overview:</b> Person 2 owns the mathematical brain of the regulatory engine. Regulatory procedures "
        "fail because businesses do not know which permits can run in parallel versus which are sequential blockers. "
        "Person 2 models statutory permits as a Directed Acyclic Graph (DAG) and solves the longest-path algorithm to calculate the critical path.",
        body_style
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Files to Open and Present:</b>", h2_style))

    p2_files = [
        ("clearpath/backend/app/planner/critical_path.py",
         "The Critical Path Method (CPM/PERT) solver. Explain: builds topological node levels and computes the longest sequential path of statutory approvals to find minimum elapsed calendar days to launch."),
        ("clearpath/backend/app/planner/graph.py",
         "The Dependency Graph constructor. Explain how it inspects prerequisite rules (e.g. MPCB CTE must precede Factory Licence) and constructs the Directed Acyclic Graph."),
        ("clearpath/backend/app/rules/engine.py",
         "The Rule Engine. Explain how it matches applicant profile facts against YAML legal conditions to determine which approvals apply."),
        ("clearpath/backend/app/planner/whatif.py",
         "The Differential Sandbox engine. Explain how it calculates the delta (+/- approvals and +/- days) when a user tests alternative premises or turnover."),
        ("clearpath/backend/app/planner/readiness.py",
         "The 0-100 Readiness Scoring algorithm. Explain the three weighted components: 40% profile completeness, 35% clean document verification, and 25% approval tracking."),
    ]

    for fpath, desc in p2_files:
        story.append(Paragraph(f"• <b>File:</b> <code>{fpath}</code>", bullet_style))
        story.append(Paragraph(f"  <i>What it does:</i> {desc}", bullet_style))
        story.append(Spacer(1, 4))

    story.append(Paragraph("<b>Exact Presentation Talking Script for Person 2:</b>", h2_style))
    story.append(Paragraph(
        "<i>\"I developed the Regulatory Rules Engine and Critical Path algorithms. In a real-world enterprise, a business faces 14 or more approvals. "
        "If you simply add their durations together, you get misleading timelines of over 200 days. In <code>graph.py</code> and <code>critical_path.py</code>, "
        "I built a Directed Acyclic Graph of approval dependencies and implemented the PERT longest-path algorithm. This distinguishes between approvals "
        "you can pursue simultaneously and the true sequential bottlenecks—such as MPCB Consent to Establish preceding the Factory Licence—giving the applicant "
        "an exact critical path of 90 days. I also built the What-If simulation engine and the 0–100 Readiness Score.\"</i>",
        body_style
    ))

    # =========================================================================
    # PERSON 3 SECTION
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("PERSON 3: Privacy, AI Intake & Backend Infrastructure Engineer", h1_style))
    story.append(Paragraph("<b>Domain:</b> PII Masking, Google Gemini AI Integration, REST API Routing & SQLite Persistence", role_badge_style))
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "<b>Role Overview:</b> Person 3 owns user privacy, cloud AI intake, and database architecture. When a user "
        "describes their business in conversational English, Person 3's code redacts all personal identifying information "
        "(names, PAN cards, phone numbers) before sending the text to Google Gemini, maps the response into typed Pydantic schemas, and manages SQLite persistence.",
        body_style
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Files to Open and Present:</b>", h2_style))

    p3_files = [
        ("clearpath/backend/app/privacy/redactor.py",
         "The Privacy Redactor. Explain: uses high-speed regex tokenizers to replace names, phone numbers, PAN cards, and Aadhaar numbers with anonymous tokens ([NAME_1], [PAN_1]) so zero PII ever leaves the server."),
        ("clearpath/backend/app/llm/gemini.py",
         "The Gemini Flash API connector. Explain: passes redacted text with structured Pydantic JSON schemas to extract business sector, employee count, and turnover."),
        ("clearpath/backend/app/db/session.py",
         "The SQLite Data Access Layer. Explain: manages foreign keys, connection pooling, and tables for <code>cases</code>, <code>profile_versions</code>, <code>tracker</code>, <code>doc_checks</code>, and <code>uploaded_documents</code>."),
        ("clearpath/backend/app/api/cases.py",
         "The Cases API controller. Explain: manages case creation, version snapshots, and readiness aggregation."),
        ("clearpath/scripts/smoke_test.py",
         "The System Smoke Test suite. Run <code>python scripts/smoke_test.py --ai</code> to demonstrate 32 passed end-to-end integration tests live."),
    ]

    for fpath, desc in p3_files:
        story.append(Paragraph(f"• <b>File:</b> <code>{fpath}</code>", bullet_style))
        story.append(Paragraph(f"  <i>What it does:</i> {desc}", bullet_style))
        story.append(Spacer(1, 4))

    story.append(Paragraph("<b>Exact Presentation Talking Script for Person 3:</b>", h2_style))
    story.append(Paragraph(
        "<i>\"I architected the Privacy-Preserving Intake pipeline, AI extraction, and database persistence. Users often input unstructured text containing sensitive "
        "data like PAN cards and personal mobile numbers. In <code>redactor.py</code>, my code sanitizes the narrative locally before it reaches Google Gemini. "
        "In <code>gemini.py</code>, we use structured Pydantic schemas to reliably extract facts like employee count and power consumption. In <code>session.py</code>, "
        "I designed the relational SQLite schema that tracks case versions, live tracker approvals, and uploaded document metadata with full transactional integrity.\"</i>",
        body_style
    ))

    # =========================================================================
    # PERSON 4 SECTION (EASY & VISUAL)
    # =========================================================================
    story.append(PageBreak())
    story.append(Paragraph("PERSON 4: Frontend UI/UX & Application Experience (Basic & Visual)", h1_style))
    story.append(Paragraph("<b>Domain:</b> React User Interface, Document Dropzone Experience, Journey Plan Visualization & Design System", role_badge_style))
    story.append(Spacer(1, 6))

    story.append(Paragraph(
        "<b>Role Overview (Easiest Part):</b> Person 4 owns the visual presentation and frontend user experience. "
        "Person 4 explains how the web application looks, how users interact with the dropzone, how files are selected "
        "and displayed in cards, and how the Journey Plan and Tracker are visually rendered. <b>This part requires no complex "
        "algorithms—it is visual, intuitive, and easy to explain while demonstrating the live browser interface.</b>",
        body_style
    ))
    story.append(Spacer(1, 6))

    story.append(Paragraph("<b>Files to Open and Present:</b>", h2_style))

    p4_files = [
        ("clearpath/frontend/src/components/Documents.jsx",
         "The Document Vault UI. Explain: (1) The clickable dropzone where users drag or browse PDF files; "
         "(2) The queued files card showing file names, formatted sizes (KB/MB), and document type selectors; "
         "(3) The stored vault list where users view or delete saved files; "
         "(4) The Extracted Academic Information scorecard displaying student name, marks, percentages, and validation check pills; "
         "(5) The instant analysis clearance when a file is deleted."),
        ("clearpath/frontend/src/components/Plan.jsx",
         "The Journey Plan Visualizer. Explain: renders the calculated permit levels, highlights the critical path badges in terracotta, and lists required documents."),
        ("clearpath/frontend/src/components/Tracker.jsx",
         "The Milestone Tracker UI. Explain: provides interactive status buttons (Not Started, Applied, In Review, Granted) allowing users to log submission dates."),
        ("clearpath/frontend/src/App.jsx & api.js",
         "The Navigation and State Controller. Explain: houses the sidebar navigation tabs (Plan, What-if, Documents, Tracker, Profile) and makes clean fetch requests to the backend."),
        ("clearpath/frontend/src/styles.css",
         "The Custom Design System. Explain: the paper-warm palette, typography hierarchy, card components, and responsive grid layout."),
    ]

    for fpath, desc in p4_files:
        story.append(Paragraph(f"• <b>File:</b> <code>{fpath}</code>", bullet_style))
        story.append(Paragraph(f"  <i>What it does:</i> {desc}", bullet_style))
        story.append(Spacer(1, 4))

    story.append(Paragraph("<b>Exact Presentation Talking Script for Person 4:</b>", h2_style))
    story.append(Paragraph(
        "<i>\"I designed and implemented the React frontend and user experience. My goal was to take complex regulatory data and OCR analysis and present "
        "it in a clean, calm, and accessible interface. In <code>Documents.jsx</code>, I built the native drag-and-drop zone with immediate file snapshotting, "
        "a queued upload card showing file sizes, and the Academic Scorecard that displays the student's marks ratio and green verification pills. "
        "In <code>Plan.jsx</code> and <code>Tracker.jsx</code>, I created the visual permit roadmap and live progress tracking. In <code>styles.css</code>, "
        "I implemented our custom paper-warm aesthetic with zero distracting clutter, ensuring the user always knows what permit to do next and can clearly inspect their document status.\"</i>",
        body_style
    ))

    # =========================================================================
    # PRESENTATION FLOW GUIDE
    # =========================================================================
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=10))
    story.append(Paragraph("Recommended Presentation Order (10-15 Minutes Total)", h1_style))
    story.append(Paragraph(
        "<b>Step 1 (Person 4 - 3 mins):</b> Starts the presentation by showing the live web application in the browser at <code>http://localhost:5173</code>. "
        "Walks through the navigation tabs, demonstrates the Overview, Plan, and the clean UI layout.<br/>"
        "<b>Step 2 (Person 3 - 3 mins):</b> Explains Intake: how user text is received, opens <code>redactor.py</code> to show PII masking, and demonstrates the SQLite database in <code>session.py</code>.<br/>"
        "<b>Step 3 (Person 2 - 3 mins):</b> Opens <code>critical_path.py</code> and <code>graph.py</code>. Explains how the DAG is computed and why the critical path is 90 days rather than a naive sum of days.<br/>"
        "<b>Step 4 (Person 1 - 4 mins):</b> The Grand Finale. Uploads a sample PDF marksheet in the browser. Opens <code>ocr.py</code> and <code>test_ocr_pipeline.py</code> to show Tesseract OCR running, "
        "marks extraction, and arithmetic validation. Shows deleting the file and clearing the analysis.",
        body_style
    ))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF: {filename}")

if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else "docs/PROJECT_TEAM_CONTRIBUTIONS.pdf"
    build_pdf(out_path)
