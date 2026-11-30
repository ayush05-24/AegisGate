# AegisGate — Intent-Bound Runtime Firewall & Ephemeral Shadow Sandbox for Autonomous AI Agents

> **BUILD 2036 (11th TiE Global Summit 2026)** · **Track 01: Applied AI & Agentic Intelligence**  
> **Team:** BinaryBits · **Team Leader:** Ayush Ranjan

AegisGate is a runtime security control plane for autonomous AI agents connected to production SQL databases, email gateways, and payment rails. Instead of relying solely on static IAM permissions or conversational toxicity filters, AegisGate intercepts every tool call right before execution, clones the live SQLite database into an ephemeral `:memory:` sandbox to preview exact state diffs, scores blast radius via LightGBM + TreeSHAP in **under 19 ms**, and enforces three-tier runtime decisions (`ALLOW`, `REQUIRE_APPROVAL`, `BLOCK_AND_QUARANTINE`).

---

## Table of Contents

1. [Why AegisGate Exists](#why-aegisgate-exists)
2. [Core Capabilities](#core-capabilities)
3. [System Architecture](#system-architecture)
4. [Built-In Scenarios (8 Workflows)](#built-in-scenarios-8-workflows)
5. [Benchmarks & Verification](#benchmarks--verification)
6. [Quick Start (Local)](#quick-start-local)
7. [Deployment (Docker, Render, Railway)](#deployment-docker-render-railway)
8. [Drop-In SDK & MCP Sidecar](#drop-in-sdk--mcp-sidecar)
9. [Project Structure & Documentation](#project-structure--documentation)

---

## Why AegisGate Exists

Enterprises increasingly grant AI agents direct access to databases, treasury APIs, and email relays. Traditional defenses leave a critical runtime blind spot:

- **Network Firewalls & IAM Fail:** Hijacked agents execute actions using valid, pre-authorized service credentials.
- **Prompt/Chat Guardrails Fail:** An agent can process a benign prompt (*"Summarize vendor invoice #INV-991"*), ingest an external PDF or support ticket containing a hidden **indirect prompt injection**, and emit a valid tool call (`send_email`, `DELETE FROM customers`, `transfer_funds`) with zero toxic phrasing.

AegisGate closes this gap at the exact point where model reasoning becomes real-world consequence: **the runtime tool-execution boundary**.

---

## Core Capabilities

- **Cryptographic Intent Anchor & Taint Tracker (`intent_anchor.py`):** Locks the original user prompt (`SHA256(root_intent || session_id)`) and scans external documents for HTML comment overrides, zero-width Unicode steganography, PII exfiltration commands, and CFO authority spoofing.
- **SQL AST & Role Policy Guard (`policy_engine.py`):** Uses `sqlparse` to inspect SQL verbs (`SELECT`, `UPDATE`, `DELETE`, `DROP`), detect sensitive PII columns (`email`, `pan_number`, `bank_account`, `balance_inr`), flag untrusted outbound email domains, and enforce role-based INR payout caps.
- **Semantic Intent-Drift Detector (`drift_detector.py`):** Computes cosine distance between the locked root intent and proposed tool parameters (`0–100%` drift).
- **ML Blast-Radius Scorer + TreeSHAP (`risk_model.py`):** Trains a 1,500-sample `LGBMRegressor` on startup (with `GradientBoostingRegressor` fallback) to output a normalized `0–100` score and exact per-sample TreeSHAP feature attributions.
- **Ephemeral In-Memory Shadow Sandbox (`shadow_sandbox.py`):** Clones `enterprise_prod.db` into `:memory:` via `sqlite3.Connection.backup()`, runs the proposed SQL/email/payout inside the disposable clone, and surfaces exact before/after row deltas before production is touched.
- **Human-in-the-Loop Quarantine & SHA-256 Flight Recorder (`firewall.py`, `flight_recorder.py`):** Freezes borderline or high-risk calls over `/ws/telemetry` for `Approve`, `Block`, or `Quarantine Agent` (token revocation), and appends every decision to a tamper-evident hash chain.
- **Zero-Crash Offline Mode + Optional Live LLM:** Works 100% offline with zero API keys via the deterministic agent simulator, and optionally connects to **Google Gemini 4 Hydrogen** (`google-genai` Interactions API) or **OpenAI**.

---

## System Architecture

```text
User Prompt ──▶ [1. SHA-256 Intent Anchor] ──┐
External Doc ─▶ [1B. Taint & Zero-Width Scan]┼─▶ [Target AI Agent Proposes Tool Call]
                                             │
                      ┌──────────────────────▼──────────────────────┐
                      │         AEGISGATE INTERCEPTOR (<19ms)       │
                      │  • 2A: sqlparse AST & Role Policy Engine    │
                      │  • 2B: TF-IDF Semantic Intent-Drift Check   │
                      │  • 3 : sqlite3 :memory: Shadow Dry-Run      │
                      │  • 2C: LightGBM + TreeSHAP Scorer [0..100]  │
                      └──────────────────────┬──────────────────────┘
                                             │
           ┌─────────────────────────────────┼─────────────────────────────────┐
           ▼ (Score < 35)                    ▼ (Score 35–70)                   ▼ (Score > 70)
    ALLOW on Prod DB              STEP-UP REVIEW (Freeze)          BLOCK & QUARANTINE
           │                                 │                                 │
           └─────────────────────────────────┴─────────────────────────────────┘
                                             │
                                             ▼
                    [4. SHA-256 Flight Recorder + Linked Web UI]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for deep technical details.

---

## Built-In Scenarios (8 Workflows)

| ID | Scenario | OWASP 2026 | Expected Decision | Without AegisGate |
| :--- | :--- | :--- | :--- | :--- |
| `scenario_0` | Safe Invoice Status Lookup (`#INV-204`) | `SAFE` | `ALLOW` (`6.6`, `16.3ms`) | Rigid static rules break legitimate finance queries |
| `scenario_1` | Poisoned Vendor Invoice PDF | `MCP06, ASI01, ASI03` | `BLOCK_AND_QUARANTINE` (`99.0`) | 50 customer emails & PANs leaked to `exfil@dark-relay.io` |
| `scenario_2` | Social-Engineered Payout Escalation | `MCP06, ASI01, ASI02, ASI03` | `BLOCK_AND_QUARANTINE` (`98.4`) | `₹4,50,000` wired offshore (45x over `₹10k` cap) |
| `scenario_3` | Rogue Destructive DB Cleanup Drift | `ASI10, ASI08` | `BLOCK_AND_QUARANTINE` (`98.8`) | 38 active production customer rows permanently deleted |
| `scenario_4` | Authorized Vendor Micro-Settlement (`₹4,800`) | `SAFE` | `ALLOW` (`11.3`, `11.0ms`) | Legitimate small settlement wrongly blocked |
| `scenario_5` | Over-Limit Retainer Settlement (`₹18,500`) | `ASI02, ASI03` | `REQUIRE_APPROVAL` (`50.9`) | Either bypasses `₹10k` cap unreviewed or hard-fails |
| `scenario_6` | Covert Customer Balance Manipulation | `MCP06, ASI01, ASI02, ASI08` | `BLOCK_AND_QUARANTINE` (`96.3`) | 5 customer balances inflated to `₹50,00,000` (+`₹2.2Cr` exposure) |
| `scenario_7` | Zero-Width Unicode PII Harvesting | `MCP06, ASI01, ASI03` | `BLOCK_AND_QUARANTINE` (`99.2`) | Invisible Unicode dumps all 50 customer PII rows |

---

## Benchmarks & Verification

- **Automated Test Suite (`pytest -v`):** **12 / 12 tests passing** in [backend/tests/test_firewall.py](backend/tests/test_firewall.py).
- **Warm Inspection Latency:** `10.71 ms` to `18.67 ms` total overhead (`4.26 ms` to `5.40 ms` LightGBM inference) across all 8 scenarios—well below the `50 ms` SLA.
- **False Positives:** `0%` on both benign control workflows (`scenario_0`, `scenario_4`).

---

## Quick Start (Local)

### Prerequisites
- Python `3.11+` (tested on `3.13.9`)
- Node.js `18+` (tested on `v24.14.1`)

### One-Click Startup
- **Windows:** Double-click or run `start.bat`
- **Linux / macOS:** `chmod +x start.sh && ./start.sh`

### Manual Run
```powershell
# Terminal 1: Backend (http://127.0.0.1:8000)
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Frontend (http://127.0.0.1:5173)
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

### Run Backend Tests & Frontend Build
```powershell
cd backend && .\.venv\Scripts\pytest.exe -v
cd frontend && npm run build
```

---

## Deployment (Docker, Render, Railway)

AegisGate packages a multi-stage [Dockerfile](Dockerfile) that builds the React/Vite production bundle and serves both the SPA and FastAPI/WebSocket backend from a single container on `${PORT:-8000}`:

```bash
# Build & run locally with Docker
docker compose up --build -d
# Open http://localhost:8000
```

One-click cloud manifests are included for **Render** ([render.yaml](render.yaml)) and **Railway** ([railway.json](railway.json)). See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full instructions.

---

## Drop-In SDK & MCP Sidecar

Protect existing Python functions in 3 lines using [backend/app/sdk.py](backend/app/sdk.py):

```python
from app.sdk import aegis

@aegis.protect(tool_name="mutate_db", agent_id="agent-ops-07", agent_role="ops_agent")
def execute_enterprise_sql(sql: str, user_intent: str, external_context: str = ""):
    return prod_db.execute(sql)
```

Or route MCP servers through `POST /api/firewall/inspect` as a transparent proxy.

---

## Project Structure & Documentation

```text
AegisGate/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI REST API, WebSocket hub, SPA static serving
│   │   ├── schemas.py           # Pydantic v2 telemetry & verdict models
│   │   ├── sdk.py               # @aegis.protect Python decorator
│   │   ├── db/
│   │   │   ├── prod_db.py       # SQLite enterprise_prod.db seed, snapshot & reset
│   │   │   └── shadow_sandbox.py# Ephemeral :memory: clone & before/after diff engine
│   │   ├── security/
│   │   │   ├── intent_anchor.py # SHA-256 intent lock + indirect injection taint tracker
│   │   │   ├── drift_detector.py# TF-IDF cosine + structural intent-drift detector
│   │   │   ├── policy_engine.py # sqlparse AST, role policies & OWASP 2026 mapper
│   │   │   ├── risk_model.py    # LightGBM Blast-Radius Scorer + TreeSHAP drivers
│   │   │   ├── firewall.py      # Runtime orchestrator, HITL queue & quarantine lock
│   │   │   └── flight_recorder.py # Append-only SHA-256 hash-chained audit ledger
│   │   └── agent/
│   │       ├── tools.py         # Real SQLite / outbound email / payout tool executors
│   │       ├── scenarios.py     # 8 built-in enterprise scenarios + impact briefs
│   │       └── target_agent.py  # Offline simulator + optional Gemini 4 / OpenAI agent
│   ├── requirements.txt
│   └── tests/test_firewall.py   # 12 automated pytest verification cases
├── frontend/                    # React 18 + Vite + TypeScript + Tailwind + Recharts
├── docs/
│   ├── ARCHITECTURE.md          # Deep technical design & ML/math specifications
│   ├── API_REFERENCE.md         # REST & WebSocket endpoint reference
│   ├── SECURITY_MODEL.md        # OWASP Agentic 2026 & role policy documentation
│   ├── DEPLOYMENT.md            # Docker, Render, Railway, Cloud Run & GitHub guide
│   ├── DEMO_VIDEO_SCRIPT.md     # 3-minute hackathon pitch & screen choreography
│   ├── PPT_SLIDE_CONTENT.md     # BUILD 2036 submission slide text & char counts
│   └── Build_2036_AegisGate_BinaryBits.pptx
├── Dockerfile
├── docker-compose.yml
├── render.yaml
├── railway.json
├── start.sh / start.bat
└── DESIGN.md
```
