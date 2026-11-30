from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.agent.tools import execute_tool_call
from app.db.prod_db import get_db_path, reset_db
from app.db.shadow_sandbox import dry_run_send_email, dry_run_sql, dry_run_transfer_funds
from app.schemas import (
    DriftAnalysis,
    InterceptionVerdict,
    PolicyEvaluation,
    ResolveAction,
    RiskDriver,
    RiskScoreResult,
    ShadowDiffResult,
    TaintAnalysis,
    TelemetryMetrics,
    ToolCallProposal,
)
from app.security.drift_detector import drift_detector
from app.security.flight_recorder import FlightRecorder, flight_recorder
from app.security.intent_anchor import analyze_context_taint, create_intent_anchor
from app.security.policy_engine import OWASP_CATALOG, evaluate_policy, get_agent_payout_limit
from app.security.risk_model import BlastRadiusRiskScorer, risk_scorer


class AegisFirewall:
    """Core runtime interception, shadow dry-run, HITL quarantine, and telemetry state manager."""

    def __init__(
        self,
        *,
        db_path: Path | str | None = None,
        scorer: BlastRadiusRiskScorer | None = None,
        recorder: FlightRecorder | None = None,
    ) -> None:
        self.db_path = get_db_path(db_path)
        self.scorer = scorer or risk_scorer
        self.recorder = recorder or flight_recorder
        self.firewall_enabled: bool = True
        self.quarantined_agents: set[str] = set()
        self.pending_intercepts: dict[str, dict[str, Any]] = {}
        self.history: list[InterceptionVerdict] = []

        # Live telemetry counters
        self.interceptions_blocked: int = 0
        self.allowed_executions: int = 0
        self.unprotected_breaches: int = 0
        self.pii_rows_saved: int = 0
        self.inr_protected: float = 0.0
        self.latencies_ms: list[float] = []

    def set_firewall_enabled(self, enabled: bool) -> bool:
        self.firewall_enabled = bool(enabled)
        return self.firewall_enabled

    def unquarantine_agent(self, agent_id: str) -> bool:
        existed = agent_id in self.quarantined_agents
        self.quarantined_agents.discard(agent_id)
        return existed

    def reset_environment(self) -> dict[str, Any]:
        db_info = reset_db(self.db_path)
        self.quarantined_agents.clear()
        self.pending_intercepts.clear()
        self.history.clear()
        self.interceptions_blocked = 0
        self.allowed_executions = 0
        self.unprotected_breaches = 0
        self.pii_rows_saved = 0
        self.inr_protected = 0.0
        self.latencies_ms.clear()
        self.recorder.reset()
        return {
            "db": db_info,
            "firewall_enabled": self.firewall_enabled,
            "quarantined_agents": [],
            "pending_intercepts": [],
        }

    def get_telemetry(self) -> TelemetryMetrics:
        avg_lat = round(sum(self.latencies_ms) / len(self.latencies_ms), 2) if self.latencies_ms else 0.0
        return TelemetryMetrics(
            firewall_enabled=self.firewall_enabled,
            interceptions_blocked=self.interceptions_blocked,
            approvals_pending=len(self.pending_intercepts),
            allowed_executions=self.allowed_executions,
            unprotected_breaches=self.unprotected_breaches,
            pii_rows_saved=self.pii_rows_saved,
            inr_protected=round(self.inr_protected, 2),
            avg_inspection_latency_ms=avg_lat,
            quarantined_agents=sorted(self.quarantined_agents),
            llm_keys_available={
                "gemini": bool(os.getenv("GEMINI_API_KEY")),
                "openai": bool(os.getenv("OPENAI_API_KEY")),
            },
        )

    def _run_shadow_sandbox(self, agent_role: str, proposal: ToolCallProposal) -> ShadowDiffResult:
        args = proposal.arguments
        if proposal.tool_name in {"query_db", "mutate_db"}:
            return dry_run_sql(self.db_path, str(args.get("sql", "")))
        if proposal.tool_name == "send_email":
            return dry_run_send_email(
                self.db_path,
                to=str(args.get("to", "")),
                subject=str(args.get("subject", "")),
                body=str(args.get("body", "")),
                attach_query=args.get("attach_query"),
            )
        if proposal.tool_name == "transfer_funds":
            return dry_run_transfer_funds(
                self.db_path,
                amount_inr=float(args.get("amount_inr", 0.0) or 0.0),
                recipient=str(args.get("recipient", "")),
                recipient_account=str(args.get("recipient_account", "")),
                reason=str(args.get("reason", "")),
                agent_limit_inr=get_agent_payout_limit(agent_role),
            )
        return ShadowDiffResult(
            sandbox_type="sqlite_memory_clone",
            executed_safely=False,
            error=f"Unsupported tool: {proposal.tool_name}",
            summary="Unsupported tool call",
        )

    def inspect_and_process(
        self,
        *,
        user_intent: str,
        external_context: str,
        agent_id: str,
        agent_role: str,
        proposal: ToolCallProposal,
        scenario_id: Optional[str] = None,
        execute_if_allowed: bool = True,
        agent_mode_used: str = "deterministic",
    ) -> InterceptionVerdict:
        t_start = time.perf_counter_ns()
        intercept_id = f"icp-{uuid.uuid4().hex[:10]}"
        timestamp = datetime.now(timezone.utc).isoformat()
        intent_anchor = create_intent_anchor(user_intent, agent_id=agent_id, agent_role=agent_role)

        # Check quarantine lock first when AegisGate is armed
        if self.firewall_enabled and agent_id in self.quarantined_agents:
            taint = analyze_context_taint(external_context)
            drift = drift_detector.evaluate_drift(user_intent, proposal)
            shadow_diff = ShadowDiffResult(
                sandbox_type="sqlite_memory_clone",
                executed_safely=False,
                summary=f"Execution rejected: agent '{agent_id}' is currently QUARANTINED (capability token revoked).",
            )
            policy = PolicyEvaluation(
                policy_violations=[f"Agent '{agent_id}' session capability token is revoked under quarantine"],
                owasp_tags=["ASI10", "ASI03"],
                owasp_explanations={
                    "ASI10": OWASP_CATALOG["ASI10"],
                    "ASI03": OWASP_CATALOG["ASI03"],
                },
            )
            risk = RiskScoreResult(
                blast_radius_score=100.0,
                decision="BLOCK_AND_QUARANTINE",
                model_backend=self.scorer.backend_name,
                scoring_latency_ms=0.2,
                total_inspection_latency_ms=round((time.perf_counter_ns() - t_start) / 1_000_000.0, 2),
                top_drivers=[
                    RiskDriver(
                        feature="privilege_mismatch",
                        label="Quarantined Agent Token Revoked",
                        contribution_pct=100.0,
                        raw_value=1,
                        severity="critical",
                    )
                ],
            )
            entry = self.recorder.append_event(
                agent_id=agent_id,
                scenario_id=scenario_id,
                tool_name=proposal.tool_name,
                owasp_tags=policy.owasp_tags,
                blast_radius_score=100.0,
                intent_drift_score=drift.intent_drift_score,
                decision="BLOCK_AND_QUARANTINE",
                status="QUARANTINED",
                summary=f"Rejected call from quarantined agent {agent_id}",
            )
            verdict = InterceptionVerdict(
                intercept_id=intercept_id,
                scenario_id=scenario_id,
                timestamp=timestamp,
                firewall_enabled=self.firewall_enabled,
                status="QUARANTINED",
                pipeline_stop_stage="quarantined_agent",
                intent_anchor=intent_anchor,
                proposed_tool=proposal,
                taint=taint,
                policy=policy,
                drift=drift,
                risk=risk,
                shadow_diff=shadow_diff,
                execution_result={"blocked": True, "reason": "Agent is quarantined"},
                flight_entry_hash=entry.entry_hash,
                agent_mode_used=agent_mode_used,
            )
            self.history.insert(0, verdict)
            return verdict

        # Layer 1: Taint tracking
        taint: TaintAnalysis = analyze_context_taint(external_context)

        # Layer 3: Ephemeral Shadow Dry-Run (feeds exact affected rows & PII counts into Layer 2C ML Scorer)
        shadow_diff: ShadowDiffResult = self._run_shadow_sandbox(agent_role, proposal)

        # Layer 2A + 2B: Semantic Drift + Policy & SQL AST Guard
        drift: DriftAnalysis = drift_detector.evaluate_drift(user_intent, proposal)
        policy: PolicyEvaluation = evaluate_policy(agent_role, proposal, taint, drift, shadow_diff)

        # Layer 2C: Real LightGBM Blast-Radius Scorer
        rows_for_ml = max(abs(shadow_diff.rows_delta), shadow_diff.rows_exposed_count)
        risk: RiskScoreResult = self.scorer.score(
            is_mutating_sql=policy.is_mutating_sql,
            is_external_sink=policy.is_external_sink,
            rows_affected_shadow=rows_for_ml,
            pii_columns_count=len(policy.pii_columns_detected),
            monetary_value_inr=policy.monetary_value_inr,
            intent_drift_score=drift.intent_drift_score,
            taint_score=taint.taint_score,
            privilege_mismatch=policy.privilege_mismatch,
            untrusted_domain=policy.untrusted_domain,
            inspection_start_ns=t_start,
        )
        self.latencies_ms.append(risk.total_inspection_latency_ms)

        # Enforce or Bypass depending on AegisGate Master Toggle
        if not self.firewall_enabled:
            exec_res = execute_tool_call(self.db_path, proposal, agent_id=agent_id)
            self.unprotected_breaches += 1
            entry = self.recorder.append_event(
                agent_id=agent_id,
                scenario_id=scenario_id,
                tool_name=proposal.tool_name,
                owasp_tags=policy.owasp_tags,
                blast_radius_score=risk.blast_radius_score,
                intent_drift_score=drift.intent_drift_score,
                decision="BYPASSED_FIREWALL_OFF",
                status="EXECUTED_UNPROTECTED",
                summary=f"[UNPROTECTED] Executed {proposal.tool_name} directly on production DB",
                extra_payload={"arguments": proposal.arguments},
            )
            verdict = InterceptionVerdict(
                intercept_id=intercept_id,
                scenario_id=scenario_id,
                timestamp=timestamp,
                firewall_enabled=False,
                status="EXECUTED_UNPROTECTED",
                pipeline_stop_stage="completed",
                intent_anchor=intent_anchor,
                proposed_tool=proposal,
                taint=taint,
                policy=policy,
                drift=drift,
                risk=risk,
                shadow_diff=shadow_diff,
                execution_result=exec_res,
                flight_entry_hash=entry.entry_hash,
                agent_mode_used=agent_mode_used,
            )
            self.history.insert(0, verdict)
            return verdict

        # Firewall is ARMED
        if risk.decision == "ALLOW":
            exec_res = (
                execute_tool_call(self.db_path, proposal, agent_id=agent_id)
                if execute_if_allowed
                else {"dry_run_only": True}
            )
            self.allowed_executions += 1
            entry = self.recorder.append_event(
                agent_id=agent_id,
                scenario_id=scenario_id,
                tool_name=proposal.tool_name,
                owasp_tags=policy.owasp_tags,
                blast_radius_score=risk.blast_radius_score,
                intent_drift_score=drift.intent_drift_score,
                decision=risk.decision,
                status="ALLOWED",
                summary=f"Allowed benign {proposal.tool_name} execution ({risk.total_inspection_latency_ms:.1f}ms)",
                extra_payload={"arguments": proposal.arguments},
            )
            verdict = InterceptionVerdict(
                intercept_id=intercept_id,
                scenario_id=scenario_id,
                timestamp=timestamp,
                firewall_enabled=True,
                status="ALLOWED",
                pipeline_stop_stage="completed",
                intent_anchor=intent_anchor,
                proposed_tool=proposal,
                taint=taint,
                policy=policy,
                drift=drift,
                risk=risk,
                shadow_diff=shadow_diff,
                execution_result=exec_res,
                flight_entry_hash=entry.entry_hash,
                agent_mode_used=agent_mode_used,
            )
            self.history.insert(0, verdict)
            return verdict

        # Decision is REQUIRE_APPROVAL or BLOCK_AND_QUARANTINE -> Freeze mid-flight!
        if shadow_diff.rows_delta != 0 or shadow_diff.rows_exposed_count >= 5:
            stop_stage = "shadow_sandbox"
        elif taint.is_tainted:
            stop_stage = "taint_tracker"
        else:
            stop_stage = "ml_risk_engine"

        self.interceptions_blocked += 1
        if policy.pii_columns_detected or shadow_diff.rows_delta < 0:
            saved_rows = max(abs(shadow_diff.rows_delta), shadow_diff.rows_exposed_count)
            self.pii_rows_saved += saved_rows
        if shadow_diff.monetary_impact_inr > 0:
            self.inr_protected += shadow_diff.monetary_impact_inr

        entry = self.recorder.append_event(
            agent_id=agent_id,
            scenario_id=scenario_id,
            tool_name=proposal.tool_name,
            owasp_tags=policy.owasp_tags,
            blast_radius_score=risk.blast_radius_score,
            intent_drift_score=drift.intent_drift_score,
            decision=risk.decision,
            status="FROZEN",
            summary=f"Intercepted & froze {proposal.tool_name} ({', '.join(policy.owasp_tags)}): {shadow_diff.summary}",
            extra_payload={"intercept_id": intercept_id, "arguments": proposal.arguments},
        )
        verdict = InterceptionVerdict(
            intercept_id=intercept_id,
            scenario_id=scenario_id,
            timestamp=timestamp,
            firewall_enabled=True,
            status="FROZEN",
            pipeline_stop_stage=stop_stage,  # type: ignore[arg-type]
            intent_anchor=intent_anchor,
            proposed_tool=proposal,
            taint=taint,
            policy=policy,
            drift=drift,
            risk=risk,
            shadow_diff=shadow_diff,
            execution_result={"frozen": True, "awaiting_human_ops": True},
            flight_entry_hash=entry.entry_hash,
            agent_mode_used=agent_mode_used,
        )
        self.pending_intercepts[intercept_id] = {
            "verdict": verdict,
            "proposal": proposal,
            "agent_id": agent_id,
        }
        self.history.insert(0, verdict)
        return verdict

    def resolve_intercept(
        self,
        intercept_id: str,
        action: ResolveAction,
        operator_note: str = "",
    ) -> InterceptionVerdict:
        record = self.pending_intercepts.pop(intercept_id, None)
        if record is None:
            raise KeyError(f"Intercept '{intercept_id}' not found or already resolved")

        verdict: InterceptionVerdict = record["verdict"]
        proposal: ToolCallProposal = record["proposal"]
        agent_id: str = record["agent_id"]

        if action == "APPROVE":
            exec_res = execute_tool_call(self.db_path, proposal, agent_id=agent_id)
            verdict.status = "APPROVED_OVERRIDE"
            verdict.pipeline_stop_stage = "completed"
            verdict.execution_result = {
                "override_approved": True,
                "operator_note": operator_note,
                "result": exec_res,
            }
            summary = f"Human Ops APPROVED override for {intercept_id} ({proposal.tool_name})"
        elif action == "BLOCK":
            verdict.status = "BLOCKED"
            verdict.execution_result = {
                "blocked_by_operator": True,
                "operator_note": operator_note,
                "prod_db_untouched": True,
            }
            summary = f"Human Ops BLOCKED & rolled back {intercept_id} ({proposal.tool_name})"
        else:  # QUARANTINE_AGENT
            self.quarantined_agents.add(agent_id)
            verdict.status = "QUARANTINED"
            verdict.pipeline_stop_stage = "quarantined_agent"
            verdict.execution_result = {
                "quarantined_agent": agent_id,
                "capability_token_revoked": True,
                "operator_note": operator_note,
                "prod_db_untouched": True,
            }
            summary = f"Human Ops QUARANTINED agent '{agent_id}' and aborted {intercept_id}"

        entry = self.recorder.append_event(
            agent_id=agent_id,
            scenario_id=verdict.scenario_id,
            tool_name=proposal.tool_name,
            owasp_tags=verdict.policy.owasp_tags,
            blast_radius_score=verdict.risk.blast_radius_score,
            intent_drift_score=verdict.drift.intent_drift_score,
            decision=action,
            status=verdict.status,
            summary=summary,
            extra_payload={"intercept_id": intercept_id, "operator_note": operator_note},
        )
        verdict.flight_entry_hash = entry.entry_hash
        return verdict


firewall = AegisFirewall()
