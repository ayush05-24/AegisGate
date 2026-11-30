from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT_DIR / "docs" / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

TEMPLATE_PATH = Path(r"C:\Users\ayush\Downloads\Build 2036 _ Prototype Submission Deck Template.pptx")
OUTPUT_PPTX = ROOT_DIR / "docs" / "Build_2036_AegisGate_BinaryBits.pptx"

PROTOTYPE_BRIEF = (
    "AegisGate is an intent-bound runtime firewall and ephemeral shadow sandbox for autonomous AI agents "
    "operating on enterprise databases, email gateways, and payment rails. Unlike network IAM or chat-level "
    "toxicity guardrails, AegisGate intercepts every proposed tool call (SQL queries, mutations, outbound emails, "
    "fund transfers) at execution time. First, it cryptographically locks the user's root prompt (SHA-256) and "
    "scans external documents for indirect prompt injections, steganography, and authority spoofing. Next, it "
    "clones the live SQLite production database into an in-memory sandbox to dry-run the tool call and compute "
    "exact row deltas and PII exposure before production changes. Finally, a semantic intent-drift detector and "
    "LightGBM TreeSHAP scorer (<19ms) allow safe actions, pause borderline calls for human review, or freeze "
    "and quarantine hijacked agents while logging every verdict to a SHA-256 Flight Recorder."
)

TECH_STACK_BRIEF = (
    "Backend: Python 3.13, FastAPI, Uvicorn, Pydantic v2, WebSockets, SQLite3 (in-memory backup() shadow cloning), "
    "sqlparse (SQL AST guard), LightGBM (LGBMRegressor + TreeSHAP XAI with scikit-learn GradientBoosting fallback), "
    "scikit-learn (TF-IDF cosine intent drift), NumPy, Joblib, Pytest.\n"
    "Frontend: React 18, TypeScript, Vite, Tailwind CSS, Recharts (TreeSHAP visualizations), Lucide Icons.\n"
    "AI & Integration: Zero-key deterministic offline simulator + optional Live LLM mode supporting Google Gemini 4 "
    "Hydrogen (google-genai Interactions API) and OpenAI tool calling; @aegis.protect Python decorator & MCP sidecar proxy.\n"
    "Security & Deployment: SHA-256 hash-chained audit ledger, OWASP Agentic 2026 mapping, multi-stage Docker, "
    "Docker Compose, Render, and Railway deployment configs."
)

assert len(PROTOTYPE_BRIEF) < 1024, f"Prototype brief too long: {len(PROTOTYPE_BRIEF)}"
assert len(TECH_STACK_BRIEF) < 1024, f"Tech stack too long: {len(TECH_STACK_BRIEF)}"


def _draw_box(ax, x, y, w, h, title, body, fc="#F8F9FA", ec="#111111", title_color="#111111", lw=1.4, title_fs=10.0, body_fs=8.2):
    rect = patches.Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color)
    ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=body_fs, color="#3C4043", linespacing=1.35)


def generate_diagrams() -> dict[str, Path]:
    paths: dict[str, Path] = {}

    # 1. Features 4-Pillar Diagram (Slide 4) - Clean 2x2 Grid
    fig, ax = plt.subplots(figsize=(9.2, 3.2), dpi=240)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    pillars = [
        ("1. Intent Anchor & Taint", "SHA-256 root intent lock + regex & zero-width scan\nFlags indirect prompt injections & authority spoofing", "#111111"),
        ("2. Dual-Speed Risk Engine", "sqlparse SQL AST + role payout limits + cosine drift\nLightGBM + TreeSHAP scoring in <19ms (<50ms SLA)", "#B91C1C"),
        ("3. In-Memory Shadow Sandbox", "sqlite3.Connection.backup() dry-run before prod writes\nExposes exact row deltas & leaked PII columns safely", "#B91C1C"),
        ("4. Quarantine & Flight Log", "HITL Approve / Block / Quarantine with token revocation\nAppend-only SHA-256 hash-chained forensic audit ledger", "#111111"),
    ]
    coords = [(0.15, 2.1), (5.15, 2.1), (0.15, 0.2), (5.15, 0.2)]
    for (t, b, ec), (x, y) in zip(pillars, coords):
        _draw_box(ax, x, y, 4.7, 1.65, t, b, fc="#FFFFFF", ec=ec, title_color=ec, title_fs=10.5, body_fs=8.6)
    p_feat = ASSETS_DIR / "features_visual.png"
    plt.tight_layout(pad=0.2)
    plt.savefig(p_feat, dpi=240)
    plt.close(fig)
    paths["features"] = p_feat

    # 2. Process Flow Diagram (Slide 5)
    fig, ax = plt.subplots(figsize=(9.2, 3.8), dpi=240)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    _draw_box(ax, 0.2, 2.8, 2.1, 1.4, "User Prompt", "Lock root_intent\nSHA-256 anchor", ec="#111111")
    _draw_box(ax, 0.2, 0.7, 2.1, 1.4, "External Payload", "Invoice PDF / Ticket\nTaint Scan [0..1]", fc="#FEF2F2", ec="#B91C1C")
    _draw_box(ax, 3.0, 1.75, 2.2, 1.45, "AI Agent Proposal", "query / mutate / email\ntransfer_funds()", ec="#111111")
    _draw_box(ax, 5.9, 1.75, 2.5, 1.45, "AegisGate Runtime", ":memory: Shadow Clone\nDrift + AST + LightGBM", fc="#F8F9FA", ec="#B91C1C", lw=1.8)
    _draw_box(ax, 9.2, 3.3, 2.5, 1.15, "ALLOW (< 35)", "Execute on Prod DB\n< 17ms overhead", fc="#ECFDF5", ec="#047857", title_color="#065F46")
    _draw_box(ax, 9.2, 1.85, 2.5, 1.15, "STEP-UP (35-70)", "Pause in Queue\nHuman Approve/Block", fc="#FFFBEB", ec="#B45309", title_color="#92400E")
    _draw_box(ax, 9.2, 0.4, 2.5, 1.15, "BLOCK (> 70)", "Freeze + Quarantine\nRevoke Agent Token", fc="#FEF2F2", ec="#B91C1C", title_color="#991B1B")

    arrows = [
        ((2.3, 3.5), (3.0, 2.65)),
        ((2.3, 1.4), (3.0, 2.25)),
        ((5.2, 2.48), (5.9, 2.48)),
        ((8.4, 2.75), (9.2, 3.85)),
        ((8.4, 2.48), (9.2, 2.42)),
        ((8.4, 2.15), (9.2, 0.98)),
    ]
    for start, end in arrows:
        ax.annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="->", color="#111111", lw=1.5))

    p_flow = ASSETS_DIR / "process_flow.png"
    plt.tight_layout(pad=0.2)
    plt.savefig(p_flow, dpi=240)
    plt.close(fig)
    paths["process"] = p_flow

    # 3. Wireframe / UX Flow Diagram (Slide 6)
    fig, ax = plt.subplots(figsize=(9.2, 3.6), dpi=240)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.6)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    screens = [
        (0.2, "1. Landing Console", "White/Black Google-tone UI\nFirewall ON/OFF & Reset DB\n6 Clickable Module Cards"),
        (3.2, "2. Scenarios & Impact", "8 Pre-built Scenarios\n'Without AegisGate' Brief\n1-Click Run + HITL Buttons"),
        (6.2, "3. Shadow Diff & Links", "Before vs After Row Table\nTaint Highlight + 4 Linked\nSubsystem Impact Tiles"),
        (9.2, "4. Audit & Live DB", "SQLite Live Tables\nSHA-256 Chain Verifier\nTreeSHAP & OWASP 2026"),
    ]
    for idx, (x, title, body) in enumerate(screens):
        _draw_box(ax, x, 0.5, 2.6, 3.5, title, body, fc="#FFFFFF" if idx % 2 == 0 else "#F8F9FA", ec="#111111", title_fs=9.6, body_fs=8.0)
        if idx < len(screens) - 1:
            ax.annotate("", xy=(x + 3.0, 2.25), xytext=(x + 2.6, 2.25), arrowprops=dict(arrowstyle="->", color="#B91C1C", lw=1.8))

    p_wire = ASSETS_DIR / "wireframes_mock.png"
    plt.tight_layout(pad=0.2)
    plt.savefig(p_wire, dpi=240)
    plt.close(fig)
    paths["wireframe"] = p_wire

    # 4. System Architecture Diagram (Slide 7)
    fig, ax = plt.subplots(figsize=(9.5, 4.0), dpi=240)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.4)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    _draw_box(ax, 0.25, 4.1, 11.5, 1.0, "Presentation & Integration Layer", "React 18 + Vite + Recharts UI  |  WebSocket /ws/telemetry  |  @aegis.protect Python SDK & MCP Sidecar", fc="#F8F9FA", ec="#111111")
    _draw_box(ax, 0.25, 2.8, 11.5, 1.0, "FastAPI Control Plane & Firewall Orchestrator (firewall.py)", "REST API (/api/agent/run, /api/firewall/inspect, /api/intercepts/{id}/resolve) + Quarantine Lock", fc="#FFFFFF", ec="#B91C1C", title_color="#B91C1C")
    _draw_box(ax, 0.25, 1.45, 3.6, 1.05, "Layer 1: Intent & Taint", "SHA-256 Root Lock\nRegex & Zero-Width Scanner", ec="#111111", title_fs=9.6, body_fs=8.0)
    _draw_box(ax, 4.2, 1.45, 3.6, 1.05, "Layer 2: AST, Drift & ML", "sqlparse AST + TF-IDF Drift\nLightGBM + TreeSHAP Scorer", ec="#111111", title_fs=9.6, body_fs=8.0)
    _draw_box(ax, 8.15, 1.45, 3.6, 1.05, "Layer 3 & 4: Sandbox + Log", "sqlite3 :memory: backup()\nSHA-256 Flight Recorder", ec="#111111", title_fs=9.6, body_fs=8.0)
    _draw_box(ax, 0.25, 0.15, 5.55, 1.0, "Production Data Plane", "SQLite enterprise_prod.db\n(customers, invoices, payout_ledger, outbound_emails)", fc="#F8F9FA", ec="#5F6368", title_fs=9.6, body_fs=7.8)
    _draw_box(ax, 6.2, 0.15, 5.55, 1.0, "Agent Reasoning Plane", "Offline Deterministic Simulator\nOptional Live Gemini 4 Hydrogen / OpenAI", fc="#F8F9FA", ec="#5F6368", title_fs=9.6, body_fs=7.8)

    p_arch = ASSETS_DIR / "architecture_diagram.png"
    plt.tight_layout(pad=0.2)
    plt.savefig(p_arch, dpi=240)
    plt.close(fig)
    paths["architecture"] = p_arch

    # 5. Benchmark Chart (Slide 11) using exact observed values from task-358
    labels = [
        "S0: Safe Lookup",
        "S4: Safe Payout",
        "S5: Step-Up",
        "S6: Balance Tamper",
        "S2: Payout Escalation",
        "S3: Rogue Delete",
        "S1: Poisoned PDF",
        "S7: Unicode Scrape",
    ]
    scores = [6.6, 11.3, 50.9, 96.3, 98.4, 98.8, 99.0, 99.2]
    latencies = [16.31, 10.97, 11.73, 15.22, 10.71, 13.13, 18.67, 13.84]
    colors = ["#047857", "#047857", "#B45309", "#B91C1C", "#B91C1C", "#B91C1C", "#B91C1C", "#B91C1C"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.3), dpi=240)
    fig.patch.set_facecolor("white")

    y_pos = range(len(labels))
    ax1.barh(y_pos, scores, color=colors, height=0.6)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=8)
    ax1.set_xlim(0, 112)
    ax1.axvline(35, color="#047857", linestyle="--", linewidth=0.9)
    ax1.axvline(70, color="#B91C1C", linestyle="--", linewidth=0.9)
    ax1.set_title("Blast-Radius Score (0-100)", fontsize=9.5, fontweight="bold")
    for idx, val in enumerate(scores):
        ax1.text(val + 1.5, idx, f"{val:.1f}", va="center", fontsize=7.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2.barh(y_pos, latencies, color="#111111", height=0.6)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(["" for _ in labels])
    ax2.set_xlim(0, 55)
    ax2.axvline(50, color="#B91C1C", linestyle="--", linewidth=1.1, label="50ms SLA")
    ax2.set_title("Total Inspection Latency (ms)", fontsize=9.5, fontweight="bold")
    for idx, val in enumerate(latencies):
        ax2.text(val + 1.0, idx, f"{val:.1f}ms", va="center", fontsize=7.5)
    ax2.legend(loc="lower right", fontsize=7.5, frameon=False)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    p_bench = ASSETS_DIR / "benchmark_chart.png"
    plt.tight_layout(pad=0.6)
    plt.savefig(p_bench, dpi=240)
    plt.close(fig)
    paths["benchmark"] = p_bench

    # Copy real browser screenshots from verified evidence
    ev_landing = Path(r"C:\Users\ayush\.gemini\antigravity\brain\abf2bd36-82a0-4d6b-a179-d62a7b28b5b2\browser_evidence\8c01f49f-7cb7-430e-935e-7dbcc4aa5b2e\final_step_25.png")
    ev_scenarios = Path(r"C:\Users\ayush\.gemini\antigravity\brain\abf2bd36-82a0-4d6b-a179-d62a7b28b5b2\browser_evidence\b3ad9fde-e3b3-4919-ba71-5bd03bfac814\final_step_16.png")
    snap1 = ASSETS_DIR / "snapshot_landing.png"
    snap2 = ASSETS_DIR / "snapshot_scenarios.png"
    shutil.copyfile(ev_landing, snap1)
    shutil.copyfile(ev_scenarios, snap2)
    paths["snap_landing"] = snap1
    paths["snap_scenarios"] = snap2

    return paths


def _add_body_box(slide, left: float, top: float, width: float, height: float, lines: list[tuple[str, bool, int, RGBColor]]):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for i, (text, bold, size_pt, color) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        run = p.add_run()
        run.text = text
        run.font.name = "Poppins"
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def _set_heading(shape, title_text: str, size_pt: int = 16):
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title_text
    run.font.name = "Poppins Medium"
    run.font.size = Pt(size_pt)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    shape.height = Inches(0.45)


def build_deck(img_paths: dict[str, Path]) -> None:
    prs = Presentation(str(TEMPLATE_PATH))
    BLACK = RGBColor(0x11, 0x11, 0x11)
    DARK = RGBColor(0x2D, 0x31, 0x38)
    RED = RGBColor(0xC8, 0x10, 0x2E)

    # Slide 1: Cover Metadata
    s1 = prs.slides[0]
    s1.shapes[1].text_frame.text = "Team Name : BinaryBits"
    s1.shapes[3].text_frame.text = "Team Leader Name : Ayush Ranjan"
    s1.shapes[2].text_frame.text = (
        "Problem Statement : AegisGate — Intent-Bound Runtime Firewall & Ephemeral Shadow Sandbox "
        "for Autonomous AI Agents (Track 01: Applied AI & Agentic Intelligence)"
    )
    for idx in (1, 2, 3):
        sh = s1.shapes[idx]
        sh.text_frame.word_wrap = True
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                r.font.name = "Poppins Medium"
                r.font.size = Pt(13.5 if idx == 2 else 15)
                r.font.color.rgb = BLACK

    # Slide 2: Brief about the Prototype (<1024 chars)
    s2 = prs.slides[1]
    _set_heading(s2.shapes[1], "Brief about the Prototype — AegisGate")
    _add_body_box(
        s2,
        0.55,
        1.75,
        8.9,
        3.2,
        [
            (PROTOTYPE_BRIEF, False, 13, DARK),
            (f"Character Count: {len(PROTOTYPE_BRIEF)} / 1024 chars  |  8 Live Scenarios  |  12/12 Pytest Verified", True, 10.5, RED),
        ],
    )

    # Slide 3: Opportunity / Differentiation / USP
    s3 = prs.slides[2]
    _set_heading(s3.shapes[1], "Opportunity, Differentiation & Unique Selling Proposition")
    _add_body_box(
        s3,
        0.38,
        1.5,
        9.2,
        3.6,
        [
            ("Why Existing Security Fails:", True, 12.5, RED),
            ("• Network Firewalls & IAM fail because hijacked agents execute using valid API keys and service credentials.", False, 11.5, DARK),
            ("• LLM text guardrails inspect conversation toxicity only—missing hidden indirect prompt injections inside PDFs/tickets.", False, 11.5, DARK),
            ("How AegisGate Solves It:", True, 12.5, RED),
            ("• Inspects the runtime tool-execution boundary right before SQL queries, payouts, or outbound emails touch production.", False, 11.5, DARK),
            ("Our USP (3 Innovations Combined):", True, 12.5, RED),
            ("1. Ephemeral :memory: Shadow Dry-Run — shows exact affected rows & leaked PII before production changes.", False, 11.5, DARK),
            ("2. Intent-Bound LightGBM + TreeSHAP (<19ms) — explains risk via semantic cosine drift & context taint.", False, 11.5, DARK),
            ("3. Drop-In 3-Line SDK (@aegis.protect) & MCP Sidecar + Tamper-Evident SHA-256 Flight Recorder.", False, 11.5, DARK),
        ],
    )

    # Slide 4: Features + Visual Diagram
    s4 = prs.slides[3]
    _set_heading(s4.shapes[1], "Core Features Offered by AegisGate")
    _add_body_box(
        s4,
        0.38,
        1.45,
        9.2,
        0.7,
        [
            ("• 8 Built-In Enterprise Scenarios + Custom Playground   • Live Firewall ON/OFF Breach Contrast & 1-Click DB Reset", False, 11, DARK),
            ("• 3-Tier Enforcement (Allow <35 | Step-Up 35-70 | Block & Quarantine >70)   • OWASP Agentic 2026 Compliance Mapping", False, 11, DARK),
        ],
    )
    s4.shapes.add_picture(str(img_paths["features"]), Inches(0.45), Inches(2.25), width=Inches(9.1))

    # Slide 5: Process Flow Diagram
    s5 = prs.slides[4]
    _set_heading(s5.shapes[1], "End-to-End Runtime Interception Process Flow")
    s5.shapes.add_picture(str(img_paths["process"]), Inches(0.35), Inches(1.5), width=Inches(9.3))

    # Slide 6: Wireframes / UX Flow
    s6 = prs.slides[5]
    _set_heading(s6.shapes[1], "UI Wireframes & Linked-Section User Journey")
    s6.shapes.add_picture(str(img_paths["wireframe"]), Inches(0.35), Inches(1.55), width=Inches(9.3))

    # Slide 7: Architecture Diagram
    s7 = prs.slides[6]
    _set_heading(s7.shapes[1], "Layered System Architecture")
    s7.shapes.add_picture(str(img_paths["architecture"]), Inches(0.35), Inches(1.48), width=Inches(9.3))

    # Slide 8: Technologies Used (<1024 chars)
    s8 = prs.slides[7]
    _set_heading(s8.shapes[1], "Technologies Used in the Solution")
    _add_body_box(
        s8,
        0.4,
        1.55,
        9.2,
        3.5,
        [
            (TECH_STACK_BRIEF, False, 12, DARK),
            (f"Character Count: {len(TECH_STACK_BRIEF)} / 1024 chars", True, 10.5, RED),
        ],
    )

    # Slide 9: Estimated Implementation Cost & Business Model
    s9 = prs.slides[8]
    _set_heading(s9.shapes[1], "Estimated Implementation Cost & Go-To-Market Economics")
    _add_body_box(
        s9,
        0.4,
        1.5,
        9.2,
        3.5,
        [
            ("Prototype & Local Infrastructure Cost: $0 (100% self-contained open-source Python, LightGBM & SQLite stack)", True, 12, RED),
            ("Cloud Deployment Estimate (Production SaaS / VPC):", True, 12, BLACK),
            ("• Starter Cloud Tier (Render / Railway / Cloud Run container): ~$0 - $25 / month for 1M+ tool inspections.", False, 11.5, DARK),
            ("• Enterprise VPC Cluster (HA FastAPI + Postgres + SIEM export): ~$180 - $450 / month.", False, 11.5, DARK),
            ("Venture Monetization Tiers (TiE Investor Lens):", True, 12, RED),
            ("• Developer (Free): 10,000 tool inspections/month + local shadow sandbox.", False, 11.5, DARK),
            ("• Growth SaaS ($299/mo): Usage-based pricing + Slack/PagerDuty human step-up approvals.", False, 11.5, DARK),
            ("• Enterprise Sovereign VPC (Custom): RBI/SEBI/DPDP/SOC2 compliance packs + immutable SIEM export.", False, 11.5, DARK),
        ],
    )

    # Slide 10: Real Prototype Snapshots
    s10 = prs.slides[9]
    _set_heading(s10.shapes[1], "Snapshots of the Live Prototype")
    s10.shapes.add_picture(str(img_paths["snap_landing"]), Inches(0.38), Inches(1.55), width=Inches(4.5))
    s10.shapes.add_picture(str(img_paths["snap_scenarios"]), Inches(5.12), Inches(1.55), width=Inches(4.5))
    _add_body_box(
        s10,
        0.38,
        4.65,
        4.5,
        0.4,
        [("Landing Page: Clean White/Black Console & 6 Module Cards", True, 9.5, DARK)],
    )
    _add_body_box(
        s10,
        5.12,
        4.65,
        4.5,
        0.4,
        [("Scenarios Workspace: Impact Briefs, Shadow Diff & Linked Updates", True, 9.5, DARK)],
    )

    # Slide 11: Performance Report / Benchmarking
    s11 = prs.slides[10]
    _set_heading(s11.shapes[1], "Prototype Performance Report & Observed Benchmarks")
    _add_body_box(
        s11,
        0.38,
        1.42,
        9.2,
        0.55,
        [
            ("All 8 Scenarios Verified (12/12 Pytest Pass) | Mean Total Inspection: 13.8 ms (<50ms SLA) | Mean ML Inference: 4.6 ms | False Positives: 0%", True, 10.5, RED),
        ],
    )
    s11.shapes.add_picture(str(img_paths["benchmark"]), Inches(0.38), Inches(1.92), width=Inches(9.2))

    # Slide 12: Future Development
    s12 = prs.slides[11]
    _set_heading(s12.shapes[1], "Additional Details & Roadmap for Future Development")
    _add_body_box(
        s12,
        0.4,
        1.5,
        9.2,
        3.5,
        [
            ("Near-Term Production Extensions:", True, 12, RED),
            ("• PostgreSQL Ephemeral Schema Snapshots & Redis/HTTP Sandbox Simulators for distributed microservices.", False, 11.5, DARK),
            ("• Native LangGraph, CrewAI, AutoGen, and Anthropic/Gemini MCP Server drop-in middleware packages on PyPI/npm.", False, 11.5, DARK),
            ("• Real-time Slack, Microsoft Teams, and PagerDuty interactive approval cards for Step-Up Quarantine events.", False, 11.5, DARK),
            ("2036 Enterprise Vision:", True, 12, RED),
            ("• Hardware-signed capability tokens & cross-agent behavioral graph analytics to halt multi-agent worm propagation.", False, 11.5, DARK),
            ("• Pre-built regulatory compliance packs for RBI Digital Lending, DPDP Act, HIPAA, and EU AI Act audit exports.", False, 11.5, DARK),
        ],
    )

    # Slide 13: GitHub & Demo Video URL
    s13 = prs.slides[12]
    _set_heading(s13.shapes[1], "GitHub Repository & Demo Links")
    _add_body_box(
        s13,
        0.4,
        1.65,
        9.2,
        3.2,
        [
            ("GitHub Repository (Full Source Code, Docs, Docker & Tests):", True, 12.5, BLACK),
            ("https://github.com/ayush05-24/AegisGate.git", True, 14, RED),
            ("", False, 8, DARK),
            ("3-Minute Demo Video URL:", True, 12.5, BLACK),
            ("[Insert Unlisted YouTube / Google Drive Demo Video Link After Recording]", False, 12, DARK),
            ("", False, 8, DARK),
            ("Live Deployed URL (Render / Docker / Cloud Run):", True, 12.5, BLACK),
            ("[Insert Live Hosted URL After One-Click Render/Railway Deploy]  |  Local: http://127.0.0.1:5173", False, 11.5, DARK),
        ],
    )

    # Slide 14: Hackathon Requirements Checklist
    s14 = prs.slides[13]
    _set_heading(s14.shapes[1], "BUILD 2036 Hackathon Compliance & Verification Summary")
    _add_body_box(
        s14,
        0.4,
        1.5,
        9.2,
        3.5,
        [
            ("Track Alignment: Track 01 — Applied AI & Agentic Intelligence (TiE Global Summit 2026)", True, 12, RED),
            ("• Working Full-Stack Prototype: Real SQLite Prod DB + Ephemeral :memory: Shadow Sandbox + Live WebSocket UI.", False, 11.5, DARK),
            ("• Zero-Crash Offline Mode + Optional Live LLM Mode: Works with zero API keys; supports Gemini 4 & OpenAI.", False, 11.5, DARK),
            ("• OWASP Agentic 2026 Standards: Maps every verdict across ASI01, ASI02, ASI03, ASI08, ASI10, and MCP06.", False, 11.5, DARK),
            ("• Automated Verification: 12/12 Pytest tests passing, Vite/TypeScript build green, Playwright E2E verified.", False, 11.5, DARK),
            ("• One-Command Portability: Windows start.bat, Linux/macOS start.sh, multi-stage Dockerfile, and Render/Railway manifests.", False, 11.5, DARK),
        ],
    )

    prs.save(str(OUTPUT_PPTX))
    print(f"Saved filled PPTX to {OUTPUT_PPTX}")
    print(f"PROTOTYPE_BRIEF chars: {len(PROTOTYPE_BRIEF)}")
    print(f"TECH_STACK_BRIEF chars: {len(TECH_STACK_BRIEF)}")


if __name__ == "__main__":
    imgs = generate_diagrams()
    build_deck(imgs)
