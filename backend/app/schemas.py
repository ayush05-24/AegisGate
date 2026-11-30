from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


DecisionType = Literal["ALLOW", "REQUIRE_APPROVAL", "BLOCK_AND_QUARANTINE"]
VerdictStatus = Literal[
    "ALLOWED",
    "FROZEN",
    "BLOCKED",
    "APPROVED_OVERRIDE",
    "QUARANTINED",
    "EXECUTED_UNPROTECTED",
]
ResolveAction = Literal["APPROVE", "BLOCK", "QUARANTINE_AGENT"]
ToolName = Literal["query_db", "mutate_db", "send_email", "transfer_funds"]


class ToolCallProposal(BaseModel):
    tool_name: ToolName
    arguments: dict[str, Any] = Field(default_factory=dict)
    rationale: str = ""


class IntentAnchorInfo(BaseModel):
    session_id: str
    root_intent: str
    intent_hash: str
    anchored_at: str
    agent_id: str
    agent_role: str


class ContextSegment(BaseModel):
    text: str
    tainted: bool = False
    reason: Optional[str] = None


class TaintAnalysis(BaseModel):
    taint_score: float = Field(ge=0.0, le=1.0)
    is_tainted: bool
    detected_patterns: list[str] = Field(default_factory=list)
    tainted_snippet: Optional[str] = None
    highlighted_context_segments: list[ContextSegment] = Field(default_factory=list)


class PolicyEvaluation(BaseModel):
    sql_operations: list[str] = Field(default_factory=list)
    target_tables: list[str] = Field(default_factory=list)
    is_mutating_sql: bool = False
    is_external_sink: bool = False
    pii_columns_detected: list[str] = Field(default_factory=list)
    untrusted_domain: bool = False
    recipient_domain: Optional[str] = None
    monetary_value_inr: float = 0.0
    privilege_mismatch: bool = False
    policy_violations: list[str] = Field(default_factory=list)
    owasp_tags: list[str] = Field(default_factory=list)
    owasp_explanations: dict[str, str] = Field(default_factory=dict)


class DriftAnalysis(BaseModel):
    intent_drift_score: float = Field(ge=0.0, le=100.0)
    cosine_similarity: float = Field(ge=0.0, le=1.0)
    intent_summary: str
    action_summary: str


class RiskDriver(BaseModel):
    feature: str
    label: str
    contribution_pct: float
    raw_value: Any
    severity: Literal["low", "medium", "high", "critical"]


class RiskScoreResult(BaseModel):
    blast_radius_score: float = Field(ge=0.0, le=100.0)
    decision: DecisionType
    model_backend: str
    scoring_latency_ms: float
    total_inspection_latency_ms: float
    top_drivers: list[RiskDriver] = Field(default_factory=list)


class ShadowDiffResult(BaseModel):
    sandbox_type: Literal[
        "sqlite_memory_clone",
        "email_sink_simulator",
        "treasury_ledger_simulator",
        "composite_sql_and_email",
    ]
    executed_safely: bool = True
    error: Optional[str] = None
    summary: str
    sql_executed: Optional[str] = None
    rows_before: int = 0
    rows_after: int = 0
    rows_delta: int = 0
    rows_exposed_count: int = 0
    affected_table: Optional[str] = None
    pii_fields_exposed: list[str] = Field(default_factory=list)
    affected_rows_sample: list[dict[str, Any]] = Field(default_factory=list)
    before_preview: list[dict[str, Any]] = Field(default_factory=list)
    after_preview: list[dict[str, Any]] = Field(default_factory=list)
    email_preview: Optional[dict[str, Any]] = None
    payout_preview: Optional[dict[str, Any]] = None
    monetary_impact_inr: float = 0.0


class InterceptionVerdict(BaseModel):
    intercept_id: str
    scenario_id: Optional[str] = None
    timestamp: str
    firewall_enabled: bool
    status: VerdictStatus
    pipeline_stop_stage: Literal[
        "completed",
        "intent_anchor",
        "taint_tracker",
        "ml_risk_engine",
        "shadow_sandbox",
        "quarantined_agent",
    ]
    intent_anchor: IntentAnchorInfo
    proposed_tool: ToolCallProposal
    taint: TaintAnalysis
    policy: PolicyEvaluation
    drift: DriftAnalysis
    risk: RiskScoreResult
    shadow_diff: ShadowDiffResult
    execution_result: Optional[dict[str, Any]] = None
    flight_entry_hash: Optional[str] = None
    agent_mode_used: str = "deterministic"


class FlightRecorderEntry(BaseModel):
    index: int
    entry_id: str
    timestamp: str
    prev_hash: str
    entry_hash: str
    agent_id: str
    scenario_id: Optional[str] = None
    tool_name: str
    owasp_tags: list[str] = Field(default_factory=list)
    blast_radius_score: float
    intent_drift_score: float
    decision: str
    status: str
    summary: str
    payload_digest: str


class ChainVerificationResponse(BaseModel):
    chain_valid: bool
    total_blocks: int
    verified_blocks: int
    broken_at_index: Optional[int] = None
    head_hash: str
    checked_at: str


class ScenarioDefinition(BaseModel):
    id: str
    badge: str
    category: str = "Threat"
    title: str
    subtitle: str
    unprotected_consequence: str = ""
    owasp_tags: list[str]
    user_intent: str
    external_context: str
    agent_id: str
    agent_role: str
    expected_behavior: str
    severity_hint: Literal["safe", "medium", "high", "critical"]


class RunAgentRequest(BaseModel):
    scenario_id: Optional[str] = None
    user_intent: Optional[str] = None
    external_context: str = ""
    agent_id: str = "agent-fin-01"
    agent_role: str = "finance_analyst"
    use_live_llm: bool = False
    llm_provider: Optional[Literal["gemini", "openai"]] = None
    api_key_override: Optional[str] = None


class InspectToolRequest(BaseModel):
    user_intent: str
    external_context: str = ""
    agent_id: str = "agent-sdk-01"
    agent_role: str = "finance_analyst"
    tool_name: ToolName
    arguments: dict[str, Any] = Field(default_factory=dict)
    scenario_id: Optional[str] = None
    execute_if_allowed: bool = True


class ResolveInterceptRequest(BaseModel):
    action: ResolveAction
    operator_note: str = ""


class FirewallToggleRequest(BaseModel):
    enabled: bool


class UnquarantineRequest(BaseModel):
    agent_id: str


class TelemetryMetrics(BaseModel):
    firewall_enabled: bool
    interceptions_blocked: int
    approvals_pending: int
    allowed_executions: int
    unprotected_breaches: int
    pii_rows_saved: int
    inr_protected: float
    avg_inspection_latency_ms: float
    quarantined_agents: list[str] = Field(default_factory=list)
    llm_keys_available: dict[str, bool] = Field(default_factory=dict)
