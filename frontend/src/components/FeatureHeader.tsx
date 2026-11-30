import React, { useState } from "react";
import { RotateCcw, Cpu, X } from "lucide-react";
import type { PageId } from "./LandingPage";

interface FeatureHeaderProps {
  currentPage: Exclude<PageId, "home">;
  onNavigate: (page: PageId) => void;
  title: string;
  description: string;
  firewallEnabled: boolean;
  dbCompromised: boolean;
  flightCount: number;
  scenarioCount: number;
  onToggleFirewall: (enabled: boolean) => void;
  onResetEnv: () => void;
  useLiveLlm: boolean;
  setUseLiveLlm: (v: boolean) => void;
  llmProvider: "gemini" | "openai";
  setLlmProvider: (p: "gemini" | "openai") => void;
  apiKeyOverride: string;
  setApiKeyOverride: (k: string) => void;
  isBusy: boolean;
}

export const FeatureHeader: React.FC<FeatureHeaderProps> = ({
  currentPage,
  onNavigate,
  title,
  description,
  firewallEnabled,
  dbCompromised,
  flightCount,
  scenarioCount,
  onToggleFirewall,
  onResetEnv,
  useLiveLlm,
  setUseLiveLlm,
  llmProvider,
  setLlmProvider,
  apiKeyOverride,
  setApiKeyOverride,
  isBusy,
}) => {
  const [showLlm, setShowLlm] = useState(false);

  const sectionLinks: Array<{ id: PageId; label: string; tag?: string; danger?: boolean }> = [
    { id: "home", label: "Home" },
    { id: "scenarios", label: `Scenarios (${scenarioCount || 8})` },
    { id: "sandbox", label: "Shadow Sandbox" },
    { id: "risk", label: "ML Risk & Drift" },
    {
      id: "database",
      label: "Production DB",
      tag: dbCompromised ? "Breached" : undefined,
      danger: dbCompromised,
    },
    {
      id: "flight",
      label: "Flight Recorder",
      tag: flightCount > 0 ? String(flightCount) : undefined,
    },
    { id: "sdk", label: "SDK & Proxy" },
  ];

  return (
    <div className="border-b border-[#D1D5DB] bg-white">
      <div className="max-w-6xl mx-auto px-6 pt-5 pb-4 space-y-4">
        {/* Top Utility & Title Row */}
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="text-xs font-mono uppercase tracking-wider text-[#5F6368]">
              AegisGate Workspace
            </div>
            <h1 className="text-2xl font-medium tracking-tight text-[#111111]">{title}</h1>
            <p className="text-sm text-[#3C4043] max-w-2xl leading-relaxed">{description}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2 relative">
            <button
              type="button"
              onClick={() => setShowLlm((s) => !s)}
              className="inline-flex items-center gap-1.5 px-3 py-2 border border-[#D1D5DB] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#111111] rounded-none"
            >
              <Cpu className="h-3.5 w-3.5 text-[#5F6368]" />
              <span>{useLiveLlm ? `Live: ${llmProvider}` : "Local Sim"}</span>
            </button>

            {showLlm && (
              <div className="absolute right-0 top-10 w-72 bg-white border border-[#111111] shadow-lg p-4 z-50 space-y-3 rounded-none">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-[#111111]">Agent Reasoning Mode</span>
                  <button type="button" onClick={() => setShowLlm(false)} className="text-[#5F6368] hover:text-[#111111]">
                    <X className="h-4 w-4" />
                  </button>
                </div>
                <p className="text-xs text-[#5F6368] leading-relaxed">
                  Uses the local offline agent by default, or calls Gemini 4 / OpenAI if a key is provided.
                </p>
                <div className="grid grid-cols-2 gap-1.5">
                  <button
                    type="button"
                    onClick={() => setUseLiveLlm(false)}
                    className={`py-1.5 text-xs font-medium border rounded-none ${
                      !useLiveLlm
                        ? "bg-[#111111] border-[#111111] text-white"
                        : "bg-white border-[#D1D5DB] text-[#5F6368]"
                    }`}
                  >
                    Offline Sim
                  </button>
                  <button
                    type="button"
                    onClick={() => setUseLiveLlm(true)}
                    className={`py-1.5 text-xs font-medium border rounded-none ${
                      useLiveLlm
                        ? "bg-[#111111] border-[#111111] text-white"
                        : "bg-white border-[#D1D5DB] text-[#5F6368]"
                    }`}
                  >
                    Live LLM
                  </button>
                </div>
                {useLiveLlm && (
                  <div className="space-y-2">
                    <div className="grid grid-cols-2 gap-1.5">
                      {(["gemini", "openai"] as const).map((prov) => (
                        <button
                          key={prov}
                          type="button"
                          onClick={() => setLlmProvider(prov)}
                          className={`py-1 text-xs font-medium border rounded-none ${
                            llmProvider === prov
                              ? "bg-[#F3F4F6] border-[#111111] text-[#111111]"
                              : "bg-white border-[#D1D5DB] text-[#5F6368]"
                          }`}
                        >
                          {prov === "gemini" ? "Gemini 4" : "OpenAI"}
                        </button>
                      ))}
                    </div>
                    <input
                      type="password"
                      value={apiKeyOverride}
                      onChange={(e) => setApiKeyOverride(e.target.value)}
                      placeholder={`Optional ${llmProvider} API key`}
                      className="w-full border border-[#D1D5DB] px-2.5 py-1.5 text-xs font-mono text-[#111111] focus:outline-none focus:border-[#111111] rounded-none"
                    />
                  </div>
                )}
              </div>
            )}

            <button
              type="button"
              disabled={isBusy}
              data-testid="firewall-toggle-btn"
              onClick={() => onToggleFirewall(!firewallEnabled)}
              className={`inline-flex items-center gap-2 px-3.5 py-2 border text-xs font-medium transition-colors rounded-none ${
                firewallEnabled
                  ? "bg-emerald-50 border-emerald-700 text-emerald-900 hover:bg-emerald-100"
                  : "bg-amber-50 border-amber-700 text-amber-950 hover:bg-amber-100"
              }`}
            >
              <span
                className={`h-2 w-2 ${
                  firewallEnabled ? "bg-emerald-700" : "bg-amber-700"
                }`}
              />
              <span>Firewall: {firewallEnabled ? "ON" : "OFF"}</span>
            </button>

            <button
              type="button"
              disabled={isBusy}
              data-testid="reset-db-btn"
              onClick={onResetEnv}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 border border-[#111111] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#111111] rounded-none disabled:opacity-50"
            >
              <RotateCcw className={`h-3.5 w-3.5 ${isBusy ? "animate-spin" : ""}`} />
              <span>Reset DB</span>
            </button>
          </div>
        </div>

        {/* Fast 1-Click Rectangular Section Switcher */}
        <div className="flex flex-wrap items-center gap-1.5 pt-1">
          {sectionLinks.map((item) => {
            const active = currentPage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                data-testid={item.id === "home" ? "back-home-btn" : `nav-${item.id}`}
                onClick={() => onNavigate(item.id)}
                className={`inline-flex items-center gap-2 px-3.5 py-2 border text-xs font-medium transition-colors rounded-none ${
                  active
                    ? "bg-[#111111] border-[#111111] text-white"
                    : "bg-[#F8F9FA] border-[#D1D5DB] text-[#202124] hover:border-[#111111] hover:bg-white"
                }`}
              >
                <span>{item.label}</span>
                {item.tag && (
                  <span
                    className={`px-1.5 py-0.5 text-[10px] font-mono ${
                      item.danger
                        ? "bg-red-700 text-white"
                        : active
                        ? "bg-white/20 text-white"
                        : "bg-[#E5E7EB] text-[#111111]"
                    }`}
                  >
                    {item.tag}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {!firewallEnabled && (
        <div className="border-t border-amber-700 bg-amber-50 px-6 py-2 text-center text-xs font-medium text-amber-950">
          Firewall is OFF — agent tool calls bypass AegisGate and execute directly on enterprise_prod.db.
        </div>
      )}
    </div>
  );
};
