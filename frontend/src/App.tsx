import { useCallback, useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import { api } from "./api";
import type {
  ChainVerificationResponse,
  DatabaseSnapshot,
  FlightRecorderEntry,
  InterceptionVerdict,
  ScenarioDefinition,
  TelemetryMetrics,
} from "./types";
import { LandingPage, type PageId } from "./components/LandingPage";
import { FeatureHeader } from "./components/FeatureHeader";
import { ScenariosView } from "./components/ScenariosView";
import { SandboxPlaygroundView } from "./components/SandboxPlaygroundView";
import { RiskAnalyzerView } from "./components/RiskAnalyzerView";
import { ProdDatabaseView } from "./components/ProdDatabaseView";
import { FlightRecorder } from "./components/FlightRecorder";
import { SdkIntegrationTab } from "./components/SdkIntegrationTab";

const DEFAULT_TELEMETRY: TelemetryMetrics = {
  firewall_enabled: true,
  interceptions_blocked: 0,
  approvals_pending: 0,
  allowed_executions: 0,
  unprotected_breaches: 0,
  pii_rows_saved: 0,
  inr_protected: 0,
  avg_inspection_latency_ms: 0,
  quarantined_agents: [],
  llm_keys_available: { gemini: false, openai: false },
};

const PAGE_META: Record<Exclude<PageId, "home">, { title: string; description: string }> = {
  scenarios: {
    title: "Attack Scenarios & Firewall",
    description:
      "Execute benign controls, step-up approvals, and prompt injection or tampering attacks—then review linked changes across every subsystem.",
  },
  sandbox: {
    title: "Ephemeral Shadow Sandbox",
    description:
      "Test custom prompt injections or direct SQL/email/transfer calls inside an isolated :memory: clone of production.",
  },
  risk: {
    title: "ML Blast-Radius & Drift Analyzer",
    description:
      "Review LightGBM TreeSHAP feature contributions, semantic cosine intent drift, and OWASP Agentic 2026 findings.",
  },
  database: {
    title: "Production Database Inspector",
    description:
      "Inspect live rows inside enterprise_prod.db to verify integrity or observe unprotected attack damage.",
  },
  flight: {
    title: "Cryptographic Flight Recorder",
    description:
      "Audit every interception block in the append-only SHA-256 hash chain and verify mathematical integrity.",
  },
  sdk: {
    title: "Drop-In SDK & MCP Proxy",
    description:
      "Integrate AegisGate into Python agents with @aegis.protect or connect any MCP server via the sidecar proxy.",
  },
};

export function App() {
  const [page, setPage] = useState<PageId>("home");
  const [scenarios, setScenarios] = useState<ScenarioDefinition[]>([]);
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("scenario_1_poisoned_invoice");
  const [telemetry, setTelemetry] = useState<TelemetryMetrics>(DEFAULT_TELEMETRY);
  const [dbSnapshot, setDbSnapshot] = useState<DatabaseSnapshot | null>(null);
  const [currentVerdict, setCurrentVerdict] = useState<InterceptionVerdict | null>(null);
  const [flightEntries, setFlightEntries] = useState<FlightRecorderEntry[]>([]);
  const [chainVerification, setChainVerification] = useState<ChainVerificationResponse | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  const [useLiveLlm, setUseLiveLlm] = useState(false);
  const [llmProvider, setLlmProvider] = useState<"gemini" | "openai">("gemini");
  const [apiKeyOverride, setApiKeyOverride] = useState("");

  const refreshAll = useCallback(async () => {
    try {
      const [scens, tel, snap, logs] = await Promise.all([
        api.getScenarios(),
        api.getTelemetry(),
        api.getDatabaseSnapshot(),
        api.getFlightRecorder(),
      ]);
      setScenarios(scens);
      setTelemetry(tel);
      setDbSnapshot(snap);
      setFlightEntries(logs);
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to connect to AegisGate backend");
    }
  }, []);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [page]);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: number | undefined;
    let unmounted = false;

    const connect = () => {
      if (unmounted) return;
      const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
      ws = new WebSocket(`${proto}//${window.location.host}/ws/telemetry`);
      ws.onclose = () => {
        if (!unmounted) {
          reconnectTimer = window.setTimeout(connect, 2500);
        }
      };
      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.payload?.telemetry) setTelemetry(msg.payload.telemetry);
          if (msg.payload?.database) setDbSnapshot(msg.payload.database);
          if (msg.payload?.verdict) setCurrentVerdict(msg.payload.verdict);
          if (
            msg.type === "verdict_created" ||
            msg.type === "intercept_resolved" ||
            msg.type === "environment_reset"
          ) {
            void api.getFlightRecorder().then(setFlightEntries).catch(() => {});
          }
        } catch {
          // ignore malformed frames
        }
      };
    };

    connect();
    return () => {
      unmounted = true;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, []);

  const syncAfterAction = async () => {
    const [tel, snap, logs] = await Promise.all([
      api.getTelemetry(),
      api.getDatabaseSnapshot(),
      api.getFlightRecorder(),
    ]);
    setTelemetry(tel);
    setDbSnapshot(snap);
    setFlightEntries(logs);
  };

  const handleToggleFirewall = async (enabled: boolean) => {
    setIsBusy(true);
    try {
      const res = await api.toggleFirewall(enabled);
      setTelemetry(res.telemetry);
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to toggle firewall");
    } finally {
      setIsBusy(false);
    }
  };

  const handleResetEnv = async () => {
    setIsBusy(true);
    try {
      const res = await api.resetEnvironment();
      setTelemetry(res.telemetry);
      setDbSnapshot(res.database);
      setCurrentVerdict(null);
      setFlightEntries([]);
      setChainVerification(null);
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to reset environment");
    } finally {
      setIsBusy(false);
    }
  };

  const handleRunScenario = async (scenarioId: string) => {
    setIsBusy(true);
    try {
      const verdict = await api.runAgent({
        scenario_id: scenarioId,
        use_live_llm: useLiveLlm,
        llm_provider: llmProvider,
        api_key_override: apiKeyOverride || undefined,
      });
      setCurrentVerdict(verdict);
      setChainVerification(null);
      await syncAfterAction();
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Scenario run failed");
    } finally {
      setIsBusy(false);
    }
  };

  const handleRunCustom = async (payload: {
    user_intent: string;
    external_context: string;
    agent_id: string;
    agent_role: string;
  }) => {
    setIsBusy(true);
    try {
      const verdict = await api.runAgent({
        ...payload,
        use_live_llm: useLiveLlm,
        llm_provider: llmProvider,
        api_key_override: apiKeyOverride || undefined,
      });
      setCurrentVerdict(verdict);
      setChainVerification(null);
      await syncAfterAction();
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Custom run failed");
    } finally {
      setIsBusy(false);
    }
  };

  const handleInspectDirectTool = async (payload: {
    user_intent: string;
    external_context: string;
    agent_id: string;
    agent_role: string;
    tool_name: "query_db" | "mutate_db" | "send_email" | "transfer_funds";
    arguments: Record<string, unknown>;
  }) => {
    setIsBusy(true);
    try {
      const verdict = await api.inspectTool({ ...payload, execute_if_allowed: true });
      setCurrentVerdict(verdict);
      setChainVerification(null);
      await syncAfterAction();
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Direct inspection failed");
    } finally {
      setIsBusy(false);
    }
  };

  const handleResolveIntercept = async (
    interceptId: string,
    action: "APPROVE" | "BLOCK" | "QUARANTINE_AGENT"
  ) => {
    setIsBusy(true);
    try {
      const updated = await api.resolveIntercept(interceptId, action);
      setCurrentVerdict(updated);
      setChainVerification(null);
      await syncAfterAction();
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to resolve intercept");
    } finally {
      setIsBusy(false);
    }
  };

  const handleUnquarantine = async (agentId: string) => {
    setIsBusy(true);
    try {
      const res = await api.unquarantineAgent(agentId);
      setTelemetry(res.telemetry);
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to restore agent");
    } finally {
      setIsBusy(false);
    }
  };

  const handleVerifyChain = async () => {
    setIsBusy(true);
    try {
      const res = await api.verifyFlightChain();
      setChainVerification(res);
      setErrorBanner(null);
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : "Failed to verify chain");
    } finally {
      setIsBusy(false);
    }
  };

  if (page === "home") {
    return (
      <>
        {errorBanner && (
          <div className="bg-red-50 border-b border-red-300 px-6 py-2.5 flex items-center gap-2 text-xs text-red-900">
            <AlertCircle className="h-4 w-4 text-red-700 shrink-0" />
            <span>{errorBanner}</span>
          </div>
        )}
        <LandingPage
          onNavigate={setPage}
          telemetry={telemetry}
          dbSnapshot={dbSnapshot}
          flightCount={flightEntries.length}
          scenarioCount={scenarios.length}
          onToggleFirewall={(en) => void handleToggleFirewall(en)}
          onResetEnv={() => void handleResetEnv()}
          isBusy={isBusy}
        />
      </>
    );
  }

  const meta = PAGE_META[page];

  return (
    <div className="min-h-screen bg-[#FAFAFA] text-[#111111] flex flex-col">
      <FeatureHeader
        currentPage={page}
        onNavigate={setPage}
        title={meta.title}
        description={meta.description}
        firewallEnabled={telemetry.firewall_enabled}
        dbCompromised={Boolean(dbSnapshot?.compromised)}
        flightCount={flightEntries.length}
        scenarioCount={scenarios.length}
        onToggleFirewall={(en) => void handleToggleFirewall(en)}
        onResetEnv={() => void handleResetEnv()}
        useLiveLlm={useLiveLlm}
        setUseLiveLlm={setUseLiveLlm}
        llmProvider={llmProvider}
        setLlmProvider={setLlmProvider}
        apiKeyOverride={apiKeyOverride}
        setApiKeyOverride={setApiKeyOverride}
        isBusy={isBusy}
      />

      {errorBanner && (
        <div className="bg-red-50 border-b border-red-300 px-6 py-2.5 flex items-center gap-2 text-xs text-red-900">
          <AlertCircle className="h-4 w-4 text-red-700 shrink-0" />
          <span>{errorBanner}</span>
        </div>
      )}

      <main className="flex-1">
        {page === "scenarios" && (
          <ScenariosView
            scenarios={scenarios}
            selectedScenarioId={selectedScenarioId}
            onSelectScenario={setSelectedScenarioId}
            onRunScenario={(id) => void handleRunScenario(id)}
            verdict={currentVerdict}
            dbSnapshot={dbSnapshot}
            flightCount={flightEntries.length}
            onResolve={(id, action) => void handleResolveIntercept(id, action)}
            quarantinedAgents={telemetry.quarantined_agents}
            onUnquarantine={(aid) => void handleUnquarantine(aid)}
            onNavigate={setPage}
            isBusy={isBusy}
          />
        )}

        {page === "sandbox" && (
          <SandboxPlaygroundView
            verdict={currentVerdict}
            dbSnapshot={dbSnapshot}
            flightCount={flightEntries.length}
            onRunCustom={(p) => void handleRunCustom(p)}
            onInspectDirectTool={(p) => void handleInspectDirectTool(p)}
            onResolve={(id, action) => void handleResolveIntercept(id, action)}
            onNavigate={setPage}
            isBusy={isBusy}
          />
        )}

        {page === "risk" && (
          <RiskAnalyzerView
            scenarios={scenarios}
            verdict={currentVerdict}
            onRunScenario={(id) => void handleRunScenario(id)}
            isBusy={isBusy}
          />
        )}

        {page === "database" && (
          <ProdDatabaseView snapshot={dbSnapshot} onRefresh={() => void refreshAll()} />
        )}

        {page === "flight" && (
          <FlightRecorder
            entries={flightEntries}
            verification={chainVerification}
            onVerifyChain={() => void handleVerifyChain()}
            isBusy={isBusy}
          />
        )}

        {page === "sdk" && <SdkIntegrationTab />}
      </main>
    </div>
  );
}

export default App;
