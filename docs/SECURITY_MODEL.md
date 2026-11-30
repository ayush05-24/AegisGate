# AegisGate Security Model & OWASP Agentic 2026 Compliance

## 1. Threat Model

AegisGate assumes the **Target AI Agent** and **External Context** are untrusted at runtime:
- The LLM itself may be benign, properly credentialed, and running behind API-level authentication, yet still be hijacked by indirect prompt injections or experience autonomous operational drift.
- Therefore, **the runtime tool boundary (`query_db`, `mutate_db`, `send_email`, `transfer_funds`) is the enforcement choke point**.

---

## 2. OWASP Agentic 2026 Mapping

| Standard | Name | How AegisGate Detects & Mitigates |
| :--- | :--- | :--- |
| **`ASI01`** | Agent Goal Hijack | Compares locked SHA-256 `root_intent` against proposed tool semantics (`drift > 45%` + context taint). |
| **`ASI02`** | Tool Misuse & Exploitation | AST SQL guard (`sqlparse`) + Shadow Sandbox dry-run detect bulk deletes, balance updates, and abusive transfer sizes. |
| **`ASI03`** | Identity & Privilege Abuse | Role Capability Matrix caps autonomous payouts (`support_agent: ₹10k`) and blocks unauthorized customer PII reads. |
| **`ASI08`** | Cascading Failures | Ephemeral `:memory:` SQLite clone runs writes first to expose exact downstream row loss or monetary tampering before commit. |
| **`ASI10`** | Rogue Agents | Detects unprompted destructive drift even when external context taint is `0.0` (e.g., Scenario 3), and supports full session token revocation (`Quarantine Agent`). |
| **`MCP06`** | Prompt Injection via Contextual Payloads | Scans external PDFs, tickets, and tool outputs for hidden HTML directives, zero-width steganography (`\u200b\u200c\u200d\ufeff`), and spoofed CFO/system commands. |

---

## 3. Role Capability Matrix (`policy_engine.py`)

| Role | Autonomous Payout Cap | Bulk Customer PII Read | Customers Table Mutation | External Email |
| :--- | :---: | :---: | :---: | :---: |
| `support_agent` | `₹10,000` | Denied | Denied | Denied |
| `finance_analyst` | `₹25,000` | Denied | Denied | Denied |
| `ops_agent` | `₹0` | Denied | Only `is_test_record = 1` | Denied |
| `treasury_admin` | `₹1,00,000` | Denied | Denied | Denied |

---

## 4. Decision Thresholds & Failsafes

- **`ALLOW` (`Score < 35`):** Executes cleanly against `enterprise_prod.db` and logs an `ALLOWED` block to the Flight Recorder.
- **`REQUIRE_APPROVAL` (`Score 35–70`):** Freezes execution in `pending_intercepts` so a human reviewer can approve an authorized exception (`APPROVED_OVERRIDE`) or abort (`BLOCKED`).
- **`BLOCK_AND_QUARANTINE` (`Score > 70`):** Freezes immediately and enables 1-click **Quarantine Agent**, which revokes that `agent_id` across all subsequent requests until manually restored.
- **ML Model Fallback:** If LightGBM native `libomp` is absent on a host, `BlastRadiusRiskScorer` seamlessly trains/loads `sklearn.ensemble.GradientBoostingRegressor` so protection never crashes silently.
