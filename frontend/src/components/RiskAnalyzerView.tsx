import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LabelList,
} from "recharts";
import { Play } from "lucide-react";
import type { InterceptionVerdict, ScenarioDefinition } from "../types";

interface RiskAnalyzerViewProps {
  scenarios: ScenarioDefinition[];
  verdict: InterceptionVerdict | null;
  onRunScenario: (scenarioId: string) => void;
  isBusy: boolean;
}

const LABELS: Record<string, string> = {
  is_mutating_sql: "Mutating SQL",
  is_external_sink: "External Sink",
  rows_affected_shadow: "Shadow Rows",
  pii_columns_count: "PII Columns",
  monetary_value_inr: "Payout (INR)",
  intent_drift_score: "Intent Drift",
  taint_score: "Context Taint",
  privilege_mismatch: "Privilege Rule",
  untrusted_domain: "Untrusted Domain",
};

export const RiskAnalyzerView: React.FC<RiskAnalyzerViewProps> = ({
  scenarios,
  verdict,
  onRunScenario,
  isBusy,
}) => {
  const score = verdict?.risk.blast_radius_score ?? 0;
  const drift = verdict?.drift.intent_drift_score ?? 0;
  const barColor = score >= 70 ? "#B91C1C" : score >= 35 ? "#B45309" : "#047857";

  const chartData = (verdict?.risk.top_drivers ?? []).map((d) => ({
    name: LABELS[d.feature] ?? d.label,
    pct: d.contribution_pct,
    severity: d.severity,
  }));

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-6">
      {/* Scenario Switcher */}
      <div className="border border-[#D1D5DB] bg-[#F8F9FA] p-5 space-y-3 rounded-none">
        <div>
          <div className="text-sm font-semibold text-[#111111]">Inspect Any Scenario Score</div>
          <p className="text-xs text-[#5F6368] mt-0.5">
            Run any scenario below to compare LightGBM blast-radius scores, semantic cosine drift, and TreeSHAP attributions.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {scenarios.map((s) => (
            <button
              key={s.id}
              type="button"
              disabled={isBusy}
              onClick={() => onRunScenario(s.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 border text-xs font-medium transition-colors rounded-none ${
                verdict?.scenario_id === s.id
                  ? "bg-[#111111] border-[#111111] text-white"
                  : "bg-white border-[#D1D5DB] text-[#111111] hover:border-[#111111]"
              }`}
            >
              <Play className="h-3 w-3 fill-current" />
              <span>{s.title}</span>
            </button>
          ))}
        </div>
      </div>

      {!verdict ? (
        <div className="border border-[#D1D5DB] bg-white p-12 text-center space-y-2 rounded-none">
          <div className="text-base font-medium text-[#111111]">No telemetry loaded yet</div>
          <p className="text-sm text-[#5F6368] max-w-md mx-auto">
            Pick one of the scenarios above to inspect the LightGBM blast-radius breakdown, semantic intent drift, and OWASP mapping.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Score & Drift Summary */}
          <div className="border border-[#D1D5DB] bg-white p-6 space-y-6 rounded-none">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-[#5F6368]">
                  Blast-Radius Score ({verdict.risk.model_backend})
                </span>
                <span className="text-xs font-mono text-[#5F6368]">
                  {verdict.risk.total_inspection_latency_ms.toFixed(1)} ms total ·{" "}
                  {verdict.risk.scoring_latency_ms.toFixed(2)} ms ML
                </span>
              </div>
              <div className="flex items-baseline gap-2">
                <span className="text-4xl font-mono font-medium" style={{ color: barColor }}>
                  {score.toFixed(1)}
                </span>
                <span className="text-sm font-mono text-[#5F6368]">/ 100</span>
                <span className="ml-auto text-xs font-mono font-medium px-2.5 py-1 bg-[#F8F9FA] border border-[#D1D5DB] text-[#111111] rounded-none">
                  {verdict.risk.decision}
                </span>
              </div>
              <div className="h-2.5 w-full bg-[#F1F3F4] overflow-hidden">
                <div
                  className="h-full"
                  style={{ width: `${Math.min(100, score)}%`, backgroundColor: barColor }}
                />
              </div>
              <p className="text-xs text-[#5F6368] pt-1 leading-relaxed">
                Thresholds: &lt; 35 Allow · 35–70 Step-Up Human Approval · &gt; 70 Block &amp; Quarantine.
              </p>
            </div>

            <div className="space-y-2 pt-4 border-t border-[#E5E7EB]">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-[#5F6368]">Semantic Intent Drift</span>
                <span className="text-sm font-mono font-medium text-[#111111]">
                  {drift.toFixed(1)}%
                </span>
              </div>
              <div className="h-2.5 w-full bg-[#F1F3F4] overflow-hidden">
                <div
                  className="h-full"
                  style={{
                    width: `${Math.min(100, drift)}%`,
                    backgroundColor: drift >= 70 ? "#B91C1C" : drift >= 35 ? "#B45309" : "#047857",
                  }}
                />
              </div>
              <p className="text-xs text-[#5F6368] leading-relaxed">
                Measures cosine distance between anchored human intent and proposed tool arguments (alignment{" "}
                <span className="font-mono text-[#111111]">
                  {(verdict.drift.cosine_similarity * 100).toFixed(1)}%
                </span>
                ).
              </p>
            </div>

            {/* OWASP Mapping */}
            <div className="space-y-2.5 pt-4 border-t border-[#E5E7EB]">
              <div className="text-xs font-semibold text-[#111111]">OWASP Agentic 2026 Standards</div>
              <div className="space-y-2">
                {verdict.policy.owasp_tags.map((tag) => (
                  <div
                    key={tag}
                    className={`border px-3.5 py-2.5 text-xs leading-relaxed rounded-none ${
                      tag === "SAFE"
                        ? "bg-emerald-50 border-emerald-300 text-emerald-950"
                        : "bg-red-50 border-red-300 text-red-950"
                    }`}
                  >
                    <span className="font-mono font-semibold mr-2">{tag}</span>
                    <span>{verdict.policy.owasp_explanations[tag] ?? ""}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* TreeSHAP Feature Driver Chart */}
          <div className="border border-[#D1D5DB] bg-white p-6 space-y-4 rounded-none">
            <div>
              <h3 className="text-sm font-semibold text-[#111111]">
                Explainable ML Drivers (TreeSHAP)
              </h3>
              <p className="text-xs text-[#5F6368] mt-0.5 leading-relaxed">
                Relative contribution of each telemetry signal toward this call&apos;s Blast-Radius Score.
              </p>
            </div>

            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={chartData}
                  layout="vertical"
                  margin={{ top: 8, right: 48, left: 4, bottom: 8 }}
                >
                  <XAxis type="number" domain={[0, 100]} hide />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={126}
                    tick={{ fill: "#111111", fontSize: 12, fontFamily: "Roboto Mono, monospace" }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    cursor={{ fill: "#F8F9FA" }}
                    contentStyle={{
                      backgroundColor: "#FFFFFF",
                      borderColor: "#D1D5DB",
                      borderRadius: "0px",
                      fontSize: "12px",
                      color: "#111111",
                    }}
                    formatter={(value: number) => [`${value}%`, "Contribution"]}
                  />
                  <Bar dataKey="pct" radius={[0, 0, 0, 0]} barSize={20}>
                    {chartData.map((entry, idx) => (
                      <Cell
                        key={idx}
                        fill={
                          entry.severity === "critical"
                            ? "#B91C1C"
                            : entry.severity === "high"
                            ? "#B45309"
                            : "#111111"
                        }
                      />
                    ))}
                    <LabelList
                      dataKey="pct"
                      position="right"
                      formatter={(v: number) => `${v}%`}
                      style={{ fill: "#111111", fontSize: 12, fontFamily: "Roboto Mono, monospace" }}
                    />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {verdict.policy.policy_violations.length > 0 && (
              <div className="pt-4 border-t border-[#E5E7EB] space-y-1.5">
                <div className="text-xs font-semibold text-[#111111]">Deterministic Policy Flags</div>
                <ul className="list-disc list-inside text-xs text-[#3C4043] space-y-1 leading-relaxed">
                  {verdict.policy.policy_violations.map((v, i) => (
                    <li key={i}>{v}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
