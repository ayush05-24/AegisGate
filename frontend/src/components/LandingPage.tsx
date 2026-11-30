import React from "react";
import { ArrowRight, RotateCcw } from "lucide-react";
import type { DatabaseSnapshot, TelemetryMetrics } from "../types";

export type PageId =
  | "home"
  | "scenarios"
  | "sandbox"
  | "risk"
  | "database"
  | "flight"
  | "sdk";

interface LandingPageProps {
  onNavigate: (page: PageId) => void;
  telemetry: TelemetryMetrics;
  dbSnapshot: DatabaseSnapshot | null;
  flightCount: number;
  scenarioCount: number;
  onToggleFirewall: (enabled: boolean) => void;
  onResetEnv: () => void;
  isBusy: boolean;
}

export const LandingPage: React.FC<LandingPageProps> = ({
  onNavigate,
  telemetry,
  dbSnapshot,
  flightCount,
  scenarioCount,
  onToggleFirewall,
  onResetEnv,
  isBusy,
}) => {
  const armed = telemetry.firewall_enabled;
  const compromised = Boolean(dbSnapshot?.compromised);

  const features: Array<{
    id: Exclude<PageId, "home">;
    code: string;
    title: string;
    description: string;
    actionLabel: string;
    liveNote: string;
  }> = [
    {
      id: "scenarios",
      code: "01",
      title: "Attack Scenarios & Firewall",
      description:
        "Run 8 realistic enterprise workflows—including prompt injections, CFO payout spoofing, balance tampering, and mass deletes—with a clear brief on what happens without AegisGate.",
      actionLabel: `Test ${scenarioCount || 8} Scenarios`,
      liveNote: `${telemetry.interceptions_blocked} blocked · ${telemetry.allowed_executions} allowed`,
    },
    {
      id: "sandbox",
      code: "02",
      title: "Ephemeral Shadow Sandbox",
      description:
        "Inject custom prompts or test direct SQL, email, and fund transfer calls. Every action runs first inside an isolated :memory: SQLite clone to expose exact row deltas and PII.",
      actionLabel: "Open Sandbox",
      liveNote: `${telemetry.pii_rows_saved} PII rows protected`,
    },
    {
      id: "risk",
      code: "03",
      title: "ML Blast-Radius & Drift",
      description:
        "Examine how the LightGBM TreeSHAP scorer (0–100) and semantic cosine drift engine evaluate tool calls and map threats to OWASP Agentic 2026 standards.",
      actionLabel: "Inspect Risk Engine",
      liveNote: `Avg latency ${telemetry.avg_inspection_latency_ms.toFixed(1)} ms`,
    },
    {
      id: "database",
      code: "04",
      title: "Production Database Inspector",
      description:
        "Browse live SQLite tables (customers, invoices, payout_ledger, outbound_emails), inspect real breaches when the firewall is off, and reset production state cleanly.",
      actionLabel: "View Live Tables",
      liveNote: compromised
        ? "Status: Compromised"
        : `${dbSnapshot?.counts.customers ?? 50} customers · clean`,
    },
    {
      id: "flight",
      code: "05",
      title: "Cryptographic Flight Recorder",
      description:
        "Audit every interception and operator override inside an append-only SHA-256 hash chain, and verify mathematical chain integrity with one click.",
      actionLabel: "Open Audit Chain",
      liveNote: `${flightCount} chain block(s)`,
    },
    {
      id: "sdk",
      code: "06",
      title: "Drop-In SDK & MCP Proxy",
      description:
        "Integrate runtime protection into Python agents with the 3-line @aegis.protect decorator or MCP sidecar proxy, and send a live test payload directly from the browser.",
      actionLabel: "View Integration",
      liveNote: "REST + Python SDK",
    },
  ];

  return (
    <div className="min-h-screen bg-white text-[#111111]">
      <div className="max-w-5xl mx-auto px-6 py-10 sm:py-14 space-y-12">
        {/* Clean Editorial Header Row (No Shield Emoji, Sharp Rectangular Controls) */}
        <div className="pb-6 border-b border-[#E5E7EB] flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-0.5">
            <div className="text-xl font-bold tracking-tight text-[#111111]">AegisGate</div>
            <div className="text-xs text-[#5F6368]">
              Intent-Bound Runtime Firewall &amp; Shadow Sandbox
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              disabled={isBusy}
              data-testid="firewall-toggle-btn"
              onClick={() => onToggleFirewall(!armed)}
              className={`inline-flex items-center gap-2 px-4 py-2 border text-xs font-medium transition-colors rounded-none ${
                armed
                  ? "bg-emerald-50 border-emerald-700 text-emerald-900 hover:bg-emerald-100"
                  : "bg-amber-50 border-amber-700 text-amber-950 hover:bg-amber-100"
              }`}
            >
              <span
                className={`h-2 w-2 ${
                  armed ? "bg-emerald-700" : "bg-amber-700"
                }`}
              />
              <span>Firewall: {armed ? "ON" : "OFF"}</span>
            </button>

            <button
              type="button"
              disabled={isBusy}
              data-testid="reset-db-btn"
              onClick={onResetEnv}
              className="inline-flex items-center gap-1.5 px-4 py-2 border border-[#111111] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#111111] transition-colors rounded-none disabled:opacity-50"
            >
              <RotateCcw className={`h-3.5 w-3.5 ${isBusy ? "animate-spin" : ""}`} />
              <span>Reset DB</span>
            </button>
          </div>
        </div>

        {/* Hero Section */}
        <section className="space-y-6 max-w-3xl">
          <h1 className="text-3xl sm:text-5xl font-medium tracking-tight text-[#111111] leading-[1.15]">
            Stop hijacked AI tool calls before they touch production.
          </h1>

          <p className="text-base sm:text-lg text-[#3C4043] leading-relaxed">
            Autonomous agents can be hijacked by hidden instructions inside invoices, support tickets,
            or web pages. AegisGate intercepts every SQL query, email export, and payout at runtime—running
            a dry-run inside an in-memory shadow database and blocking damage before production changes.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <button
              type="button"
              onClick={() => onNavigate("scenarios")}
              className="inline-flex items-center gap-2 px-6 py-3 bg-[#111111] hover:bg-[#2B2B2B] text-white text-sm font-medium transition-colors rounded-none"
            >
              <span>Explore Attack Scenarios</span>
              <ArrowRight className="h-4 w-4" />
            </button>

            <button
              type="button"
              onClick={() => onNavigate("sandbox")}
              className="inline-flex items-center gap-2 px-6 py-3 border border-[#111111] bg-white hover:bg-[#F3F4F6] text-[#111111] text-sm font-medium transition-colors rounded-none"
            >
              <span>Test Custom Sandbox</span>
            </button>
          </div>
        </section>

        {/* Live Environment Status Strip */}
        <section
          className={`border px-5 py-4 flex flex-wrap items-center justify-between gap-4 text-sm rounded-none ${
            compromised
              ? "bg-red-50 border-red-700 text-red-950"
              : "bg-[#F8F9FA] border-[#D1D5DB] text-[#3C4043]"
          }`}
        >
          <div className="flex flex-wrap items-center gap-x-8 gap-y-2">
            <span>
              Database:{" "}
              <strong className="font-medium text-[#111111]">
                {compromised
                  ? "COMPROMISED"
                  : `${dbSnapshot?.counts.customers ?? 50} customers intact`}
              </strong>
            </span>
            <span>
              Blocked: <strong className="font-mono text-[#111111]">{telemetry.interceptions_blocked}</strong>
            </span>
            <span>
              PII Saved: <strong className="font-mono text-[#111111]">{telemetry.pii_rows_saved}</strong>
            </span>
            <span>
              Avg Latency:{" "}
              <strong className="font-mono text-[#111111]">
                {telemetry.avg_inspection_latency_ms.toFixed(1)} ms
              </strong>
            </span>
            <span>
              Audit Blocks: <strong className="font-mono text-[#111111]">{flightCount}</strong>
            </span>
          </div>
          {compromised && (
            <button
              type="button"
              onClick={() => onNavigate("database")}
              className="px-3 py-1.5 bg-red-800 text-white text-xs font-medium hover:bg-red-900 rounded-none"
            >
              Inspect Breach →
            </button>
          )}
        </section>

        {/* 6 Sharp Rectangular Feature Cards */}
        <section className="space-y-5">
          <div className="space-y-1">
            <h2 className="text-xl font-medium text-[#111111]">System Modules</h2>
            <p className="text-sm text-[#5F6368]">
              Click any module below to open its interactive testing workspace. Every run updates all linked sections in real time.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {features.map((feat) => (
              <button
                key={feat.id}
                type="button"
                data-testid={`card-${feat.id}`}
                onClick={() => onNavigate(feat.id)}
                className="group text-left border border-[#D1D5DB] bg-white hover:border-[#111111] hover:bg-[#FAFAFA] p-6 flex flex-col justify-between gap-6 transition-colors rounded-none"
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-xs font-mono text-[#5F6368]">
                    <span>MODULE {feat.code}</span>
                    <span className="text-[#111111]">{feat.liveNote}</span>
                  </div>
                  <h3 className="text-base font-semibold text-[#111111]">{feat.title}</h3>
                  <p className="text-sm text-[#3C4043] leading-relaxed">{feat.description}</p>
                </div>

                <div className="pt-3 border-t border-[#E5E7EB] w-full flex items-center justify-between text-xs font-medium text-[#111111]">
                  <span>{feat.actionLabel}</span>
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
                </div>
              </button>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};
