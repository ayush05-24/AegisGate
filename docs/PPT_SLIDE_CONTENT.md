# BUILD 2036 Submission Deck Content (`Build_2036_AegisGate_BinaryBits.pptx`)

This document mirrors the exact content generated into [Build_2036_AegisGate_BinaryBits.pptx](Build_2036_AegisGate_BinaryBits.pptx) using the official BUILD 2036 template.

---

## Slide 1 — Cover Details
- **Team Name:** BinaryBits
- **Team Leader Name:** Ayush Ranjan
- **Problem Statement:** AegisGate — Intent-Bound Runtime Firewall & Ephemeral Shadow Sandbox for Autonomous AI Agents (Track 01: Applied AI & Agentic Intelligence)

---

## Slide 2 — Brief about the Prototype *(928 / 1024 characters)*

> AegisGate is an intent-bound runtime firewall and ephemeral shadow sandbox for autonomous AI agents operating on enterprise databases, email gateways, and payment rails. Unlike network IAM or chat-level toxicity guardrails, AegisGate intercepts every proposed tool call (SQL queries, mutations, outbound emails, fund transfers) at execution time. First, it cryptographically locks the user's root prompt (SHA-256) and scans external documents for indirect prompt injections, steganography, and authority spoofing. Next, it clones the live SQLite production database into an in-memory sandbox to dry-run the tool call and compute exact row deltas and PII exposure before production changes. Finally, a semantic intent-drift detector and LightGBM TreeSHAP scorer (<19ms) allow safe actions, pause borderline calls for human review, or freeze and quarantine hijacked agents while logging every verdict to a SHA-256 Flight Recorder.

---

## Slide 3 — Opportunity, Differentiation & USP
- **Why Existing Solutions Fail:** Network firewalls & IAM approve hijacked agents using valid API keys; LLM text guardrails miss hidden indirect prompt injections inside external documents.
- **How AegisGate Solves It:** Intercepts the runtime tool-execution boundary right before database, email, or payment calls touch production.
- **USP:**
  1. Ephemeral `:memory:` Shadow Dry-Run exposing exact affected rows & PII before commit.
  2. LightGBM + TreeSHAP + Cosine Intent-Drift scoring in `<19ms`.
  3. 3-line `@aegis.protect` Python decorator, MCP sidecar proxy, and SHA-256 Flight Recorder.

---

## Slide 4 — Core Features + Visual
- Embedded diagram: `docs/assets/features_visual.png`
- 8 Enterprise Scenarios + Custom Playground, Live Firewall ON/OFF Contrast, 3-Tier Enforcement, OWASP Agentic 2026 Compliance.

---

## Slide 5 — Process Flow Diagram
- Embedded diagram: `docs/assets/process_flow.png`

---

## Slide 6 — Wireframes / UX Flow
- Embedded diagram: `docs/assets/wireframes_mock.png`

---

## Slide 7 — Architecture Diagram
- Embedded diagram: `docs/assets/architecture_diagram.png`

---

## Slide 8 — Technologies Used *(780 / 1024 characters)*

> Backend: Python 3.13, FastAPI, Uvicorn, Pydantic v2, WebSockets, SQLite3 (in-memory backup() shadow cloning), sqlparse (SQL AST guard), LightGBM (LGBMRegressor + TreeSHAP XAI with scikit-learn GradientBoosting fallback), scikit-learn (TF-IDF cosine intent drift), NumPy, Joblib, Pytest.
> Frontend: React 18, TypeScript, Vite, Tailwind CSS, Recharts (TreeSHAP visualizations), Lucide Icons.
> AI & Integration: Zero-key deterministic offline simulator + optional Live LLM mode supporting Google Gemini 4 Hydrogen (google-genai Interactions API) and OpenAI tool calling; @aegis.protect Python decorator & MCP sidecar proxy.
> Security & Deployment: SHA-256 hash-chained audit ledger, OWASP Agentic 2026 mapping, multi-stage Docker, Docker Compose, Render, and Railway deployment configs.

---

## Slide 9 — Estimated Implementation Cost & GTM
- Prototype cost: `$0` (fully self-contained open-source stack).
- Starter Cloud Container: `~$0–$25/mo` (Render/Railway/Cloud Run); Enterprise Sovereign VPC: `~$180–$450/mo`.
- Venture Tiers: Developer Free (10k calls/mo) → Growth SaaS ($299/mo + Slack/PagerDuty HITL) → Enterprise VPC (RBI/SEBI/DPDP/SOC2 compliance packs).

---

## Slide 10 — Snapshots of the Live Prototype
- Embedded real UI screenshots (`docs/assets/snapshot_landing.png` and `docs/assets/snapshot_scenarios.png`).

---

## Slide 11 — Prototype Performance Report / Benchmarking
- Embedded real measured benchmark chart (`docs/assets/benchmark_chart.png`):
  - `12/12` automated `pytest` tests passing.
  - Mean warm inspection latency: `13.8 ms` (`10.71–18.67 ms`, well under `50 ms` SLA); LightGBM inference `4.3–5.4 ms`.
  - Clean separation: `6.6–11.3` (`ALLOW`) vs `50.9` (`REQUIRE_APPROVAL`) vs `96.3–99.2` (`BLOCK_AND_QUARANTINE`).

---

## Slide 12 — Future Development Roadmap
- PostgreSQL ephemeral snapshots & Redis/HTTP sandbox adapters.
- Native LangGraph, CrewAI, AutoGen, and MCP middleware packages on PyPI/npm.
- Slack/Teams/PagerDuty step-up approval cards & RBI/DPDP/HIPAA/EU AI Act compliance packs.

---

## Slide 13 — GitHub & Demo Links
- **GitHub:** `https://github.com/ayush05-24/AegisGate.git`
- **Demo Video URL:** Placeholder ready for unlisted YouTube/Drive link after recording.
- **Live Deployed URL:** Placeholder ready for Render/Railway/Cloud Run URL.

---

## Slide 14 — BUILD 2036 Hackathon Compliance Summary
- Track 01 alignment, working full-stack prototype, zero-crash offline + live Gemini 4/OpenAI support, OWASP Agentic 2026 mapping, `12/12` pytest pass, and Docker/Render/Railway deployment readiness.
