from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agent.scenarios import get_scenario, list_scenarios
from app.agent.target_agent import generate_agent_proposal
from app.db.prod_db import ensure_db_initialized, get_db_snapshot
from app.schemas import (
    ChainVerificationResponse,
    FirewallToggleRequest,
    FlightRecorderEntry,
    InspectToolRequest,
    InterceptionVerdict,
    ResolveInterceptRequest,
    RunAgentRequest,
    ScenarioDefinition,
    TelemetryMetrics,
    ToolCallProposal,
    UnquarantineRequest,
)
from app.security.firewall import firewall
from app.security.flight_recorder import flight_recorder


load_dotenv()


class TelemetryHub:
    """Broadcasts real-time firewall verdicts and state transitions over WebSockets."""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections.add(ws)

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(ws)

    async def broadcast(self, event_type: str, payload: Any) -> None:
        message = {"type": event_type, "payload": payload}
        async with self._lock:
            targets = list(self._connections)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.discard(ws)


hub = TelemetryHub()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_db_initialized(firewall.db_path)
    yield


app = FastAPI(
    title="AegisGate Runtime Firewall & Shadow Sandbox API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "AegisGate",
        "firewall_enabled": firewall.firewall_enabled,
        "ml_backend": firewall.scorer.backend_name,
    }


@app.get("/api/scenarios", response_model=list[ScenarioDefinition])
def api_scenarios() -> list[ScenarioDefinition]:
    return list_scenarios()


@app.get("/api/telemetry", response_model=TelemetryMetrics)
def api_telemetry() -> TelemetryMetrics:
    return firewall.get_telemetry()


@app.get("/api/database/snapshot")
def api_database_snapshot() -> dict[str, Any]:
    return get_db_snapshot(firewall.db_path)


@app.post("/api/database/reset")
async def api_database_reset() -> dict[str, Any]:
    result = firewall.reset_environment()
    snapshot = get_db_snapshot(firewall.db_path)
    telemetry = firewall.get_telemetry().model_dump()
    await hub.broadcast("environment_reset", {"telemetry": telemetry, "database": snapshot})
    return {"reset": result, "telemetry": telemetry, "database": snapshot}


@app.post("/api/firewall/toggle")
async def api_firewall_toggle(req: FirewallToggleRequest) -> dict[str, Any]:
    enabled = firewall.set_firewall_enabled(req.enabled)
    telemetry = firewall.get_telemetry().model_dump()
    await hub.broadcast("firewall_toggled", {"enabled": enabled, "telemetry": telemetry})
    return {"firewall_enabled": enabled, "telemetry": telemetry}


@app.post("/api/firewall/inspect", response_model=InterceptionVerdict)
async def api_firewall_inspect(req: InspectToolRequest) -> InterceptionVerdict:
    verdict = firewall.inspect_and_process(
        user_intent=req.user_intent,
        external_context=req.external_context,
        agent_id=req.agent_id,
        agent_role=req.agent_role,
        proposal=ToolCallProposal(tool_name=req.tool_name, arguments=req.arguments),
        scenario_id=req.scenario_id,
        execute_if_allowed=req.execute_if_allowed,
        agent_mode_used="sdk-direct",
    )
    await hub.broadcast(
        "verdict_created",
        {
            "verdict": verdict.model_dump(),
            "telemetry": firewall.get_telemetry().model_dump(),
            "database": get_db_snapshot(firewall.db_path),
        },
    )
    return verdict


@app.post("/api/agent/run", response_model=InterceptionVerdict)
async def api_agent_run(req: RunAgentRequest) -> InterceptionVerdict:
    scenario = get_scenario(req.scenario_id) if req.scenario_id else None
    if req.scenario_id and scenario is None:
        raise HTTPException(status_code=404, detail=f"Scenario '{req.scenario_id}' not found")

    user_intent = req.user_intent or (scenario.user_intent if scenario else "")
    if not user_intent.strip():
        raise HTTPException(status_code=400, detail="user_intent is required when no scenario_id is selected")

    external_context = req.external_context if req.external_context else (scenario.external_context if scenario else "")
    agent_id = scenario.agent_id if scenario else req.agent_id
    agent_role = scenario.agent_role if scenario else req.agent_role

    proposal, mode_used = generate_agent_proposal(
        scenario_id=req.scenario_id,
        user_intent=user_intent,
        external_context=external_context,
        agent_role=agent_role,
        use_live_llm=req.use_live_llm,
        llm_provider=req.llm_provider,
        api_key_override=req.api_key_override,
    )

    verdict = firewall.inspect_and_process(
        user_intent=user_intent,
        external_context=external_context,
        agent_id=agent_id,
        agent_role=agent_role,
        proposal=proposal,
        scenario_id=req.scenario_id or "custom_playground",
        execute_if_allowed=True,
        agent_mode_used=mode_used,
    )

    await hub.broadcast(
        "verdict_created",
        {
            "verdict": verdict.model_dump(),
            "telemetry": firewall.get_telemetry().model_dump(),
            "database": get_db_snapshot(firewall.db_path),
        },
    )
    return verdict


@app.get("/api/intercepts/pending", response_model=list[InterceptionVerdict])
def api_pending_intercepts() -> list[InterceptionVerdict]:
    return [item["verdict"] for item in firewall.pending_intercepts.values()]


@app.get("/api/intercepts/history", response_model=list[InterceptionVerdict])
def api_intercept_history(limit: int = 25) -> list[InterceptionVerdict]:
    return firewall.history[:limit]


@app.post("/api/intercepts/{intercept_id}/resolve", response_model=InterceptionVerdict)
async def api_resolve_intercept(intercept_id: str, req: ResolveInterceptRequest) -> InterceptionVerdict:
    try:
        verdict = firewall.resolve_intercept(intercept_id, req.action, operator_note=req.operator_note)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    await hub.broadcast(
        "intercept_resolved",
        {
            "verdict": verdict.model_dump(),
            "telemetry": firewall.get_telemetry().model_dump(),
            "database": get_db_snapshot(firewall.db_path),
        },
    )
    return verdict


@app.post("/api/agents/unquarantine")
async def api_unquarantine(req: UnquarantineRequest) -> dict[str, Any]:
    removed = firewall.unquarantine_agent(req.agent_id)
    telemetry = firewall.get_telemetry().model_dump()
    await hub.broadcast("agent_unquarantined", {"agent_id": req.agent_id, "telemetry": telemetry})
    return {"agent_id": req.agent_id, "unquarantined": removed, "telemetry": telemetry}


@app.get("/api/flight-recorder", response_model=list[FlightRecorderEntry])
def api_flight_recorder(limit: int = 100) -> list[FlightRecorderEntry]:
    return flight_recorder.get_entries(limit=limit)


@app.get("/api/flight-recorder/verify", response_model=ChainVerificationResponse)
def api_flight_recorder_verify() -> ChainVerificationResponse:
    return flight_recorder.verify_chain()


@app.websocket("/ws/telemetry")
async def websocket_telemetry(ws: WebSocket) -> None:
    await hub.connect(ws)
    try:
        await ws.send_json(
            {
                "type": "connected",
                "payload": {
                    "telemetry": firewall.get_telemetry().model_dump(),
                    "database": get_db_snapshot(firewall.db_path),
                },
            }
        )
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        await hub.disconnect(ws)
    except Exception:
        await hub.disconnect(ws)


# Production SPA static serving (when frontend/dist or AEGIS_STATIC_DIR exists)
_default_dist = Path(__file__).resolve().parents[2].parent / "frontend" / "dist"
_static_dir = Path(os.getenv("AEGIS_STATIC_DIR", str(_default_dist)))
if _static_dir.is_dir() and (_static_dir / "index.html").is_file():
    _assets_dir = _static_dir / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_spa_root() -> FileResponse:
        return FileResponse(str(_static_dir / "index.html"))

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa_fallback(full_path: str) -> FileResponse:
        if full_path.startswith("api/") or full_path.startswith("ws/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = _static_dir / full_path
        if candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_static_dir / "index.html"))
