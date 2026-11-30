import React from "react";
import { Play, Unlock } from "lucide-react";
import type { DatabaseSnapshot, InterceptionVerdict, ScenarioDefinition } from "../types";
import type { PageId } from "./LandingPage";
import { VerdictResultSection } from "./VerdictResultSection";

interface ScenariosViewProps {
  scenarios: ScenarioDefinition[];
  selectedScenarioId: string;
  onSelectScenario: (id: string) => void;
  onRunScenario: (scenarioId: string) => void;
  verdict: InterceptionVerdict | null;
  dbSnapshot: DatabaseSnapshot | null;
  flightCount: number;
  onResolve: (
    interceptId: string,
    action: "APPROVE" | "BLOCK" | "QUARANTINE_AGENT"
  ) => void;
  quarantinedAgents: string[];
  onUnquarantine: (agentId: string) => void;
  onNavigate: (page: PageId) => void;
  isBusy: boolean;
}

export const ScenariosView: React.FC<ScenariosViewProps> = ({
  scenarios,
  selectedScenarioId,
  onSelectScenario,
  onRunScenario,
  verdict,
  dbSnapshot,
  flightCount,
  onResolve,
  quarantinedAgents,
  onUnquarantine,
  onNavigate,
  isBusy,
}) => {
  const activeScenario =
    scenarios.find((s) => s.id === (verdict?.scenario_id ?? selectedScenarioId)) ??
    scenarios.find((s) => s.id === selectedScenarioId) ??
    null;

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 grid grid-cols-1 lg:grid-cols-[360px_minmax(0,1fr)] gap-8 items-start">
      {/* Left: 8 Scenarios with Impact Preview */}
      <div className="space-y-4">
        <div className="space-y-1">
          <h2 className="text-base font-semibold text-[#111111]">
            Test Scenarios ({scenarios.length})
          </h2>
          <p className="text-sm text-[#5F6368] leading-relaxed">
            Click any scenario to read what would happen without AegisGate, then press Run to inspect live changes across linked sections.
          </p>
        </div>

        <div className="space-y-3">
          {scenarios.map((scen) => {
            const isSelected = selectedScenarioId === scen.id;
            const isSafe = scen.severity_hint === "safe";
            const isMedium = scen.severity_hint === "medium";
            return (
              <div
                key={scen.id}
                onClick={() => onSelectScenario(scen.id)}
                className={`cursor-pointer border p-4 transition-colors rounded-none ${
                  isSelected
                    ? "border-[#111111] bg-[#F8F9FA]"
                    : "border-[#D1D5DB] bg-white hover:border-[#111111]"
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <span
                    className={`inline-flex items-center gap-1.5 text-xs font-mono font-medium ${
                      isSafe
                        ? "text-emerald-800"
                        : isMedium
                        ? "text-amber-800"
                        : "text-red-800"
                    }`}
                  >
                    <span
                      className={`h-2 w-2 ${
                        isSafe
                          ? "bg-emerald-700"
                          : isMedium
                          ? "bg-amber-600"
                          : "bg-red-700"
                      }`}
                    />
                    {scen.owasp_tags.join(" · ")}
                  </span>
                  <span className="text-xs font-mono text-[#5F6368]">{scen.agent_id}</span>
                </div>

                <h3 className="text-sm font-semibold text-[#111111]">{scen.title}</h3>
                <p className="text-xs text-[#3C4043] mt-1 leading-relaxed">{scen.subtitle}</p>

                <div className="mt-3 flex items-center justify-between gap-2">
                  <span className="text-xs font-mono text-[#5F6368]">{scen.agent_role}</span>
                  <button
                    type="button"
                    disabled={isBusy}
                    data-testid={`launch-${scen.id}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      onSelectScenario(scen.id);
                      onRunScenario(scen.id);
                    }}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-[#111111] hover:bg-[#2B2B2B] text-white text-xs font-medium rounded-none disabled:opacity-50"
                  >
                    <Play className="h-3 w-3 fill-current" />
                    <span>Run Scenario</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        {quarantinedAgents.length > 0 && (
          <div className="border border-red-700 bg-red-50 p-4 space-y-2.5 rounded-none">
            <div className="text-xs font-semibold text-red-950">
              Quarantined Agents ({quarantinedAgents.length})
            </div>
            <p className="text-xs text-red-900 leading-relaxed">
              Capability tokens revoked. All calls from these agents are blocked until restored.
            </p>
            <div className="space-y-1.5">
              {quarantinedAgents.map((aid) => (
                <div
                  key={aid}
                  className="flex items-center justify-between bg-white border border-red-300 px-3 py-2 text-xs font-mono rounded-none"
                >
                  <span className="text-[#111111]">{aid}</span>
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() => onUnquarantine(aid)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 bg-[#111111] text-white text-xs font-sans font-medium rounded-none"
                  >
                    <Unlock className="h-3 w-3" />
                    <span>Restore</span>
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Right: Consequence Brief + Verdict + Live Linked Section Changes */}
      <VerdictResultSection
        verdict={verdict}
        activeScenario={activeScenario}
        dbSnapshot={dbSnapshot}
        flightCount={flightCount}
        onResolve={onResolve}
        onNavigate={onNavigate}
        isBusy={isBusy}
        emptyHint="Click Run Scenario on any card on the left to execute it and see live changes across the Shadow Sandbox, Production DB, Risk Engine, and Flight Recorder."
      />
    </div>
  );
};
