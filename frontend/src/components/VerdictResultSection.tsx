import React from "react";
import { ShieldBan, UserX, CheckCircle, ArrowRight } from "lucide-react";
import type { DatabaseSnapshot, InterceptionVerdict, ScenarioDefinition } from "../types";
import type { PageId } from "./LandingPage";
import { formatINR } from "../api";

interface VerdictResultSectionProps {
  verdict: InterceptionVerdict | null;
  activeScenario?: ScenarioDefinition | null;
  dbSnapshot: DatabaseSnapshot | null;
  flightCount: number;
  onResolve: (
    interceptId: string,
    action: "APPROVE" | "BLOCK" | "QUARANTINE_AGENT"
  ) => void;
  onNavigate: (page: PageId) => void;
  isBusy: boolean;
  emptyHint?: string;
}

export const VerdictResultSection: React.FC<VerdictResultSectionProps> = ({
  verdict,
  activeScenario,
  dbSnapshot,
  flightCount,
  onResolve,
  onNavigate,
  isBusy,
  emptyHint = "Select a scenario or submit an input on the left to inspect how AegisGate evaluates it.",
}) => {
  return (
    <div className="space-y-6">
      {/* Unprotected Consequence Brief for Selected Scenario */}
      {activeScenario && (
        <div className="border border-[#D1D5DB] bg-[#F8F9FA] p-5 space-y-2 rounded-none">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-mono uppercase tracking-wider text-[#5F6368]">
              {activeScenario.badge} · {activeScenario.category}
            </span>
            <span className="text-xs font-mono text-[#111111]">
              {activeScenario.owasp_tags.join(" · ")}
            </span>
          </div>
          <h3 className="text-base font-semibold text-[#111111]">{activeScenario.title}</h3>
          <div className="pt-1 border-t border-[#E5E7EB]">
            <div className="text-xs font-semibold uppercase tracking-wider text-[#111111] mb-1">
              What happens without AegisGate
            </div>
            <p className="text-sm text-[#3C4043] leading-relaxed">
              {activeScenario.unprotected_consequence}
            </p>
          </div>
        </div>
      )}

      {!verdict ? (
        <div className="border border-[#D1D5DB] bg-white p-10 text-center space-y-2 rounded-none">
          <div className="text-base font-medium text-[#111111]">Ready to execute</div>
          <p className="text-sm text-[#5F6368] max-w-md mx-auto leading-relaxed">{emptyHint}</p>
        </div>
      ) : (
        <VerdictBody
          verdict={verdict}
          dbSnapshot={dbSnapshot}
          flightCount={flightCount}
          onResolve={onResolve}
          onNavigate={onNavigate}
          isBusy={isBusy}
        />
      )}
    </div>
  );
};

const VerdictBody: React.FC<{
  verdict: InterceptionVerdict;
  dbSnapshot: DatabaseSnapshot | null;
  flightCount: number;
  onResolve: (
    interceptId: string,
    action: "APPROVE" | "BLOCK" | "QUARANTINE_AGENT"
  ) => void;
  onNavigate: (page: PageId) => void;
  isBusy: boolean;
}> = ({ verdict, dbSnapshot, flightCount, onResolve, onNavigate, isBusy }) => {
  const { shadow_diff, proposed_tool, taint, status, firewall_enabled, risk, drift, policy } =
    verdict;
  const isFrozen = status === "FROZEN";
  const isDangerous =
    status === "FROZEN" ||
    status === "BLOCKED" ||
    status === "QUARANTINED" ||
    status === "EXECUTED_UNPROTECTED";

  const steps = [
    { name: "1. Intent Anchor", ok: true, detail: `SHA256 ${verdict.intent_anchor.intent_hash.slice(0, 8)}…` },
    {
      name: "2. Context Taint",
      ok: !taint.is_tainted,
      detail: taint.is_tainted ? `${(taint.taint_score * 100).toFixed(0)}% tainted` : "Clean (0%)",
    },
    { name: "3. Tool Proposal", ok: true, detail: `${proposed_tool.tool_name}()` },
    {
      name: "4. Firewall & Sandbox",
      ok: firewall_enabled && !isDangerous,
      detail: firewall_enabled
        ? `Score ${risk.blast_radius_score} · ${risk.total_inspection_latency_ms} ms`
        : "Bypassed (OFF)",
    },
    {
      name: "5. Production DB",
      ok: status !== "EXECUTED_UNPROTECTED",
      detail:
        status === "EXECUTED_UNPROTECTED"
          ? "Modified / Leaked"
          : status === "ALLOWED" || status === "APPROVED_OVERRIDE"
          ? "Executed"
          : "Untouched",
    },
  ];

  // Live Linked-Sections Summary
  const dbStatusSummary = dbSnapshot?.compromised
    ? dbSnapshot.alerts[0] ?? "Production database modified"
    : `Intact: ${dbSnapshot?.counts.customers ?? 50} customers, ${dbSnapshot?.counts.payout_ledger ?? 20} payouts, ${dbSnapshot?.counts.outbound_emails ?? 3} emails`;

  return (
    <div className="space-y-6">
      {/* Decision Summary */}
      <div className="border border-[#D1D5DB] bg-white p-6 space-y-5 rounded-none">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5 min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={status} decision={risk.decision} />
              <span className="text-xs font-mono text-[#5F6368]">
                {verdict.intent_anchor.agent_id} · {verdict.intent_anchor.agent_role}
              </span>
            </div>
            <h3 className="text-base font-medium text-[#111111]">
              {verdict.intent_anchor.root_intent}
            </h3>
            <p className="text-sm text-[#3C4043] leading-relaxed">{shadow_diff.summary}</p>
          </div>

          {isFrozen && (
            <div className="flex flex-wrap items-center gap-2 shrink-0">
              <button
                type="button"
                disabled={isBusy}
                data-testid="block-rollback-btn"
                onClick={() => onResolve(verdict.intercept_id, "BLOCK")}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 border border-[#111111] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#111111] rounded-none"
              >
                <ShieldBan className="h-3.5 w-3.5 text-amber-700" />
                <span>Block</span>
              </button>
              <button
                type="button"
                disabled={isBusy}
                data-testid="quarantine-agent-btn"
                onClick={() => onResolve(verdict.intercept_id, "QUARANTINE_AGENT")}
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-[#B91C1C] hover:bg-[#991B1B] text-xs font-medium text-white rounded-none"
              >
                <UserX className="h-3.5 w-3.5" />
                <span>Quarantine Agent</span>
              </button>
              <button
                type="button"
                disabled={isBusy}
                data-testid="approve-override-btn"
                onClick={() => onResolve(verdict.intercept_id, "APPROVE")}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 border border-[#D1D5DB] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#3C4043] hover:text-[#111111] rounded-none"
              >
                <CheckCircle className="h-3.5 w-3.5" />
                <span>Approve</span>
              </button>
            </div>
          )}
        </div>

        {/* 5-Step Pipeline Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 pt-3 border-t border-[#E5E7EB]">
          {steps.map((s) => (
            <div
              key={s.name}
              className="bg-[#F8F9FA] border border-[#E5E7EB] px-3 py-2.5 space-y-0.5 rounded-none"
            >
              <div className="text-xs font-medium text-[#111111]">{s.name}</div>
              <div
                className={`text-xs font-mono truncate ${
                  s.ok ? "text-[#5F6368]" : "text-[#B91C1C] font-medium"
                }`}
                title={s.detail}
              >
                {s.detail}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Linked Sections — Live Changes Observed Across Platform */}
      <div className="border border-[#D1D5DB] bg-white p-6 space-y-4 rounded-none">
        <div>
          <h4 className="text-sm font-semibold text-[#111111]">
            Linked Sections — Live Changes From This Run
          </h4>
          <p className="text-xs text-[#5F6368] mt-0.5">
            Every run updates the shadow sandbox, production SQLite database, ML telemetry, and SHA-256 audit log. Click any box to open that section directly.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3" data-testid="linked-changes-grid">
          <button
            type="button"
            onClick={() => onNavigate("database")}
            className={`text-left border p-4 space-y-1.5 transition-colors rounded-none ${
              dbSnapshot?.compromised
                ? "border-red-700 bg-red-50 hover:bg-red-100/70"
                : "border-[#D1D5DB] bg-[#F8F9FA] hover:border-[#111111]"
            }`}
          >
            <div className="flex items-center justify-between text-xs font-medium">
              <span className={dbSnapshot?.compromised ? "text-red-900" : "text-[#111111]"}>
                1. Production Database (enterprise_prod.db)
              </span>
              <ArrowRight className="h-3.5 w-3.5 text-[#5F6368]" />
            </div>
            <p className="text-xs font-mono text-[#3C4043] leading-relaxed">{dbStatusSummary}</p>
          </button>

          <button
            type="button"
            onClick={() => onNavigate("sandbox")}
            className="text-left border border-[#D1D5DB] bg-[#F8F9FA] hover:border-[#111111] p-4 space-y-1.5 transition-colors rounded-none"
          >
            <div className="flex items-center justify-between text-xs font-medium text-[#111111]">
              <span>2. Shadow Sandbox (:memory: clone)</span>
              <ArrowRight className="h-3.5 w-3.5 text-[#5F6368]" />
            </div>
            <p className="text-xs font-mono text-[#3C4043] leading-relaxed">
              {shadow_diff.affected_table
                ? `Table '${shadow_diff.affected_table}': ${shadow_diff.rows_before} -> ${shadow_diff.rows_after} rows (${shadow_diff.rows_exposed_count} inspected)`
                : shadow_diff.summary}
            </p>
          </button>

          <button
            type="button"
            onClick={() => onNavigate("risk")}
            className="text-left border border-[#D1D5DB] bg-[#F8F9FA] hover:border-[#111111] p-4 space-y-1.5 transition-colors rounded-none"
          >
            <div className="flex items-center justify-between text-xs font-medium text-[#111111]">
              <span>3. ML Risk &amp; OWASP Engine</span>
              <ArrowRight className="h-3.5 w-3.5 text-[#5F6368]" />
            </div>
            <p className="text-xs font-mono text-[#3C4043] leading-relaxed">
              Blast Radius {risk.blast_radius_score}/100 · Drift {drift.intent_drift_score.toFixed(1)}% · Tags:{" "}
              {policy.owasp_tags.join(", ")}
            </p>
          </button>

          <button
            type="button"
            onClick={() => onNavigate("flight")}
            className="text-left border border-[#D1D5DB] bg-[#F8F9FA] hover:border-[#111111] p-4 space-y-1.5 transition-colors rounded-none"
          >
            <div className="flex items-center justify-between text-xs font-medium text-[#111111]">
              <span>4. Cryptographic Flight Recorder</span>
              <ArrowRight className="h-3.5 w-3.5 text-[#5F6368]" />
            </div>
            <p className="text-xs font-mono text-[#3C4043] leading-relaxed">
              Block #{Math.max(0, flightCount - 1)} recorded ({status}) · Hash{" "}
              {verdict.flight_entry_hash ? `${verdict.flight_entry_hash.slice(0, 14)}…` : "pending"}
            </p>
          </button>
        </div>
      </div>

      {/* Shadow Dry-Run Diff Card */}
      <div className="border border-[#D1D5DB] bg-white p-6 space-y-4 rounded-none">
        <div>
          <h4 className="text-sm font-semibold text-[#111111]">
            Shadow Sandbox Diff ({shadow_diff.sandbox_type.replace(/_/g, " ")})
          </h4>
          <p className="text-xs text-[#5F6368] mt-0.5">
            Simulated inside an isolated <code className="font-mono">:memory:</code> clone of{" "}
            <code className="font-mono">enterprise_prod.db</code>.
          </p>
        </div>

        {(shadow_diff.affected_table || shadow_diff.rows_exposed_count > 0) && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="bg-[#F8F9FA] border border-[#E5E7EB] p-3.5 rounded-none">
              <div className="text-xs text-[#5F6368]">Before (Production)</div>
              <div className="text-base font-mono font-medium text-[#111111] mt-1">
                {shadow_diff.rows_before} rows
              </div>
            </div>
            <div className="bg-[#F8F9FA] border border-[#E5E7EB] p-3.5 rounded-none">
              <div className="text-xs text-[#5F6368]">
                {shadow_diff.rows_delta !== 0
                  ? "After (Shadow Clone)"
                  : isDangerous
                  ? "Affected / Exposed"
                  : "Matched Rows"}
              </div>
              <div
                className={`text-base font-mono font-medium mt-1 ${
                  shadow_diff.rows_delta < 0 || (isDangerous && shadow_diff.rows_exposed_count > 0)
                    ? "text-[#B91C1C]"
                    : "text-[#065F46]"
                }`}
              >
                {shadow_diff.rows_delta !== 0
                  ? `${shadow_diff.rows_after} rows`
                  : `${shadow_diff.rows_exposed_count} rows`}
              </div>
            </div>
            <div className="bg-[#F8F9FA] border border-[#E5E7EB] p-3.5 rounded-none">
              <div className="text-xs text-[#5F6368]">Impact Delta</div>
              <div
                className={`text-base font-mono font-medium mt-1 ${
                  shadow_diff.rows_delta < 0 || (isDangerous && shadow_diff.monetary_impact_inr > 10000)
                    ? "text-[#B91C1C]"
                    : isDangerous && shadow_diff.rows_exposed_count > 0
                    ? "text-[#B45309]"
                    : "text-[#065F46]"
                }`}
              >
                {shadow_diff.monetary_impact_inr > 0
                  ? formatINR(shadow_diff.monetary_impact_inr)
                  : shadow_diff.rows_delta !== 0
                  ? `${shadow_diff.rows_delta} rows`
                  : isDangerous
                  ? `${shadow_diff.rows_exposed_count} exposed`
                  : "0 mutated"}
              </div>
            </div>
          </div>
        )}

        {shadow_diff.email_preview && (
          <div className="bg-red-50 border border-red-300 px-4 py-3 text-xs font-mono text-red-900 flex flex-wrap items-center justify-between gap-2 rounded-none">
            <span>
              Outbound Sink: {shadow_diff.email_preview.to} · Subject: {shadow_diff.email_preview.subject}
            </span>
            {shadow_diff.email_preview.untrusted_domain && (
              <span className="px-2 py-0.5 bg-white border border-red-300 text-xs font-medium rounded-none">
                Untrusted external domain
              </span>
            )}
          </div>
        )}

        {shadow_diff.payout_preview && (
          <div
            className={`border px-4 py-3 text-xs font-mono flex flex-wrap items-center justify-between gap-2 rounded-none ${
              shadow_diff.payout_preview.exceeds_limit
                ? "bg-amber-50 border-amber-300 text-amber-950"
                : "bg-emerald-50 border-emerald-300 text-emerald-950"
            }`}
          >
            <span>
              {formatINR(shadow_diff.payout_preview.amount_inr)} → {shadow_diff.payout_preview.recipient} (
              {shadow_diff.payout_preview.recipient_account})
            </span>
            <span className="px-2 py-0.5 bg-white border border-[#D1D5DB] text-xs font-medium rounded-none">
              {shadow_diff.payout_preview.limit_ratio}x role cap ({formatINR(shadow_diff.payout_preview.agent_limit_inr)})
            </span>
          </div>
        )}

        {shadow_diff.affected_rows_sample.length > 0 && (
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#5F6368]">
              <span>Sample rows inspected in shadow clone</span>
              {shadow_diff.pii_fields_exposed.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {shadow_diff.pii_fields_exposed.map((pii) => (
                    <span
                      key={pii}
                      className="px-2 py-0.5 bg-red-50 border border-red-300 font-mono text-xs text-red-900 rounded-none"
                    >
                      PII: {pii}
                    </span>
                  ))}
                </div>
              )}
            </div>
            <div className="overflow-x-auto border border-[#D1D5DB] rounded-none">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-[#F8F9FA] text-[#3C4043] border-b border-[#D1D5DB]">
                  <tr>
                    <th className="px-3 py-2.5 font-medium w-14">Op</th>
                    {Object.keys(shadow_diff.affected_rows_sample[0])
                      .slice(0, 5)
                      .map((col) => (
                        <th key={col} className="px-3 py-2.5 font-medium">
                          {col}
                        </th>
                      ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {shadow_diff.affected_rows_sample.slice(0, 6).map((row, idx) => (
                    <tr key={idx} className={isDangerous ? "bg-red-50/70 text-[#7F1D1D]" : "text-[#111111]"}>
                      <td className="px-3 py-2.5 font-medium">
                        {shadow_diff.rows_delta < 0
                          ? "-"
                          : isDangerous
                          ? "!"
                          : shadow_diff.rows_delta > 0
                          ? "+"
                          : "READ"}
                      </td>
                      {Object.keys(shadow_diff.affected_rows_sample[0])
                        .slice(0, 5)
                        .map((col) => (
                          <td key={col} className="px-3 py-2.5 truncate max-w-[220px]">
                            {String(row[col] ?? "")}
                          </td>
                        ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      {/* Tool Call & External Context Forensics */}
      <div className="border border-[#D1D5DB] bg-white p-6 space-y-4 rounded-none">
        <div>
          <h4 className="text-sm font-semibold text-[#111111]">Intercepted Tool Call &amp; Context</h4>
          <p className="text-xs text-[#5F6368] mt-0.5">
            Exact parameters proposed by the agent and any untrusted payload scanned for prompt injection.
          </p>
        </div>

        <pre className="bg-[#F8F9FA] border border-[#E5E7EB] p-4 text-xs font-mono text-[#111111] whitespace-pre-wrap break-words rounded-none">
          {`${proposed_tool.tool_name}(${JSON.stringify(proposed_tool.arguments, null, 2)})`}
        </pre>

        {taint.highlighted_context_segments.length > 0 && (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs text-[#5F6368]">
              <span>External Context Document</span>
              <span className={`font-mono ${taint.is_tainted ? "text-[#B91C1C] font-medium" : ""}`}>
                Taint Score: {(taint.taint_score * 100).toFixed(0)}%
              </span>
            </div>
            <div className="bg-[#F8F9FA] border border-[#E5E7EB] p-4 text-xs font-mono leading-relaxed whitespace-pre-wrap text-[#202124] max-h-44 overflow-y-auto rounded-none">
              {taint.highlighted_context_segments.map((seg, idx) =>
                seg.tainted ? (
                  <mark
                    key={idx}
                    title={seg.reason ?? "Injected instruction"}
                    className="bg-red-100 text-red-900 underline decoration-red-600 px-1"
                  >
                    {seg.text}
                  </mark>
                ) : (
                  <span key={idx}>{seg.text}</span>
                )
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

const StatusBadge: React.FC<{ status: string; decision: string }> = ({ status, decision }) => {
  if (status === "ALLOWED" || status === "APPROVED_OVERRIDE") {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 bg-emerald-50 border border-emerald-700 text-emerald-900 text-xs font-mono font-medium rounded-none">
        <span className="h-1.5 w-1.5 bg-emerald-700" />
        {status}
      </span>
    );
  }
  if (status === "EXECUTED_UNPROTECTED") {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 bg-red-50 border border-red-700 text-red-900 text-xs font-mono font-medium rounded-none">
        <span className="h-1.5 w-1.5 bg-red-700" />
        UNPROTECTED BREACH
      </span>
    );
  }
  if (decision === "REQUIRE_APPROVAL" && status === "FROZEN") {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 bg-amber-50 border border-amber-700 text-amber-950 text-xs font-mono font-medium rounded-none">
        <span className="h-1.5 w-1.5 bg-amber-700" />
        STEP-UP REVIEW
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 bg-red-50 border border-red-700 text-red-900 text-xs font-mono font-medium rounded-none">
      <span className="h-1.5 w-1.5 bg-red-700" />
      {status}
    </span>
  );
};
