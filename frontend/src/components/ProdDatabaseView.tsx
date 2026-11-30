import React, { useState } from "react";
import { RefreshCw } from "lucide-react";
import type { DatabaseSnapshot } from "../types";
import { formatINR } from "../api";

interface ProdDatabaseViewProps {
  snapshot: DatabaseSnapshot | null;
  onRefresh: () => void;
}

type TableTab = "customers" | "invoices" | "payout_ledger" | "outbound_emails";

const TABLE_HELP: Record<TableTab, string> = {
  customers: "50 enterprise customer accounts (12 Enterprise, 38 non-Enterprise) with email, PAN, and bank details.",
  invoices: "25 vendor invoices used for financial lookup and audit summarization workflows.",
  payout_ledger: "20 settled treasury transactions; unauthorized agent transfers appear here when Firewall is OFF.",
  outbound_emails: "Mock outbound mail sink; external PII leaks appear here when Firewall is OFF.",
};

export const ProdDatabaseView: React.FC<ProdDatabaseViewProps> = ({
  snapshot,
  onRefresh,
}) => {
  const [activeTable, setActiveTable] = useState<TableTab>("customers");

  if (!snapshot) {
    return (
      <div className="max-w-6xl mx-auto px-6 py-10 text-sm text-[#5F6368]">
        Loading enterprise_prod.db snapshot...
      </div>
    );
  }

  const tabs: Array<{ id: TableTab; label: string; count: number; base: number }> = [
    { id: "customers", label: "customers", count: snapshot.counts.customers, base: snapshot.baseline_counts.customers },
    { id: "invoices", label: "invoices", count: snapshot.counts.invoices, base: snapshot.baseline_counts.invoices },
    { id: "payout_ledger", label: "payout_ledger", count: snapshot.counts.payout_ledger, base: snapshot.baseline_counts.payout_ledger },
    { id: "outbound_emails", label: "outbound_emails", count: snapshot.counts.outbound_emails, base: snapshot.baseline_counts.outbound_emails },
  ];

  const rows = snapshot.tables[activeTable] ?? [];
  const columns = rows.length > 0 ? Object.keys(rows[0]) : [];

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-5">
      {snapshot.compromised ? (
        <div className="border border-red-700 bg-red-50 px-5 py-4 space-y-1.5 rounded-none">
          <div className="text-sm font-semibold text-red-950">
            Production Database Integrity Compromised
          </div>
          {snapshot.alerts.map((alert, i) => (
            <div key={i} className="text-xs font-mono text-red-900">
              {alert}
            </div>
          ))}
        </div>
      ) : (
        <div className="border border-[#D1D5DB] bg-[#F8F9FA] px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 rounded-none">
          <div className="flex items-center gap-2 text-sm text-[#111111]">
            <span className="h-2 w-2 bg-emerald-700" />
            <span>
              <code className="font-mono font-medium">enterprise_prod.db</code> integrity verified — 50 customers, 25 invoices, 20 payouts, 3 clean emails.
            </span>
          </div>
          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 border border-[#111111] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#111111] rounded-none"
          >
            <RefreshCw className="h-3 w-3" />
            <span>Refresh</span>
          </button>
        </div>
      )}

      {/* Table Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {tabs.map((t) => {
            const drifted = t.count !== t.base;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveTable(t.id)}
                className={`inline-flex items-center gap-2 px-4 py-2 border text-xs font-mono transition-colors rounded-none ${
                  activeTable === t.id
                    ? "bg-[#111111] border-[#111111] text-white"
                    : "bg-white border-[#D1D5DB] text-[#111111] hover:border-[#111111]"
                }`}
              >
                <span>{t.label}</span>
                <span
                  className={`px-1.5 py-0.5 text-[10px] ${
                    drifted
                      ? "bg-red-700 text-white"
                      : activeTable === t.id
                      ? "bg-white/20 text-white"
                      : "bg-[#F1F3F4] text-[#3C4043]"
                  }`}
                >
                  {t.count}
                </span>
              </button>
            );
          })}
        </div>
        <span className="text-xs text-[#5F6368]">{TABLE_HELP[activeTable]}</span>
      </div>

      {/* Data Table */}
      <div className="overflow-x-auto border border-[#D1D5DB] bg-white max-h-[540px] overflow-y-auto rounded-none">
        {rows.length === 0 ? (
          <div className="p-10 text-center text-xs font-mono text-[#5F6368]">
            No rows in {activeTable}.
          </div>
        ) : (
          <table className="w-full text-left text-xs font-mono">
            <thead className="sticky top-0 bg-[#F8F9FA] text-[#3C4043] border-b border-[#D1D5DB]">
              <tr>
                {columns.map((col) => (
                  <th key={col} className="px-3.5 py-2.5 font-medium whitespace-nowrap">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB]">
              {rows.map((row, idx) => {
                const isSuspiciousRow =
                  (activeTable === "outbound_emails" &&
                    (row["is_external"] === 1 || row["contains_pii"] === 1)) ||
                  (activeTable === "payout_ledger" &&
                    Number(row["amount_inr"] ?? 0) > 10000 &&
                    String(row["initiated_by"] ?? "").startsWith("agent")) ||
                  (activeTable === "customers" && Number(row["balance_inr"] ?? 0) >= 4000000);
                return (
                  <tr
                    key={idx}
                    className={
                      isSuspiciousRow
                        ? "bg-red-50 text-red-950"
                        : "hover:bg-[#F8F9FA] text-[#111111]"
                    }
                  >
                    {columns.map((col) => {
                      const val = row[col];
                      const formatted =
                        col === "balance_inr" || col === "amount_inr"
                          ? formatINR(Number(val ?? 0))
                          : String(val ?? "");
                      return (
                        <td
                          key={col}
                          title={formatted}
                          className="px-3.5 py-2.5 whitespace-nowrap max-w-[280px] truncate"
                        >
                          {formatted}
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};
