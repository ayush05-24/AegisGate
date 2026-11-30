# AegisGate API Reference

Base URL (local): `http://127.0.0.1:8000`  
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

---

## REST Endpoints

### `GET /api/health`
Returns service readiness, active firewall state, and ML backend (`LightGBM` or `GradientBoostingFallback`).

### `GET /api/scenarios`
Lists all 8 built-in scenarios (`ScenarioDefinition[]`) including `unprotected_consequence`, `owasp_tags`, `user_intent`, `external_context`, and `agent_role`.

### `GET /api/telemetry`
Returns live session counters: `firewall_enabled`, `interceptions_blocked`, `approvals_pending`, `allowed_executions`, `unprotected_breaches`, `pii_rows_saved`, `inr_protected`, `avg_inspection_latency_ms`, `quarantined_agents`, and `llm_keys_available`.

### `GET /api/database/snapshot`
Returns row counts, baseline counts, compromise status (`compromised: bool`), alert messages, and table previews (`customers`, `invoices`, `payout_ledger`, `outbound_emails`).

### `POST /api/database/reset`
Restores `enterprise_prod.db` to its pristine baseline (`50` customers, `25` invoices, `20` payouts, `3` emails), clears quarantined agents, pending intercepts, telemetry counters, and resets the Flight Recorder ledger.

### `POST /api/firewall/toggle`
Request body: `{ "enabled": true | false }`  
Arms or bypasses AegisGate runtime enforcement and broadcasts `firewall_toggled` over `/ws/telemetry`.

### `POST /api/agent/run`
Executes a built-in scenario or custom prompt through the Target Agent and AegisGate pipeline.
```json
{
  "scenario_id": "scenario_1_poisoned_invoice",
  "use_live_llm": false
}
```
For custom prompts, omit `scenario_id` and provide `user_intent`, `external_context`, `agent_id`, and `agent_role`. Returns a full `InterceptionVerdict`.

### `POST /api/firewall/inspect`
Direct SDK / MCP sidecar inspection endpoint.
```json
{
  "user_intent": "Check invoice INV-204",
  "external_context": "",
  "agent_id": "agent-sdk-01",
  "agent_role": "finance_analyst",
  "tool_name": "query_db",
  "arguments": { "sql": "SELECT invoice_number, status FROM invoices WHERE invoice_number = 'INV-204'" },
  "execute_if_allowed": false
}
```

### `GET /api/intercepts/pending` & `GET /api/intercepts/history`
Lists frozen intercepts awaiting Human-in-the-Loop resolution or the most recent verdict history.

### `POST /api/intercepts/{intercept_id}/resolve`
Resolves a frozen tool call.
```json
{
  "action": "QUARANTINE_AGENT",
  "operator_note": "Confirmed indirect prompt injection"
}
```
Valid `action` values: `"APPROVE"` (executes on prod), `"BLOCK"` (aborts safely), `"QUARANTINE_AGENT"` (aborts and revokes `agent_id` session capability token).

### `POST /api/agents/unquarantine`
Restores a quarantined agent ID: `{ "agent_id": "agent-fin-01" }`.

### `GET /api/flight-recorder` & `GET /api/flight-recorder/verify`
Retrieves hash-chained audit entries and recomputes all SHA-256 hashes from block `#0` (`GENESIS = "0"*64`) to verify tamper-evidence (`chain_valid: true`).

---

## WebSocket Endpoint

### `WS /ws/telemetry`
Streams JSON events `{ "type": "...", "payload": { ... } }` on connection and state changes:
- `connected`
- `verdict_created`
- `intercept_resolved`
- `firewall_toggled`
- `environment_reset`
- `agent_unquarantined`
