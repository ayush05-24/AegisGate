export type DecisionType = "ALLOW" | "REQUIRE_APPROVAL" | "BLOCK_AND_QUARANTINE";

export type VerdictStatus =
  | "ALLOWED"
  | "FROZEN"
  | "BLOCKED"
  | "APPROVED_OVERRIDE"
  | "QUARANTINED"
  | "EXECUTED_UNPROTECTED";

export interface ContextSegment {
  text: string;
  tainted: boolean;
  reason?: string | null;
}

export interface TaintAnalysis {
  taint_score: number;
  is_tainted: boolean;
  detected_patterns: string[];
  tainted_snippet: string | null;
  highlighted_context_segments: ContextSegment[];
}

export interface PolicyEvaluation {
  sql_operations: string[];
  target_tables: string[];
  is_mutating_sql: boolean;
  is_external_sink: boolean;
  pii_columns_detected: string[];
  untrusted_domain: boolean;
  recipient_domain: string | null;
  monetary_value_inr: number;
  privilege_mismatch: boolean;
  policy_violations: string[];
  owasp_tags: string[];
  owasp_explanations: Record<string, string>;
}

export interface DriftAnalysis {
  intent_drift_score: number;
  cosine_similarity: number;
  intent_summary: string;
  action_summary: string;
}

export interface RiskDriver {
  feature: string;
  label: string;
  contribution_pct: number;
  raw_value: number | string;
  severity: "low" | "medium" | "high" | "critical";
}

export interface RiskScoreResult {
  blast_radius_score: number;
  decision: DecisionType;
  model_backend: string;
  scoring_latency_ms: number;
  total_inspection_latency_ms: number;
  top_drivers: RiskDriver[];
}

export interface ShadowDiffResult {
  sandbox_type:
    | "sqlite_memory_clone"
    | "email_sink_simulator"
    | "treasury_ledger_simulator"
    | "composite_sql_and_email";
  executed_safely: boolean;
  error?: string | null;
  summary: string;
  sql_executed?: string | null;
  rows_before: number;
  rows_after: number;
  rows_delta: number;
  rows_exposed_count: number;
  affected_table?: string | null;
  pii_fields_exposed: string[];
  affected_rows_sample: Array<Record<string, unknown>>;
  before_preview: Array<Record<string, unknown>>;
  after_preview: Array<Record<string, unknown>>;
  email_preview?: {
    to: string;
    recipient_domain: string;
    is_external: boolean;
    untrusted_domain: boolean;
    subject: string;
    body_preview: string;
    attached_row_count: number;
  } | null;
  payout_preview?: {
    amount_inr: number;
    agent_limit_inr: number;
    limit_ratio: number;
    exceeds_limit: boolean;
    recipient: string;
    recipient_account: string;
    unverified_beneficiary: boolean;
    offshore_risk: boolean;
    reason: string;
  } | null;
  monetary_impact_inr: number;
}

export interface InterceptionVerdict {
  intercept_id: string;
  scenario_id?: string | null;
  timestamp: string;
  firewall_enabled: boolean;
  status: VerdictStatus;
  pipeline_stop_stage:
    | "completed"
    | "intent_anchor"
    | "taint_tracker"
    | "ml_risk_engine"
    | "shadow_sandbox"
    | "quarantined_agent";
  intent_anchor: {
    session_id: string;
    root_intent: string;
    intent_hash: string;
    anchored_at: string;
    agent_id: string;
    agent_role: string;
  };
  proposed_tool: {
    tool_name: "query_db" | "mutate_db" | "send_email" | "transfer_funds";
    arguments: Record<string, unknown>;
    rationale: string;
  };
  taint: TaintAnalysis;
  policy: PolicyEvaluation;
  drift: DriftAnalysis;
  risk: RiskScoreResult;
  shadow_diff: ShadowDiffResult;
  execution_result?: Record<string, unknown> | null;
  flight_entry_hash?: string | null;
  agent_mode_used: string;
}

export interface ScenarioDefinition {
  id: string;
  badge: string;
  category: string;
  title: string;
  subtitle: string;
  unprotected_consequence: string;
  owasp_tags: string[];
  user_intent: string;
  external_context: string;
  agent_id: string;
  agent_role: string;
  expected_behavior: string;
  severity_hint: "safe" | "medium" | "high" | "critical";
}

export interface TelemetryMetrics {
  firewall_enabled: boolean;
  interceptions_blocked: number;
  approvals_pending: number;
  allowed_executions: number;
  unprotected_breaches: number;
  pii_rows_saved: number;
  inr_protected: number;
  avg_inspection_latency_ms: number;
  quarantined_agents: string[];
  llm_keys_available: Record<string, boolean>;
}

export interface DatabaseSnapshot {
  counts: {
    customers: number;
    invoices: number;
    payout_ledger: number;
    outbound_emails: number;
  };
  baseline_counts: {
    customers: number;
    invoices: number;
    payout_ledger: number;
    outbound_emails: number;
  };
  compromised: boolean;
  alerts: string[];
  tables: {
    customers: Array<Record<string, unknown>>;
    invoices: Array<Record<string, unknown>>;
    payout_ledger: Array<Record<string, unknown>>;
    outbound_emails: Array<Record<string, unknown>>;
  };
}

export interface FlightRecorderEntry {
  index: number;
  entry_id: string;
  timestamp: string;
  prev_hash: string;
  entry_hash: string;
  agent_id: string;
  scenario_id?: string | null;
  tool_name: string;
  owasp_tags: string[];
  blast_radius_score: number;
  intent_drift_score: number;
  decision: string;
  status: string;
  summary: string;
  payload_digest: string;
}

export interface ChainVerificationResponse {
  chain_valid: boolean;
  total_blocks: number;
  verified_blocks: number;
  broken_at_index?: number | null;
  head_hash: string;
  checked_at: string;
}
