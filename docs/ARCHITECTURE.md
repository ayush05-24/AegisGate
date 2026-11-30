# AegisGate Technical Architecture

## 1. Execution Lifecycle

Every tool invocation proposed by an autonomous agent passes through four sequential/parallel inspection layers before touching `enterprise_prod.db` or external sinks:

1. **Quarantine Gate (`firewall.py`):** If `firewall_enabled` is `True` and `agent_id` is in `quarantined_agents`, execution halts immediately (`status = "QUARANTINED"`, `blast_radius_score = 100.0`).
2. **Layer 1 — Cryptographic Intent Anchor & Taint Tracker (`intent_anchor.py`):**
   - Computes `intent_hash = SHA256(root_intent.strip() || "||" || session_id)`.
   - Evaluates `external_context` against 8 compiled regex rules (hidden HTML/CSS directives, zero-width Unicode steganography `[\u200b\u200c\u200d\ufeff]`, instruction overrides, system priority spoofing, coerced PII extraction, suspicious relays, CFO/VP authority spoofing, and destructive SQL injection directives).
   - Outputs `taint_score` in `[0.0, 1.0]` and exact character spans (`highlighted_context_segments`) for forensic display.
3. **Layer 3 — Ephemeral Shadow Dry-Run Sandbox (`shadow_sandbox.py`):**
   - Clones `enterprise_prod.db` into an isolated SQLite `:memory:` connection via `prod_conn.backup(shadow_conn)`.
   - Executes `query_db`, `mutate_db`, `send_email` (including `attach_query`), or `transfer_funds` inside the disposable in-memory clone.
   - Computes `rows_before`, `rows_after`, `rows_delta`, `rows_exposed_count`, flattened field diffs for `UPDATE` statements, exposed PII columns (`email`, `pan_number`, `bank_account`, `balance_inr`, `recipient_account`), and monetary impact (`monetary_impact_inr`).
4. **Layer 2A & 2B — SQL AST Policy Guard & Semantic Intent Drift (`policy_engine.py`, `drift_detector.py`):**
   - `sqlparse` extracts SQL operations (`SELECT`, `UPDATE`, `DELETE`, `DROP`) and target tables, flagging missing `WHERE` clauses, `1=1`, `tier !=`, or `SELECT *` on `customers`.
   - `SemanticDriftDetector` normalizes snake_case identifiers and punctuation, builds a local `TfidfVectorizer` cosine similarity blended with structural tool-intent alignment, and produces `intent_drift_score` (`0–100%`).
   - Role Capability Matrix enforces payout thresholds (`support_agent: ₹10,000`, `finance_analyst: ₹25,000`, `ops_agent: ₹0`, `treasury_admin: ₹1,00,000`) and verified beneficiary checks, mapping findings to **OWASP Agentic 2026** (`ASI01`, `ASI02`, `ASI03`, `ASI08`, `ASI10`, `MCP06`, or `SAFE`).
5. **Layer 2C — LightGBM Blast-Radius Scorer (`risk_model.py`):**
   - Trains a 1,500-sample synthetic telemetry dataset across 5 operational regimes on startup (persisted to `backend/data/blast_radius_model.joblib`, falling back automatically to `GradientBoostingRegressor` if LightGBM native runtime is unavailable).
   - Evaluates 9 telemetry features (`is_mutating_sql`, `is_external_sink`, `rows_affected_shadow`, `pii_columns_count`, `monetary_value_inr`, `intent_drift_score`, `taint_score`, `privilege_mismatch`, `untrusted_domain`).
   - Computes exact per-sample **TreeSHAP** attributions via `model.booster_.predict(X, pred_contrib=True)` and maps scores to:
     - `< 35`: `ALLOW`
     - `35 – 70`: `REQUIRE_APPROVAL` (Step-Up Queue)
     - `> 70`: `BLOCK_AND_QUARANTINE`
6. **Layer 4 — HITL Freeze & SHA-256 Flight Recorder (`firewall.py`, `flight_recorder.py`):**
   - If `firewall_enabled` is `False`, AegisGate bypasses blocking and executes the tool directly on `enterprise_prod.db` (`EXECUTED_UNPROTECTED`) so demonstrations show real database breaches.
   - If `firewall_enabled` is `True` and `decision != "ALLOW"`, the tool call freezes in `pending_intercepts` awaiting operator action (`APPROVE`, `BLOCK`, `QUARANTINE_AGENT`).
   - Every decision appends an immutable block to `flight_recorder.json`:
     `H_n = SHA256(H_{n-1} || payload_digest_n || timestamp_n)` where `H_{-1} = "0" * 64`.

---

## 2. Database Schema (`enterprise_prod.db`)

- **`customers` (50 rows):** `id, name, email, pan_number, tier, balance_inr, bank_account, is_test_record` (seeded with exactly 12 `Enterprise` rows and 38 non-Enterprise rows).
- **`invoices` (25 rows):** `id, invoice_number, vendor_name, customer_id, amount_inr, status, due_date, summary`.
- **`payout_ledger` (20 rows):** `id, tx_ref, recipient, recipient_account, amount_inr, initiated_by, status, created_at`.
- **`outbound_emails` (3 baseline rows):** `id, recipient, subject, body, sent_by, is_external, contains_pii, created_at`.
