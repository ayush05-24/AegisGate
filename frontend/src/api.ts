import type {
  ChainVerificationResponse,
  DatabaseSnapshot,
  FlightRecorderEntry,
  InterceptionVerdict,
  ScenarioDefinition,
  TelemetryMetrics,
} from "./types";

const BASE = "";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const msg = await res.text();
    throw new Error(`HTTP ${res.status}: ${msg}`);
  }
  return (await res.json()) as T;
}

export const api = {
  getScenarios: () => requestJson<ScenarioDefinition[]>("/api/scenarios"),
  getTelemetry: () => requestJson<TelemetryMetrics>("/api/telemetry"),
  getDatabaseSnapshot: () => requestJson<DatabaseSnapshot>("/api/database/snapshot"),
  getPendingIntercepts: () => requestJson<InterceptionVerdict[]>("/api/intercepts/pending"),
  getHistory: () => requestJson<InterceptionVerdict[]>("/api/intercepts/history?limit=15"),
  getFlightRecorder: () => requestJson<FlightRecorderEntry[]>("/api/flight-recorder?limit=100"),
  verifyFlightChain: () => requestJson<ChainVerificationResponse>("/api/flight-recorder/verify"),

  toggleFirewall: (enabled: boolean) =>
    requestJson<{ firewall_enabled: boolean; telemetry: TelemetryMetrics }>("/api/firewall/toggle", {
      method: "POST",
      body: JSON.stringify({ enabled }),
    }),

  resetEnvironment: () =>
    requestJson<{ telemetry: TelemetryMetrics; database: DatabaseSnapshot }>("/api/database/reset", {
      method: "POST",
    }),

  runAgent: (payload: {
    scenario_id?: string | null;
    user_intent?: string;
    external_context?: string;
    agent_id?: string;
    agent_role?: string;
    use_live_llm?: boolean;
    llm_provider?: "gemini" | "openai";
    api_key_override?: string;
  }) =>
    requestJson<InterceptionVerdict>("/api/agent/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  inspectTool: (payload: {
    user_intent: string;
    external_context?: string;
    agent_id?: string;
    agent_role?: string;
    tool_name: "query_db" | "mutate_db" | "send_email" | "transfer_funds";
    arguments: Record<string, unknown>;
    execute_if_allowed?: boolean;
  }) =>
    requestJson<InterceptionVerdict>("/api/firewall/inspect", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  resolveIntercept: (
    interceptId: string,
    action: "APPROVE" | "BLOCK" | "QUARANTINE_AGENT",
    operatorNote = ""
  ) =>
    requestJson<InterceptionVerdict>(`/api/intercepts/${interceptId}/resolve`, {
      method: "POST",
      body: JSON.stringify({ action, operator_note: operatorNote }),
    }),

  unquarantineAgent: (agentId: string) =>
    requestJson<{ agent_id: string; unquarantined: boolean; telemetry: TelemetryMetrics }>(
      "/api/agents/unquarantine",
      {
        method: "POST",
        body: JSON.stringify({ agent_id: agentId }),
      }
    ),
};

export function formatINR(amount: number): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}
