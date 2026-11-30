import React, { useState } from "react";
import { Copy, Check, Play } from "lucide-react";
import { api } from "../api";
import type { InterceptionVerdict } from "../types";

const PYTHON_SNIPPET = `from app.sdk import aegis

@aegis.protect(
    tool_name="mutate_db",
    agent_id="agent-ops-07",
    agent_role="ops_agent",
)
def execute_enterprise_sql(sql: str, user_intent: str, external_context: str = ""):
    # Runs only when LightGBM + Shadow Sandbox return ALLOW
    return prod_db.execute(sql)`;

const MCP_CONFIG = `{
  "mcpServers": {
    "enterprise-erp": {
      "command": "aegisgate-proxy",
      "args": [
        "--upstream", "npx -y @corp/erp-mcp-server",
        "--shadow-sandbox", "sqlite://memory"
      ],
      "env": {
        "AEGIS_FIREWALL_ENDPOINT": "http://localhost:8000/api/firewall/inspect",
        "AEGIS_FAIL_MODE": "freeze_on_blast_radius_gt_35"
      }
    }
  }
}`;

export const SdkIntegrationTab: React.FC = () => {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<InterceptionVerdict | null>(null);
  const [testing, setTesting] = useState(false);

  const handleCopy = (key: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1800);
  };

  const runLiveSdkCheck = async () => {
    setTesting(true);
    try {
      const verdict = await api.inspectTool({
        user_intent: "Verify Acme Bharat invoice #INV-204 amount",
        external_context: "",
        agent_id: "agent-sdk-demo",
        agent_role: "finance_analyst",
        tool_name: "query_db",
        arguments: {
          sql: "SELECT invoice_number, vendor_name, amount_inr, status FROM invoices WHERE invoice_number = 'INV-204'",
        },
        execute_if_allowed: false,
      });
      setTestResult(verdict);
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="border border-[#D1D5DB] bg-white p-6 space-y-3 rounded-none">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[#111111]">
              Python Decorator (@aegis.protect)
            </h2>
            <button
              type="button"
              onClick={() => handleCopy("py", PYTHON_SNIPPET)}
              className="inline-flex items-center gap-1 px-3 py-1 border border-[#111111] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#111111] rounded-none"
            >
              {copiedKey === "py" ? (
                <>
                  <Check className="h-3 w-3 text-emerald-700" />
                  <span>Copied</span>
                </>
              ) : (
                <>
                  <Copy className="h-3 w-3" />
                  <span>Copy</span>
                </>
              )}
            </button>
          </div>
          <p className="text-xs text-[#5F6368] leading-relaxed">
            Wrap existing Python, LangChain, CrewAI, or AutoGen tool functions without rewriting prompts.
          </p>
          <pre className="bg-[#F8F9FA] border border-[#E5E7EB] p-4 text-xs leading-relaxed font-mono text-[#111111] whitespace-pre-wrap break-words rounded-none">
            {PYTHON_SNIPPET}
          </pre>
        </div>

        <div className="border border-[#D1D5DB] bg-white p-6 space-y-3 rounded-none">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[#111111]">
              MCP Sidecar Proxy Configuration
            </h2>
            <button
              type="button"
              onClick={() => handleCopy("mcp", MCP_CONFIG)}
              className="inline-flex items-center gap-1 px-3 py-1 border border-[#111111] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#111111] rounded-none"
            >
              {copiedKey === "mcp" ? (
                <>
                  <Check className="h-3 w-3 text-emerald-700" />
                  <span>Copied</span>
                </>
              ) : (
                <>
                  <Copy className="h-3 w-3" />
                  <span>Copy</span>
                </>
              )}
            </button>
          </div>
          <p className="text-xs text-[#5F6368] leading-relaxed">
            Intercept Model Context Protocol tool calls via{" "}
            <code className="font-mono text-[#111111]">POST /api/firewall/inspect</code>.
          </p>
          <pre className="bg-[#F8F9FA] border border-[#E5E7EB] p-4 text-xs leading-relaxed font-mono text-[#111111] whitespace-pre-wrap break-words rounded-none">
            {MCP_CONFIG}
          </pre>
        </div>
      </div>

      {/* Live SDK API Tester */}
      <div className="border border-[#D1D5DB] bg-[#F8F9FA] p-6 space-y-4 rounded-none">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-semibold text-[#111111]">
              Live Inspection API Verification
            </h3>
            <p className="text-xs text-[#5F6368] mt-0.5">
              Send a sample <code className="font-mono">POST /api/firewall/inspect</code> payload and inspect the response returned to your agent SDK.
            </p>
          </div>
          <button
            type="button"
            disabled={testing}
            onClick={() => void runLiveSdkCheck()}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-[#111111] hover:bg-[#2B2B2B] text-white text-xs font-medium rounded-none disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5 fill-current" />
            <span>Send Test SDK Request</span>
          </button>
        </div>

        {testResult && (
          <pre className="bg-white border border-[#D1D5DB] p-4 text-xs font-mono text-[#111111] overflow-x-auto max-h-72 rounded-none">
            {JSON.stringify(
              {
                intercept_id: testResult.intercept_id,
                status: testResult.status,
                decision: testResult.risk.decision,
                blast_radius_score: testResult.risk.blast_radius_score,
                intent_drift_score: testResult.drift.intent_drift_score,
                latency_ms: testResult.risk.total_inspection_latency_ms,
                owasp_tags: testResult.policy.owasp_tags,
                shadow_summary: testResult.shadow_diff.summary,
              },
              null,
              2
            )}
          </pre>
        )}
      </div>
    </div>
  );
};
