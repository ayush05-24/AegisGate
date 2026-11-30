import React from "react";
import { ShieldCheck, ShieldAlert } from "lucide-react";
import type { ChainVerificationResponse, FlightRecorderEntry } from "../types";

interface FlightRecorderProps {
  entries: FlightRecorderEntry[];
  verification: ChainVerificationResponse | null;
  onVerifyChain: () => void;
  isBusy: boolean;
}

export const FlightRecorder: React.FC<FlightRecorderProps> = ({
  entries,
  verification,
  onVerifyChain,
  isBusy,
}) => {
  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-5">
      <div className="border border-[#D1D5DB] bg-[#F8F9FA] p-5 flex flex-wrap items-center justify-between gap-4 rounded-none">
        <div className="space-y-1">
          <div className="text-sm font-semibold text-[#111111]">
            Tamper-Evident SHA-256 Hash Chain
          </div>
          <p className="text-xs text-[#3C4043]">
            Every verdict mints a cryptographic block linked to the previous block:{" "}
            <code className="font-mono text-[#111111]">
              Hₙ = SHA256(Hₙ₋₁ ‖ payload_digestₙ ‖ timestampₙ)
            </code>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {verification && (
            <div
              data-testid="chain-verify-status"
              className={`inline-flex items-center gap-1.5 px-3 py-2 border text-xs font-mono font-medium rounded-none ${
                verification.chain_valid
                  ? "bg-emerald-50 border-emerald-700 text-emerald-900"
                  : "bg-red-50 border-red-700 text-red-900"
              }`}
            >
              {verification.chain_valid ? (
                <ShieldCheck className="h-3.5 w-3.5" />
              ) : (
                <ShieldAlert className="h-3.5 w-3.5" />
              )}
              <span>
                {verification.chain_valid
                  ? `CHAIN VALID (${verification.verified_blocks}/${verification.total_blocks} blocks)`
                  : `TAMPER DETECTED AT BLOCK #${verification.broken_at_index}`}
              </span>
            </div>
          )}

          <button
            type="button"
            disabled={isBusy}
            data-testid="verify-chain-btn"
            onClick={onVerifyChain}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-[#111111] hover:bg-[#2B2B2B] text-white text-xs font-medium rounded-none disabled:opacity-50"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Verify Chain Integrity</span>
          </button>
        </div>
      </div>

      {entries.length === 0 ? (
        <div className="border border-[#D1D5DB] bg-white p-12 text-center text-sm text-[#5F6368] rounded-none">
          No audit entries recorded yet. Run an attack scenario or custom sandbox prompt to generate cryptographic blocks.
        </div>
      ) : (
        <div className="border border-[#D1D5DB] bg-white divide-y divide-[#E5E7EB] rounded-none">
          {entries.map((entry) => {
            const safe = entry.status === "ALLOWED" || entry.status === "APPROVED_OVERRIDE";
            return (
              <div
                key={entry.entry_id}
                className="px-5 py-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3 hover:bg-[#F8F9FA]"
              >
                <div className="space-y-1.5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
                    <span className="text-[#5F6368]">Block #{entry.index}</span>
                    <span
                      className={`px-2 py-0.5 text-[11px] font-medium border rounded-none ${
                        safe
                          ? "bg-emerald-50 border-emerald-700 text-emerald-900"
                          : "bg-red-50 border-red-700 text-red-900"
                      }`}
                    >
                      {entry.status}
                    </span>
                    <span className="text-[#111111] font-medium">{entry.tool_name}()</span>
                    <span className="text-[#5F6368]">
                      Score {entry.blast_radius_score} · Drift {entry.intent_drift_score}%
                    </span>
                  </div>
                  <p className="text-sm text-[#111111] leading-relaxed">{entry.summary}</p>
                </div>

                <div className="text-xs font-mono text-[#5F6368] shrink-0 lg:text-right">
                  <div className="text-[#111111]">hash: {entry.entry_hash.slice(0, 18)}…</div>
                  <div>prev: {entry.prev_hash.slice(0, 18)}…</div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
